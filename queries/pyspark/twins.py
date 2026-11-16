"""DataFrame twins of six SQL queries and their equality checks (guide section 22).

Each twin is written independently with the DataFrame API and compared to the
SQL result with exceptAll in both directions.  Results go to
reports/query_outputs/pyspark_vs_sql.csv.

Usage: python queries/pyspark/twins.py
"""
import csv
import os
import sys

sys.path.append(".")
from pyspark.sql import Window, functions as F  # noqa: E402
from config.settings import QUERY_OUTPUTS, REPORTS  # noqa: E402
from src.common import get_spark, banner  # noqa: E402
from src.spark_apps.views import load_views  # noqa: E402

POS = F.when(F.col("speed") > 0, F.col("speed"))


def twin_a01(spark):
    sql = spark.sql("""
      SELECT COUNT(*) AS total_rows, SUM(CAST(is_valid AS INT)) AS valid_rows,
             ROUND(100 * AVG(CAST(is_valid AS INT)), 2) AS valid_pct
      FROM traffic""")
    df = spark.table("traffic").agg(
        F.count("*").alias("total_rows"),
        F.sum(F.col("is_valid").cast("int")).alias("valid_rows"),
        F.round(100 * F.avg(F.col("is_valid").cast("int")), 2).alias("valid_pct"))
    return sql, df


def twin_b01(spark):
    sql = spark.sql("""
      SELECT hour, COUNT(*) AS n, ROUND(AVG(flow), 2) AS avg_flow,
             ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
             ROUND(AVG(occupancy), 3) AS avg_occ
      FROM traffic_valid GROUP BY hour""")
    df = spark.table("traffic_valid").groupBy("hour").agg(
        F.count("*").alias("n"),
        F.round(F.avg("flow"), 2).alias("avg_flow"),
        F.round(F.avg(POS), 2).alias("avg_speed"),
        F.round(F.avg("occupancy"), 3).alias("avg_occ"))
    return sql, df


def twin_e02(spark):
    sql = spark.sql("""
      SELECT ROUND(corr(flow, speed), 4) AS r_flow_speed,
             ROUND(corr(occupancy, speed), 4) AS r_occ_speed,
             ROUND(corr(flow, occupancy), 4) AS r_flow_occ, COUNT(*) AS n
      FROM traffic_valid WHERE flow > 0 AND speed > 0""")
    tv = spark.table("traffic_valid").filter("flow > 0 AND speed > 0")
    df = tv.agg(
        F.round(F.corr("flow", "speed"), 4).alias("r_flow_speed"),
        F.round(F.corr("occupancy", "speed"), 4).alias("r_occ_speed"),
        F.round(F.corr("flow", "occupancy"), 4).alias("r_flow_occ"),
        F.count("*").alias("n"))
    return sql, df


def twin_c05(spark):
    sql = spark.sql("""
      SELECT month, COUNT(*) AS n,
        ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested,
        ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy
      FROM cong_eval GROUP BY month""")
    ce = spark.table("cong_eval")
    df = ce.groupBy("month").agg(
        F.count("*").alias("n"),
        F.round(100 * F.avg(F.when(F.col("level").isin("moderate", "heavy"), 1.0)
                            .otherwise(0.0)), 2).alias("pct_congested"),
        F.round(100 * F.avg(F.when(F.col("level") == "heavy", 1.0)
                            .otherwise(0.0)), 2).alias("pct_heavy"))
    return sql, df


def twin_f06(spark):
    sql = spark.sql("""
      WITH sh AS (SELECT sensor_id, hour, AVG(flow) AS avg_flow
                  FROM traffic_valid GROUP BY sensor_id, hour),
      r AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY sensor_id ORDER BY avg_flow DESC) AS rn FROM sh)
      SELECT hour AS busiest_hour, COUNT(*) AS sensors FROM r WHERE rn = 1 GROUP BY hour""")
    sh = spark.table("traffic_valid").groupBy("sensor_id", "hour").agg(
        F.avg("flow").alias("avg_flow"))
    w = Window.partitionBy("sensor_id").orderBy(F.col("avg_flow").desc())
    r = sh.withColumn("rn", F.row_number().over(w)).filter("rn = 1")
    df = r.groupBy(F.col("hour").alias("busiest_hour")).agg(F.count("*").alias("sensors"))
    return sql, df


def twin_d05(spark):
    sql = spark.sql("""
      SELECT CAST(m.district AS INT) AS district,
             COUNT(DISTINCT c.sensor_id) AS sensors,
             ROUND(AVG(c.speed), 2) AS avg_speed,
             ROUND(100 * AVG(CASE WHEN c.level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
      FROM cong_eval c JOIN sensors m ON c.sensor_id = m.sensor_id
      WHERE m.district IS NOT NULL
      GROUP BY CAST(m.district AS INT)""")
    ce = spark.table("cong_eval")
    sm = spark.table("sensors").filter("district IS NOT NULL") \
        .withColumn("district", F.col("district").cast("int"))
    df = ce.join(sm, "sensor_id").groupBy("district").agg(
        F.countDistinct("sensor_id").alias("sensors"),
        F.round(F.avg("speed"), 2).alias("avg_speed"),
        F.round(100 * F.avg(F.when(F.col("level").isin("moderate", "heavy"), 1.0)
                            .otherwise(0.0)), 2).alias("pct_congested"))
    return sql, df


def main():
    spark = get_spark("pyspark_twins")
    spark.sparkContext.setLogLevel("ERROR")
    load_views(spark)
    os.makedirs(REPORTS, exist_ok=True)
    os.makedirs(QUERY_OUTPUTS, exist_ok=True)

    results = []
    for name, fn in [("A01", twin_a01), ("B01", twin_b01), ("E02", twin_e02),
                     ("C05", twin_c05), ("F06", twin_f06), ("D05", twin_d05)]:
        sql_df, py_df = fn(spark)
        a = sql_df.exceptAll(py_df).count()
        b = py_df.exceptAll(sql_df).count()
        ok = a == 0 and b == 0
        results.append((name, "PASS" if ok else "FAIL", a, b, sql_df.count()))
        print(f"{'PASS' if ok else 'FAIL'} {name}: sql-only={a}, pyspark-only={b}, "
              f"rows={sql_df.count()}", flush=True)
        sql_df.toPandas().to_csv(os.path.join(QUERY_OUTPUTS, f"{name}_pyspark_twin.csv"),
                                 index=False)

    banner("SQL vs PySpark")
    with open(os.path.join(QUERY_OUTPUTS, "pyspark_vs_sql.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["query", "result", "sql_only_rows", "pyspark_only_rows", "result_rows"])
        w.writerows(results)
    spark.stop()
    if any(r[1] == "FAIL" for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
