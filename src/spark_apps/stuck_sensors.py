"""Detect sensors whose reported speed is implausibly stuck at walking pace.

Some GO-MO detectors report a nearly constant 0-1 km/h for months (e.g. sensor
7119 from August 2024).  Those readings are not deleted, but they create very
long congestion episodes and dominate hotspot rankings, so they are quantified
here and the caveat is carried into the report.

A sensor-month is flagged when its median positive speed is <= 5 km/h on at
least 500 readings; a sensor is "stuck" when it has >= 3 such consecutive months.
"""
import os
import sys

sys.path.append(".")
from pyspark.sql import functions as F, Window  # noqa: E402
from config.settings import REPORTS  # noqa: E402
from src.common import get_spark, banner  # noqa: E402

OUT = os.path.join(REPORTS, "stuck_sensors.md")
THRESHOLD = 5.0
MIN_MONTH_ROWS = 500
MIN_MONTHS = 3


def main() -> None:
    spark = get_spark("stuck_sensors")
    c = spark.read.parquet("data/lake/congestion")
    m = (c.filter("speed > 0")
         .groupBy("sensor_id", "month")
         .agg(F.count("*").alias("n"),
              F.expr("percentile_approx(speed, 0.5)").alias("med_speed"),
              F.round(F.avg("speed"), 1).alias("avg_speed")))
    flagged = m.filter(f"med_speed <= {THRESHOLD} AND n >= {MIN_MONTH_ROWS}")

    w = Window.partitionBy("sensor_id").orderBy("month")
    run = (flagged.withColumn("prev", F.lag("month").over(w))
           .withColumn("brk", F.when((F.col("month") - F.col("prev")).isNull()
                                     | (F.col("month") - F.col("prev") > 1), 1).otherwise(0))
           .withColumn("grp", F.sum("brk").over(w)))
    streaks = (run.groupBy("sensor_id", "grp")
               .agg(F.count("*").alias("months"),
                    F.min("month").alias("from_month"), F.max("month").alias("to_month"))
               .filter(f"months >= {MIN_MONTHS}"))
    n_stuck = streaks.select("sensor_id").distinct().count()

    banner("STUCK-SPEED DETECTORS")
    print(f"sensor-months with median speed <= {THRESHOLD} km/h: {flagged.count():,} "
          f"across {flagged.select('sensor_id').distinct().count():,} sensors")
    print(f"sensors with >= {MIN_MONTHS} consecutive such months: {n_stuck:,}")
    streaks.orderBy(F.desc("months")).show(20, truncate=False)

    lines = ["# Stuck-speed detector diagnostic", "",
             f"- Sensor-months with median positive speed <= {THRESHOLD} km/h "
             f"({MIN_MONTH_ROWS}+ readings): **{flagged.count():,}** across "
             f"**{flagged.select('sensor_id').distinct().count():,}** sensors.",
             f"- Sensors with at least {MIN_MONTHS} consecutive such months: **{n_stuck:,}**.",
             "",
             "These detectors report a near-constant walking-pace speed for months.  The",
             "readings are real records and are kept, but they generate very long",
             "congestion episodes and rank at the top of the hotspot lists.  The report",
             "therefore interprets hotspot rankings as detector diagnostics as well as",
             "traffic evidence, and uses episode-duration percentiles rather than the",
             "maximum.", "",
             "| sensor | consecutive months | from | to |", "|---|---:|---:|---:|"]
    for r in streaks.orderBy(F.desc("months")).limit(25).collect():
        lines.append(f"| {r.sensor_id} | {r.months} | {r.from_month} | {r.to_month} |")
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("written", OUT)
    spark.stop()


if __name__ == "__main__":
    main()
