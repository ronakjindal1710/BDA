"""Performance benchmarks (guide section 21).

Measures, never invents: CSV vs Parquet, partition pruning, column pruning,
caching, shuffle partitions and Snappy vs Zstd.  Each benchmark is warmed up
once and then run BENCH_RUNS times (default 3); the minimum and median are
written to reports/benchmarks.csv.

On this Windows host the 6.3 GB 2024 CSV is already the extracted 2024 subset,
so it is benchmarked directly instead of writing a second copy.
"""
import csv
import os
import statistics
import sys
import time

sys.path.append(".")
from pyspark.sql import functions as F, types as T  # noqa: E402
from config.settings import (HDFS_CLEAN, HDFS_BENCH, RAW_TRAFFIC_PATH,  # noqa: E402
                             REPORTS)
from src.common import get_spark, banner  # noqa: E402

CSV_SCHEMA = T.StructType([
    T.StructField("sensor_id", T.StringType(), True),
    T.StructField("entry_date", T.StringType(), True),
    T.StructField("traffic_intensity", T.IntegerType(), True),
    T.StructField("sensor_occupancy", T.IntegerType(), True),
    T.StructField("avg_speed", T.IntegerType(), True),
    T.StructField("read_error", T.StringType(), True),
    T.StructField("is_interpolated", T.StringType(), True),
])

OUT = os.path.join(REPORTS, "benchmarks.csv")
FLAT = f"{HDFS_BENCH}/flat"
ZSTD = f"{HDFS_BENCH}/zstd"
RUNS = int(os.environ.get("BENCH_RUNS", "3"))
POS_SPEED = F.avg(F.when(F.col("speed") > 0, F.col("speed")))


def dir_size(path):
    total = 0
    for dp, _, fs in os.walk(path):
        for f in fs:
            total += os.path.getsize(os.path.join(dp, f))
    return total


def human(n):
    for u in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} PB"


def main():
    spark = get_spark("bench")
    spark.sparkContext.setLogLevel("ERROR")
    os.makedirs(REPORTS, exist_ok=True)
    new = not os.path.exists(OUT)
    fh = open(OUT, "a", newline="", encoding="utf-8")
    w = csv.writer(fh)
    if new:
        w.writerow(["experiment", "min_seconds", "median_seconds", "runs"])
        fh.flush()

    def bench(label, fn, runs=RUNS):
        fn()  # warm-up: JVM, file-system cache -- not counted
        ts = []
        for _ in range(runs):
            spark.catalog.clearCache()
            t0 = time.perf_counter()
            fn()
            ts.append(time.perf_counter() - t0)
        w.writerow([label, round(min(ts), 3), round(statistics.median(ts), 3), runs])
        fh.flush()
        print(f"{label}: median {statistics.median(ts):.2f}s "
              f"(min {min(ts):.2f}s)", flush=True)

    clean = spark.read.parquet(HDFS_CLEAN)
    print("clean columns:", len(clean.columns))

    banner("ONE-OFF SETUP: FLAT + ZSTD COPIES")
    clean.write.mode("overwrite").parquet(FLAT)
    clean.write.mode("overwrite").option("compression", "zstd").parquet(ZSTD)

    def csv_df():
        return (spark.read.option("header", True).schema(CSV_SCHEMA)
                .option("timestampFormat", "yyyy-MM-dd HH:mm:ss")
                .csv(RAW_TRAFFIC_PATH))

    banner("BENCHMARKS")

    # 1) CSV vs Parquet: same aggregation, same output shape.
    bench("csv_avg_speed_by_month", lambda: (
        csv_df()
        .withColumn("ts", F.to_timestamp("entry_date", "yyyy-MM-dd HH:mm:ss"))
        .groupBy(F.month("ts").alias("m"))
        .agg(F.avg(F.when(F.col("avg_speed") > 0, F.col("avg_speed"))).alias("a"))
        .collect()))

    bench("parquet_avg_speed_by_month", lambda: (
        spark.read.parquet(HDFS_CLEAN).groupBy("month").agg(POS_SPEED.alias("a")).collect()))

    # 2) Partition pruning: month=7 on partitioned vs flat copy.
    bench("partitioned_month7", lambda: (
        spark.read.parquet(HDFS_CLEAN).filter("month = 7").agg(POS_SPEED).collect()))
    bench("flat_month7", lambda: (
        spark.read.parquet(FLAT).filter("month = 7").agg(POS_SPEED).collect()))

    # 3) Column pruning: one column vs every column.
    bench("select_1_col", lambda: (
        spark.read.parquet(HDFS_CLEAN).agg(POS_SPEED).collect()))
    all_cols = [F.count(c) for c in clean.columns]
    bench("select_all_cols_count_nonnull", lambda: (
        spark.read.parquet(HDFS_CLEAN).agg(*all_cols).collect()))

    # 4) Caching: three aggregations on the same data.
    def three(d):
        d.groupBy("hour").count().collect()
        d.groupBy("dow").count().collect()
        d.groupBy("month").count().collect()

    bench("no_cache_3_queries", lambda: three(spark.read.parquet(HDFS_CLEAN)))

    def cached():
        d = spark.read.parquet(HDFS_CLEAN).cache()
        d.count()
        three(d)
        d.unpersist()

    bench("cache_3_queries_incl_materialise", cached)

    # 5) Shuffle partitions (AQE off to isolate the effect).
    spark.conf.set("spark.sql.adaptive.enabled", "false")
    for n in (8, 48, 200):
        spark.conf.set("spark.sql.shuffle.partitions", str(n))
        bench(f"groupby_sensor_hour_shuffle_{n}", lambda: (
            spark.read.parquet(HDFS_CLEAN)
            .groupBy("sensor_id", "hour").agg(POS_SPEED).collect()))
    spark.conf.set("spark.sql.adaptive.enabled", "true")
    spark.conf.set("spark.sql.shuffle.partitions", "96")

    # 6) Compression: query time and size.
    bench("zstd_avg_speed_by_month", lambda: (
        spark.read.parquet(ZSTD).groupBy("month").agg(POS_SPEED.alias("a")).collect()))

    # 7) Execution plans (evidence of pruning/pushdown).
    banner("EXPLAIN PLANS")
    pq = spark.read.parquet(HDFS_CLEAN).filter("month = 7").select("sensor_id", "speed")
    with open(os.path.join(REPORTS, "explain_partitioned.txt"), "w", encoding="utf-8") as f:
        f.write(pq._jdf.queryExecution().toString())
    flat = spark.read.parquet(FLAT).filter("month = 7").select("sensor_id", "speed")
    with open(os.path.join(REPORTS, "explain_flat.txt"), "w", encoding="utf-8") as f:
        f.write(flat._jdf.queryExecution().toString())

    sizes = {
        "raw2024_csv": os.path.getsize(RAW_TRAFFIC_PATH),
        "raw2024_parquet": dir_size(HDFS_CLEAN.replace("clean", "raw2024")),
        "clean_parquet_snappy": dir_size(HDFS_CLEAN),
        "clean_parquet_flat_snappy": dir_size(FLAT),
        "clean_parquet_zstd": dir_size(ZSTD),
    }
    with open(os.path.join(REPORTS, "storage_sizes.txt"), "w", encoding="utf-8") as f:
        for k, v in sizes.items():
            f.write(f"{k:32s} {v:>15,d} bytes  {human(v)}\n")
    banner("STORAGE SIZES")
    for k, v in sizes.items():
        print(f"{k:32s} {human(v)}")

    fh.close()
    print("benchmarks written to", OUT)
    spark.stop()


if __name__ == "__main__":
    main()
