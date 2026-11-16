"""clean_validate.py -- stage 2: flags, de-duplication, derived time fields and
metadata join; writes month-partitioned Snappy Parquet.

Policy (guide section 10.2): nothing is blindly deleted.  Impossible or
unusable rows stay in storage with is_valid=false; analytics uses the valid
view.  Interpolated rows stay valid but are excluded from sensor baselines.
"""
import json
import sys

sys.path.append(".")
from pyspark.sql import functions as F, Window  # noqa: E402
from config.settings import (COL, HDFS_RAW24, HDFS_CLEAN, RAW_META_PATH,  # noqa: E402
                             META_KEY, OCC_MAX, READ_ERROR_TRUE, REPORTS)
from src.common import get_spark, timed, banner  # noqa: E402


def error_flag(name):
    """Map GO-MO read_error (N/E/S) and generic 0/1/true text to 0/1.

    E (suboptimal) and S (erroneous) are treated as an error so that only
    clean source readings feed the analytics and the baseline.
    """
    s = F.upper(F.trim(F.col(name).cast("string")))
    true_values = sorted(READ_ERROR_TRUE)
    return (F.when(F.col(name).isNull(), F.lit(0))
            .when(F.when(F.col(name).cast("string").rlike("^-?[0-9]+$"),
                         F.col(name).cast("int") != 0).otherwise(F.lit(False)), F.lit(1))
            .when(s.isin(*true_values), F.lit(1))
            .otherwise(F.lit(0)))


def interpolation_flags(name):
    """Return (any_interp, flow_interp, occ_interp, speed_interp).

    GO-MO stores a three-character string (positions: flow, occupancy, speed).
    A leading zero is meaningful (e.g. '010'), so the raw layer keeps this
    column as a string.  Generic 0/1 values are also accepted.
    """
    s = F.trim(F.col(name).cast("string"))
    is_three = s.rlike("^[01]{3}$")
    any_three = is_three & s.contains("1")
    generic = (F.col(name).isNull() | (s == "0") | (s == "") | (F.lower(s) == "false")) 
    any_interp = (F.when(any_three, F.lit(1))
                  .when(is_three, F.lit(0))
                  .when(generic, F.lit(0))
                  .otherwise(F.lit(1)))
    f = F.when(is_three, F.substring(s, 1, 1).cast("int")).otherwise(any_interp)
    o = F.when(is_three, F.substring(s, 2, 1).cast("int")).otherwise(any_interp)
    sp = F.when(is_three, F.substring(s, 3, 1).cast("int")).otherwise(any_interp)
    return any_interp, f, o, sp


def rename_meta(meta):
    """Avoid ambiguous columns if metadata ever reuses a fact-table name."""
    reserved = {"sensor_id", "ts", "flow", "occupancy", "speed", "read_error",
                "is_interpolated", "is_valid", "is_suspect", "month", "day",
                "hour", "slot", "dow", "is_weekend"}
    for c in meta.columns:
        if c in reserved and c != META_KEY:
            meta = meta.withColumnRenamed(c, f"meta_{c}")
    return meta


def main() -> None:
    spark = get_spark("clean_validate")
    raw = spark.read.parquet(HDFS_RAW24)
    print("raw2024 schema:"); raw.printSchema()

    any_i, flow_i, occ_i, speed_i = interpolation_flags(COL["interp"])
    df = raw.select(
        F.col(COL["sensor"]).cast("string").alias("sensor_id"),
        F.col("ts"),
        F.col(COL["flow"]).cast("double").alias("flow"),
        F.col(COL["occ"]).cast("double").alias("occupancy"),
        F.col(COL["speed"]).cast("double").alias("speed"),
        error_flag(COL["err"]).alias("read_error"),
        any_i.alias("is_interpolated"),
        flow_i.alias("flow_interpolated"),
        occ_i.alias("occ_interpolated"),
        speed_i.alias("speed_interpolated"),
    )

    # 1) de-duplicate (sensor, ts): prefer error-free, then non-interpolated,
    #    then the first physical row for a deterministic result.
    w = (Window.partitionBy("sensor_id", "ts")
         .orderBy(F.col("read_error").asc(), F.col("is_interpolated").asc(),
                  F.col("flow").desc_nulls_last(), F.col("speed").desc_nulls_last()))
    n_before = df.count()
    df = df.withColumn("_rn", F.row_number().over(w)).filter("_rn = 1").drop("_rn")
    n_after = df.count()
    duplicates = n_before - n_after
    print(f"duplicates removed: {duplicates}")

    # 2) validity + plausibility flags (rows are kept)
    notnull = (F.col("flow").isNotNull() & F.col("speed").isNotNull()
               & F.col("occupancy").isNotNull() & F.col("ts").isNotNull())
    in_range = ((F.col("flow") >= 0) & (F.col("speed") >= 0)
                & (F.col("occupancy") >= 0) & (F.col("occupancy") <= OCC_MAX))
    df = (df.withColumn("is_valid", notnull & in_range & (F.col("read_error") == 0))
            .withColumn("is_suspect", (F.col("speed") == 0) & (F.col("flow") > 0)))

    # 3) derived time attributes (ISO weekday: Mon=1..Sun=7)
    df = (df.withColumn("month", F.month("ts"))
            .withColumn("day", F.dayofmonth("ts"))
            .withColumn("hour", F.hour("ts"))
            .withColumn("slot", (F.hour("ts") * 4 + (F.minute("ts") / 15).cast("int")))
            .withColumn("dow", ((F.dayofweek("ts") + 5) % 7 + 1).cast("int"))
            .withColumn("is_weekend", F.col("dow") >= 6)
            .withColumn("quarter", F.quarter("ts"))
            .withColumn("week", F.weekofyear("ts")))

    # 4) metadata join (small table -> broadcast; LEFT keeps every traffic row)
    meta = (spark.read.option("header", True).option("inferSchema", True)
            .option("encoding", "UTF-8").csv(RAW_META_PATH))
    meta = rename_meta(meta)
    meta = meta.withColumn(META_KEY, F.col(META_KEY).cast("string")).dropDuplicates([META_KEY])
    df = df.join(F.broadcast(meta), df.sensor_id == meta[META_KEY], "left")
    if META_KEY != "sensor_id":
        df = df.drop(META_KEY)
    # If the metadata also provided an 'id' column, the join key was dropped
    # above; the remaining columns are the descriptive attributes.

    # 5) write month-partitioned, sorted within partitions
    with timed("write clean parquet"):
        (df.repartition("month").sortWithinPartitions("sensor_id", "ts")
           .write.mode("overwrite").partitionBy("month")
           .option("compression", "snappy").option("maxRecordsPerFile", 5_000_000)
           .parquet(HDFS_CLEAN))
    print("clean layer written to", HDFS_CLEAN)

    banner("DATA-QUALITY SUMMARY")
    c = spark.read.parquet(HDFS_CLEAN)
    n_clean = c.count()
    overall = c.agg(
        F.count("*").alias("rows"),
        F.sum(F.col("is_valid").cast("int")).alias("valid_rows"),
        F.sum(F.col("read_error").cast("int")).alias("read_error_rows"),
        F.sum(F.col("is_interpolated").cast("int")).alias("interpolated_rows"),
        F.sum(F.col("is_suspect").cast("int")).alias("suspect_rows"),
        F.sum(F.col("speed").isNull().cast("int")).alias("null_speed"),
        F.sum(F.col("flow").isNull().cast("int")).alias("null_flow"),
        F.sum(F.col("occupancy").isNull().cast("int")).alias("null_occupancy"),
    ).first().asDict()
    overall["duplicates_removed"] = duplicates
    overall["raw_rows"] = n_before
    overall["valid_pct"] = round(100 * overall["valid_rows"] / max(overall["rows"], 1), 4)
    print(json.dumps(overall, indent=2, default=str))
    c.groupBy("month").agg(F.count("*").alias("rows"),
                           F.round(100 * F.avg(F.col("is_valid").cast("int")), 3).alias("valid_pct"),
                           F.sum(F.col("is_interpolated").cast("int")).alias("interp"),
                           F.sum(F.col("read_error").cast("int")).alias("err")).orderBy("month").show(12)

    with open(f"{REPORTS}/data_quality.json", "w", encoding="utf-8") as fh:
        json.dump({"overall": overall,
                   "monthly": [r.asDict() for r in c.groupBy("month").agg(
                       F.count("*").alias("rows"),
                       F.round(100 * F.avg(F.col("is_valid").cast("int")), 3).alias("valid_pct"),
                       F.sum(F.col("is_interpolated").cast("int")).alias("interp"),
                       F.sum(F.col("read_error").cast("int")).alias("err")).orderBy("month").collect()]},
                  fh, indent=2, default=str)
    md = ["# Data-Quality Report", "",
          f"- Raw 2024 rows: **{n_before:,}**",
          f"- Duplicates removed: **{duplicates:,}**",
          f"- Clean rows: **{n_clean:,}**",
          f"- Valid rows: **{overall['valid_rows']:,}** ({overall['valid_pct']}%)",
          f"- read_error rows (E/S): **{overall['read_error_rows']:,}**",
          f"- Any-interpolated rows: **{overall['interpolated_rows']:,}**",
          f"- Suspect speed=0 & flow>0 rows kept: **{overall['suspect_rows']:,}**",
          f"- Null speed/flow/occupancy: {overall['null_speed']}/{overall['null_flow']}/{overall['null_occupancy']}", "",
          "The valid view (`traffic_valid`) excludes read_error rows and impossible values;",
          "interpolated rows remain valid but are excluded from the sensor baseline.",
          "Rows are never deleted, so coverage and data loss are measurable.", "",
          "| Month | Rows | Valid % | Interpolated | read_error |", "|---:|---:|---:|---:|---:|"]
    for r in c.groupBy("month").agg(
            F.count("*").alias("rows"),
            F.round(100 * F.avg(F.col("is_valid").cast("int")), 3).alias("valid_pct"),
            F.sum(F.col("is_interpolated").cast("int")).alias("interp"),
            F.sum(F.col("read_error").cast("int")).alias("err")).orderBy("month").collect():
        md.append(f"| {r.month} | {r.rows:,} | {r.valid_pct} | {r.interp:,} | {r.err:,} |")
    with open(f"{REPORTS}/data_quality_report.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    spark.stop()


if __name__ == "__main__":
    main()
