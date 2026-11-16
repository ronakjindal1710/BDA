"""inspect_03_quality.py -- flag shares and invalid-value probes (2024 only)."""
import sys

sys.path.append(".")
from pyspark.sql import functions as F, types as T  # noqa: E402
from config.settings import COL, RAW_TRAFFIC_PATH, YEAR, OCC_MAX  # noqa: E402
from src.common import get_spark  # noqa: E402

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
    spark = get_spark("gomo-quality")
    df = (spark.read.option("header", True).schema(RAW_SCHEMA)
          .option("timestampFormat", "yyyy-MM-dd HH:mm:ss")
          .csv(RAW_TRAFFIC_PATH))
    df = df.withColumn("_ts", F.to_timestamp(F.col(COL["ts"]))).filter(F.year("_ts") == YEAR).cache()
    n = df.count()
    print("2024 rows:", n)

    for flag in (COL["err"], COL["interp"]):
        if flag in df.columns:
            print(f"\n== {flag} distribution ==")
            df.groupBy(flag).count().withColumn("pct", F.round(F.col("count") / n * 100, 3)) \
                .orderBy(F.desc("count")).show(30, truncate=False)

    print("\n== interpolation expanded ==")
    df.select(
        F.sum((F.col(COL["interp"]).cast("string") != "000").cast("int")).alias("any_interp"),
        F.sum((F.substring(F.col(COL["interp"]).cast("string"), 1, 1) == "1").cast("int")).alias("flow_interp"),
        F.sum((F.substring(F.col(COL["interp"]).cast("string"), 2, 1) == "1").cast("int")).alias("occ_interp"),
        F.sum((F.substring(F.col(COL["interp"]).cast("string"), 3, 1) == "1").cast("int")).alias("speed_interp"),
    ).show(truncate=False)

    speed, flow, occ = COL["speed"], COL["flow"], COL["occ"]
    print("\n== invalid-value probes ==")
    df.agg(
        F.sum(F.col(speed).isNull().cast("int")).alias("null_speed"),
        F.sum(F.col(flow).isNull().cast("int")).alias("null_flow"),
        F.sum(F.col(occ).isNull().cast("int")).alias("null_occ"),
        F.sum((F.col(speed) < 0).cast("int")).alias("neg_speed"),
        F.sum((F.col(flow) < 0).cast("int")).alias("neg_flow"),
        F.sum((F.col(occ) < 0).cast("int")).alias("neg_occ"),
        F.sum((F.col(occ) > OCC_MAX).cast("int")).alias("occ_gt_max"),
        F.sum((F.col(speed) == 0).cast("int")).alias("zero_speed"),
        F.sum((F.col(flow) == 0).cast("int")).alias("zero_flow"),
        F.sum(((F.col(speed) == 0) & (F.col(flow) > 0)).cast("int")).alias("zero_speed_with_flow"),
        F.sum(((F.col(speed) == 0) & (F.col(flow) == 0)).cast("int")).alias("zero_speed_zero_flow"),
        F.sum((F.col(speed) > 200).cast("int")).alias("speed_gt_200"),
        F.sum((F.col(flow) > 5000).cast("int")).alias("flow_gt_5000"),
    ).show(truncate=False)

    print("\n== sensors with no positive speed at all ==")
    s = (df.groupBy(COL["sensor"])
         .agg(F.count("*").alias("n"), F.sum((F.col(speed) > 0).cast("int")).alias("n_pos_speed"),
              F.avg(speed).alias("avg_speed"), F.avg(flow).alias("avg_flow"))
         .withColumn("pos_share", F.round(F.col("n_pos_speed") / F.col("n"), 4)))
    s.orderBy("pos_share").show(15, truncate=False)
    print("sensors:", s.count(), "sensors with 0 positive speed:", s.filter("n_pos_speed = 0").count())
    s.groupBy(F.when(F.col("pos_share") == 0, "zero")
               .when(F.col("pos_share") < 0.05, "<5%")
               .when(F.col("pos_share") < 0.5, "5-50%")
               .otherwise(">=50%")).count().show(truncate=False)

    df.unpersist()
    spark.stop()


if __name__ == "__main__":
    main()
