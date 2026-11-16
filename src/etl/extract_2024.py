"""extract_2024.py -- stage 1: parse the raw CSV once and persist 2024 as Parquet.

Usage: python src/etl/extract_2024.py
"""
import json
import sys

sys.path.append(".")
from pyspark.sql import functions as F, types as T  # noqa: E402
from config.settings import (COL, RAW_TRAFFIC_PATH, HDFS_RAW24, TS_FORMAT,  # noqa: E402
                             SOURCE_TZ, LOCAL_TZ, YEAR, REPORTS)
from src.common import get_spark, timed, banner  # noqa: E402

RAW_SCHEMA = T.StructType([
    T.StructField("sensor_id", T.StringType(), True),
    T.StructField("entry_date", T.StringType(), True),
    T.StructField("traffic_intensity", T.IntegerType(), True),
    T.StructField("sensor_occupancy", T.IntegerType(), True),
    T.StructField("avg_speed", T.IntegerType(), True),
    T.StructField("read_error", T.StringType(), True),
    T.StructField("is_interpolated", T.StringType(), True),
])


def main() -> None:
    spark = get_spark("extract_2024")
    p = RAW_TRAFFIC_PATH
    if p.lower().rstrip("/").endswith("parquet"):
        raw = spark.read.parquet(p)
    else:
        # Explicit schema: no extra inference pass over 6 GB of CSV.
        raw = spark.read.option("header", True).schema(RAW_SCHEMA).csv(p)

    if COL["ts"] in raw.columns:
        ts = F.to_timestamp(F.col(COL["ts"]), TS_FORMAT) if TS_FORMAT else F.to_timestamp(F.col(COL["ts"]))
    else:
        raise KeyError(f"timestamp column {COL['ts']} not in {raw.columns}")
    if SOURCE_TZ == "UTC" and LOCAL_TZ:
        ts = F.from_utc_timestamp(ts, LOCAL_TZ)

    df = (raw.withColumn("ts", ts)
          .filter((F.col("ts") >= f"{YEAR}-01-01") & (F.col("ts") < f"{YEAR + 1}-01-01")))
    print("unparsable timestamps in file:",
          raw.filter(F.to_timestamp(F.col(COL["ts"]), TS_FORMAT).isNull()
                     & F.col(COL["ts"]).isNotNull()).count())

    with timed("extract 2024 -> parquet"):
        (df.repartition(48)
           .write.mode("overwrite").option("compression", "snappy")
           .parquet(HDFS_RAW24))

    out = spark.read.parquet(HDFS_RAW24)
    n = out.count()
    r = out.agg(
        F.date_format(F.min("ts"), "yyyy-MM-dd HH:mm:ss").alias("min_ts"),
        F.date_format(F.max("ts"), "yyyy-MM-dd HH:mm:ss").alias("max_ts")).first()
    months = {int(x["month"]): x["count"] for x in
              out.groupBy(F.month("ts").alias("month")).count().orderBy("month").collect()}
    banner("EXTRACTION VALIDATION")
    print("rows:", n)
    print("min_ts:", r.min_ts, "max_ts:", r.max_ts)
    print("monthly:", months)

    summary = {
        "source": p,
        "rows": n,
        "min_ts": str(r.min_ts),
        "max_ts": str(r.max_ts),
        "months": months,
        "all_12_months": sorted(months) == list(range(1, 13)),
        "storage": HDFS_RAW24,
    }
    with open(f"{REPORTS}/extraction_summary.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    md = ["# 2024 Extraction Report", "",
          f"- Source: `{p}`",
          f"- Output: `{HDFS_RAW24}` (Snappy Parquet, 48 partitions)",
          f"- Rows: **{n:,}**",
          f"- Timestamp range: **{r.min_ts} .. {r.max_ts}**",
          f"- All 12 months present: **{summary['all_12_months']}**", "",
          "| Month | Rows |", "|---:|---:|"]
    md += [f"| {m} | {c:,} |" for m, c in months.items()]
    with open(f"{REPORTS}/extraction_report.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    spark.stop()


if __name__ == "__main__":
    main()
