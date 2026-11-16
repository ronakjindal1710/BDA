"""build_baseline.py -- per-sensor free-flow speed and critical occupancy.

ref_speed : P85 of the sensor's valid, non-interpolated, positive-speed
            readings with flow > 0 (traffic-engineering free-flow convention).
occ_crit  : whole-percent occupancy at which the sensor's mean flow peaks
            (classic flow-occupancy capacity point), from bins with >=30 rows.

Run before build_congestion.py and before T01-T03.
"""
import json
import sys

sys.path.append(".")
from config.settings import HDFS_BASELINE, OCC_MAX, CONG_MIN_BASE, REPORTS  # noqa: E402
from src.common import get_spark, timed, banner  # noqa: E402
from src.spark_apps.views import load_views  # noqa: E402


def main() -> None:
    spark = get_spark("build_baseline")
    load_views(spark, with_congestion=False)

    speed_ref = spark.sql(f"""
      SELECT sensor_id,
             percentile_approx(speed, 0.85, 10000) AS ref_speed,
             percentile_approx(speed, 0.50, 10000) AS median_speed,
             COUNT(*) AS n_base
      FROM traffic_valid
      WHERE is_interpolated = 0 AND flow > 0 AND speed > 0
      GROUP BY sensor_id
      HAVING COUNT(*) >= {CONG_MIN_BASE}
    """)

    occ_crit = spark.sql(f"""
      WITH bins AS (
        SELECT sensor_id,
               CAST(ROUND(occupancy * 100.0 / {OCC_MAX}) AS INT) AS occ_bin,
               AVG(flow) AS avg_flow,
               COUNT(*) AS n
        FROM traffic_valid
        WHERE is_interpolated = 0 AND flow > 0
        GROUP BY sensor_id, CAST(ROUND(occupancy * 100.0 / {OCC_MAX}) AS INT)
        HAVING COUNT(*) >= 30
      ), r AS (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY sensor_id ORDER BY avg_flow DESC, occ_bin ASC) AS rn
        FROM bins
      )
      SELECT sensor_id, occ_bin AS occ_crit, avg_flow AS occ_crit_flow, n AS n_occ
      FROM r WHERE rn = 1 AND occ_bin > 0
    """)

    base = speed_ref.join(occ_crit, "sensor_id", "left")
    with timed("baseline"):
        (base.coalesce(1).write.mode("overwrite").parquet(HDFS_BASELINE))

    b = spark.read.parquet(HDFS_BASELINE)
    banner("SENSOR BASELINE")
    print("sensors with a baseline:", b.count())
    b.describe("ref_speed", "median_speed", "occ_crit", "n_base", "occ_crit_flow").show()
    b.orderBy("ref_speed").show(5, truncate=False)
    b.orderBy(b.ref_speed.desc()).show(5, truncate=False)
    print("sensors missing occ_crit:", b.filter("occ_crit IS NULL").count())
    summary = {
        "min_base": CONG_MIN_BASE,
        "sensors": b.count(),
        "missing_occ_crit": b.filter("occ_crit IS NULL").count(),
        "ref_speed": {k: float(v) for k, v in
                      b.selectExpr("min(ref_speed) AS min", "avg(ref_speed) AS mean",
                                   "max(ref_speed) AS max").first().asDict().items()},
        "occ_crit": {k: float(v) for k, v in
                     b.selectExpr("min(occ_crit) AS min", "avg(occ_crit) AS mean",
                                  "max(occ_crit) AS max").first().asDict().items()
                     if v is not None},
        "n_base": {k: int(v) for k, v in
                   b.selectExpr("min(n_base) AS min", "avg(n_base) AS mean",
                                "max(n_base) AS max").first().asDict().items()},
    }
    with open(f"{REPORTS}/baseline_summary.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps(summary, indent=2))
    spark.stop()


if __name__ == "__main__":
    main()
