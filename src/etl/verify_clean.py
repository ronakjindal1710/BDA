"""verify_clean.py -- processed-data verification (guide 10.4)."""
import sys

sys.path.append(".")
from pyspark.sql import functions as F  # noqa: E402
from config.settings import HDFS_CLEAN, HDFS_RAW24  # noqa: E402
from src.common import get_spark, banner  # noqa: E402


def main() -> None:
    spark = get_spark("verify_clean")
    c = spark.read.parquet(HDFS_CLEAN)
    r = spark.read.parquet(HDFS_RAW24)
    banner("CLEAN SCHEMA")
    c.printSchema()
    n_raw, n_clean = r.count(), c.count()
    print("raw2024 rows :", n_raw)
    print("clean rows   :", n_clean, "(<= raw: duplicates removed)")
    dups = n_clean - c.dropDuplicates(["sensor_id", "ts"]).count()
    print("dup (sensor,ts):", dups, "(expect 0)")
    c.agg(F.date_format(F.min("ts"), "yyyy-MM-dd HH:mm:ss").alias("min_ts"),
          F.date_format(F.max("ts"), "yyyy-MM-dd HH:mm:ss").alias("max_ts"),
          F.countDistinct("sensor_id").alias("sensors")).show(truncate=False)
    c.groupBy("month").agg(F.count("*").alias("rows"),
                           F.round(F.avg(F.col("is_valid").cast("int")), 4).alias("valid_share")) \
        .orderBy("month").show(12)
    c.select([F.sum(F.col(x).isNull().cast("int")).alias(x)
              for x in ["sensor_id", "ts", "flow", "occupancy", "speed"]]).show()
    banner("PARTITION / FILE HEALTH")
    print("partitions:", c.rdd.getNumPartitions())
    expected = {"sensor_id", "ts", "flow", "occupancy", "speed", "read_error",
                "is_interpolated", "is_valid", "is_suspect", "month", "day",
                "hour", "slot", "dow", "is_weekend"}
    missing = expected - set(c.columns)
    print("missing contract columns:", missing or "none")
    print("metadata columns:", [x for x in c.columns if x not in expected])
    assert dups == 0, "duplicate (sensor_id, ts) found"
    assert not missing, f"missing columns: {missing}"
    spark.stop()


if __name__ == "__main__":
    main()
