"""Summarise the stored congestion labels and episodes (no re-labelling).

Writes reports/congestion_summary.json and reports/congestion_summary.md so the
label distribution, episode counts and evaluability share are recorded once and
read by the report generator and the validation stage.
"""
import json
import sys

sys.path.append(".")
from pyspark.sql import functions as F  # noqa: E402
from config.settings import (HDFS_CONG, HDFS_EPISODES, OCC_MAX,  # noqa: E402
                             T_MODERATE, T_HEAVY, REPORTS)
from src.common import get_spark, banner  # noqa: E402


def main() -> None:
    spark = get_spark("congestion_report")
    c = spark.read.parquet(HDFS_CONG)
    e = spark.read.parquet(HDFS_EPISODES)

    total = c.count()
    counts = {r["level"]: r["count"] for r in c.groupBy("level").count().collect()}
    evaluable = counts.get("normal", 0) + counts.get("moderate", 0) + counts.get("heavy", 0)
    episodes = e.count()
    sensors = c.select("sensor_id").distinct().count()
    dur = e.agg(F.min("duration_min").alias("min"), F.avg("duration_min").alias("mean"),
                F.max("duration_min").alias("max"),
                F.expr("percentile_approx(duration_min, array(0.5, 0.9, 0.99))").alias("pcts")
                ).first().asDict()
    pcts = list(dur.pop("pcts") or [])
    long_ep = e.filter("duration_min > 1440").count()  # longer than one day
    summary = {
        "T_MODERATE": T_MODERATE,
        "T_HEAVY": T_HEAVY,
        "OCC_MAX": OCC_MAX,
        "labeled_rows": total,
        "evaluable_rows": evaluable,
        "evaluable_pct": round(100.0 * evaluable / total, 4) if total else None,
        "levels": counts,
        "episodes": episodes,
        "episodes_longer_than_1_day": long_ep,
        "sensors": sensors,
        "episode_duration_min": {k: float(v) if v is not None else None for k, v in dur.items()},
        "episode_duration_p50_p90_p99": pcts,
    }
    with open(f"{REPORTS}/congestion_summary.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    banner("CONGESTION SUMMARY")
    order = ["normal", "moderate", "heavy", "no_speed", "no_traffic", "unknown"]
    lines = ["# Congestion label summary", "",
             f"- Thresholds: T_MODERATE={T_MODERATE}, T_HEAVY={T_HEAVY}, occupancy scale 0-{OCC_MAX:.0f}",
             f"- Labelled rows: **{total:,}**",
             f"- Evaluable (normal/moderate/heavy): **{evaluable:,}** "
             f"({summary['evaluable_pct']}%)",
             f"- Episodes: **{episodes:,}**  (duration min/mean/max: "
             f"{dur['min']}/{dur['mean']:.1f}/{dur['max']} x 15 min; "
             f"p50/p90/p99: {pcts[0]}/{pcts[1]}/{pcts[2]} x 15 min; "
             f"{long_ep:,} episodes longer than one day)",
             f"- Sensors labelled: **{sensors:,}**", "",
             "| Level | Readings | Share of labelled rows |", "|---|---:|---:|"]
    for k in order:
        if k in counts:
            lines.append(f"| {k} | {counts[k]:,} | {100.0 * counts[k] / total:.3f}% |")
            print(f"{k:12s} {counts[k]:>12,d}  {100.0 * counts[k] / total:7.3f}%")
    with open(f"{REPORTS}/congestion_summary.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nwritten reports/congestion_summary.json / .md")
    spark.stop()


if __name__ == "__main__":
    main()
