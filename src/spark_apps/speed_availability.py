"""Quantify how speed is reported, before choosing the congestion label rule.

GO-MO stores 0 in avg_speed for most rows/network-wide; 4,386 of 4,810 sensors
never report a positive speed.  For the ~424 sensors that do, this script
measures how often speed is 0 while flow > 0, because treating those rows as
"stopped traffic" would inflate congestion.  Evidence goes to
reports/speed_availability.md.
"""
import os
import sys

sys.path.append(".")
from pyspark.sql import functions as F  # noqa: E402
from config.settings import REPORTS  # noqa: E402
from src.common import get_spark, banner  # noqa: E402
from src.spark_apps.views import load_views  # noqa: E402


def main():
    spark = get_spark("speed_availability")
    load_views(spark, with_congestion=False)
    tv = spark.table("traffic_valid")

    per = tv.groupBy("sensor_id").agg(
        F.count("*").alias("n_valid"),
        F.sum((F.col("speed") > 0).cast("int")).alias("n_pos"),
        F.sum(((F.col("speed") == 0) & (F.col("flow") > 0)).cast("int")).alias("n_zero_flow"),
        F.avg("flow").alias("avg_flow"))
    pos = per.filter("n_pos > 0")
    n_pos_sensors = pos.count()
    n_never = per.filter("n_pos = 0").count()
    summary = pos.agg(
        F.count("*").alias("sensors_with_speed"),
        F.sum("n_valid").alias("rows"),
        F.sum("n_pos").alias("pos_rows"),
        F.sum("n_zero_flow").alias("zero_with_flow"),
        F.round(100 * F.sum("n_zero_flow") / F.sum("n_valid"), 3).alias("zero_with_flow_pct"),
        F.expr("percentile_approx(n_zero_flow / n_valid, array(0.1, 0.5, 0.9))").alias("per_sensor_pcts"),
    ).first()

    banner("SPEED AVAILABILITY")
    print(f"sensors total: {per.count()}")
    print(f"sensors never reporting a positive speed: {n_never}")
    print(f"sensors reporting at least one positive speed: {n_pos_sensors}")
    print(summary)

    # Histogram of the zero-speed-with-flow share per speed-reporting sensor.
    buckets = (pos.withColumn("share", F.col("n_zero_flow") / F.col("n_valid"))
               .withColumn("bucket", F.when(F.col("share") == 0, "0%")
                           .when(F.col("share") < 0.01, "0-1%")
                           .when(F.col("share") < 0.05, "1-5%")
                           .when(F.col("share") < 0.20, "5-20%")
                           .otherwise(">=20%"))
               .groupBy("bucket").count().orderBy("bucket"))
    buckets.show(truncate=False)

    os.makedirs(REPORTS, exist_ok=True)
    lines = [
        "# Speed availability diagnostic", "",
        f"- Sensors in the clean layer: **{per.count():,}**",
        f"- Sensors that never report a positive speed: **{n_never:,}**",
        f"- Sensors reporting at least one positive speed: **{n_pos_sensors:,}**",
        f"- Valid rows at speed-reporting sensors: **{summary['rows']:,}**",
        f"- Positive-speed rows there: **{summary['pos_rows']:,}**",
        f"- speed=0 with flow>0 rows there: **{summary['zero_with_flow']:,}** "
        f"({summary['zero_with_flow_pct']}%)",
        f"- Per-sensor zero-speed share p10/p50/p90: {summary['per_sensor_pcts']}", "",
        "| bucket | sensors |", "|---|---:|",
    ]
    for r in buckets.collect():
        lines.append(f"| {r.bucket} | {r['count']:,} |")
    lines += ["", "## Decision",
              "Readings with speed <= 0 while flow > 0 are treated as **no_speed** in the",
              "congestion layer rather than as stopped traffic, because zero is also the",
              "encoding used by the majority of sensors that never report speed. They stay",
              "in the valid tables and are excluded only from the speed-based classification.",
              "The baseline and T01-T03 already use positive speeds only."]
    with open(os.path.join(REPORTS, "speed_availability.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("written reports/speed_availability.md")
    spark.stop()


if __name__ == "__main__":
    main()
