"""build_congestion.py -- descriptive, rule-based congestion labels and episodes.

Definitions (guide section 16):
  speed_ratio = speed / sensor ref_speed (P85)
  no_traffic  : flow = 0
  unknown     : no baseline, or non-positive reference speed
  no_speed    : speed <= 0 at a baseline sensor (speed not usable)
  heavy       : speed_ratio < T_HEAVY AND occupancy >= occ_crit
  moderate    : speed_ratio < T_MODERATE (and not heavy)
  normal      : otherwise

No model is fitted and nothing is forecast.
"""
import sys

sys.path.append(".")
from pyspark.sql import functions as F  # noqa: E402
from config.settings import (HDFS_CONG, HDFS_EPISODES, HDFS_BASELINE,  # noqa: E402
                             OCC_MAX, T_MODERATE, T_HEAVY, REPORTS)
from src.common import get_spark, timed, banner  # noqa: E402
from src.spark_apps.views import load_views  # noqa: E402


def main() -> None:
    summary_only = "--summary-only" in sys.argv
    spark = get_spark("build_congestion")
    load_views(spark, with_congestion=False)
    spark.read.parquet(HDFS_BASELINE).createOrReplaceTempView("sensor_baseline")

    lab = spark.sql(f"""
      SELECT t.sensor_id, t.ts, t.month, t.day, t.hour, t.slot, t.dow,
             t.is_weekend, t.flow, t.occupancy, t.speed, t.is_interpolated,
             t.read_error, t.quarter, t.week,
             t.speed / b.ref_speed AS speed_ratio,
             CASE WHEN t.flow = 0 THEN 'no_traffic'
                  WHEN b.ref_speed IS NULL OR b.ref_speed <= 0 THEN 'unknown'
                  WHEN t.speed <= 0 THEN 'no_speed'
                  WHEN t.speed / b.ref_speed < {T_HEAVY}
                       AND t.occupancy * 100.0 / {OCC_MAX} >= b.occ_crit THEN 'heavy'
                  WHEN t.speed / b.ref_speed < {T_MODERATE} THEN 'moderate'
                  ELSE 'normal' END AS level
      FROM traffic_valid t
      LEFT JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
    """)
    with timed("write congestion labels"):
        (lab.repartition("month").sortWithinPartitions("sensor_id", "ts")
           .write.mode("overwrite").partitionBy("month")
           .option("compression", "snappy")
           .option("maxRecordsPerFile", 5_000_000).parquet(HDFS_CONG))

    spark.read.parquet(HDFS_CONG).createOrReplaceTempView("congestion")
    episodes = spark.sql("""
      WITH b AS (
        SELECT sensor_id, ts, speed_ratio,
               CASE WHEN level IN ('moderate','heavy') THEN 1 ELSE 0 END AS c
        FROM congestion
      ), l AS (
        SELECT *, LAG(c) OVER w AS prev_c, LAG(ts) OVER w AS prev_ts
        FROM b WINDOW w AS (PARTITION BY sensor_id ORDER BY ts)
      ), s AS (
        SELECT *,
               CASE WHEN c = 1 AND NOT (COALESCE(prev_c, 0) = 1
                    AND unix_timestamp(ts) - unix_timestamp(prev_ts) = 900)
                    THEN 1 ELSE 0 END AS is_start
        FROM l
      ), i AS (
        SELECT *, SUM(is_start) OVER (PARTITION BY sensor_id ORDER BY ts
                 ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS ep
        FROM s
      )
      SELECT sensor_id, ep AS episode_id,
             MIN(ts) AS start_ts, MAX(ts) AS end_ts,
             COUNT(*) AS slots, COUNT(*) * 15 AS duration_min,
             ROUND(MIN(speed_ratio), 3) AS worst_ratio
      FROM i WHERE c = 1
      GROUP BY sensor_id, ep
    """)
    episodes.write.mode("overwrite").parquet(HDFS_EPISODES)

    banner("CONGESTION LABELS")
    print(f"T_MODERATE={T_MODERATE}  T_HEAVY={T_HEAVY}  OCC_MAX={OCC_MAX}")
    c = spark.read.parquet(HDFS_CONG)
    c.groupBy("level").count().withColumn(
        "pct", F.round(100 * F.col("count") / c.count(), 4)).orderBy(F.desc("count")).show(truncate=False)
    print("labeled rows:", c.count(), " valid rows:", spark.table("traffic_valid").count())
    print("episodes:", spark.read.parquet(HDFS_EPISODES).count())
    print("sensors labelled:", c.select("sensor_id").distinct().count())
    print("summary -> src/spark_apps/congestion_report.py")
    spark.stop()


if __name__ == "__main__":
    main()
