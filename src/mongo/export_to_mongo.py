"""export_to_mongo.py -- publish small pre-aggregated results to MongoDB.

MongoDB is the serving layer: it never receives the 150M-row fact table.
Additive measures (n, sum_*) are stored so any downstream $group can recompute
exact weighted averages and agree with Spark to machine precision.
"""
import json
import sys

sys.path.append(".")
from pymongo import MongoClient  # noqa: E402
from pyspark.sql import functions as F  # noqa: E402
from config.settings import (HDFS_CONG, HDFS_BASELINE, RAW_META_PATH,  # noqa: E402
                             META_KEY, MONGO_URI, MONGO_DB, REPORTS)
from src.common import get_spark, banner  # noqa: E402


def clean_doc(o):
    """Make JSON-safe scalar values (Spark may emit NaN / numpy scalars)."""
    if isinstance(o, dict):
        return {k: clean_doc(v) for k, v in o.items()}
    if isinstance(o, list):
        return [clean_doc(v) for v in o]
    if isinstance(o, float):
        if o != o or o in (float("inf"), float("-inf")):  # NaN/inf
            return None
        return o
    return o


def main() -> None:
    spark = get_spark("export_mongo")
    db = MongoClient(MONGO_URI)[MONGO_DB]
    c = spark.read.parquet(HDFS_CONG)
    c.createOrReplaceTempView("cong")
    spark.read.parquet(HDFS_BASELINE).createOrReplaceTempView("base")

    def push(name, sdf, limit=500_000):
        n = sdf.count()
        assert n <= limit, f"{name}: {n} rows is too large for MongoDB; aggregate more"
        docs = [clean_doc(json.loads(s)) for s in sdf.toJSON().collect()]
        db[name].drop()
        if docs:
            db[name].insert_many(docs, ordered=False)
        print(f"{name}: {len(docs)} documents")
        return len(docs)

    LEVELS = ("SUM(CASE WHEN level='moderate' THEN 1 ELSE 0 END) AS n_moderate, "
              "SUM(CASE WHEN level='heavy' THEN 1 ELSE 0 END) AS n_heavy, "
              "SUM(CASE WHEN level IN ('normal','moderate','heavy') THEN 1 ELSE 0 END) AS n_eval")

    # Speed is stored twice on purpose: sum_speed/n reproduces the raw (zero
    # included) mean that M2 validates against Spark, while sum_speed_pos /
    # n_speed_pos give the meaningful mean of positive-speed readings.
    SPEED = ("SUM(speed) AS sum_speed, "
             "SUM(CASE WHEN speed > 0 THEN speed END) AS sum_speed_pos, "
             "SUM(CASE WHEN speed > 0 THEN 1 ELSE 0 END) AS n_speed_pos")

    counts = {}
    counts["hourly_stats"] = push("hourly_stats", spark.sql(f"""
      SELECT month, CASE WHEN is_weekend THEN 'weekend' ELSE 'weekday' END AS day_type, hour,
             COUNT(*) AS n, {SPEED}, SUM(flow) AS sum_flow,
             SUM(occupancy) AS sum_occ, {LEVELS}
      FROM cong GROUP BY month, is_weekend, hour"""))

    counts["monthly_stats"] = push("monthly_stats", spark.sql(f"""
      SELECT month, COUNT(*) AS n, {SPEED}, SUM(flow) AS sum_flow,
             SUM(occupancy) AS sum_occ, AVG(speed) AS avg_speed,
             ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed_pos,
             AVG(flow) AS avg_flow,
             {LEVELS}
      FROM cong GROUP BY month"""))

    counts["sensor_month_congestion"] = push("sensor_month_congestion", spark.sql(f"""
      SELECT sensor_id, month, COUNT(*) AS n, AVG(speed) AS avg_speed,
             ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed_pos,
             {LEVELS}
      FROM cong GROUP BY sensor_id, month"""))

    hourly = spark.sql("""
      SELECT sensor_id, hour, COUNT(*) AS n,
             SUM(CASE WHEN speed > 0 THEN speed END) AS sum_speed,
             SUM(CASE WHEN speed > 0 THEN 1 ELSE 0 END) AS n_speed,
             SUM(flow) AS sum_flow,
             SUM(CASE WHEN level IN ('moderate','heavy') THEN 1 ELSE 0 END) AS n_cong,
             SUM(CASE WHEN level IN ('normal','moderate','heavy') THEN 1 ELSE 0 END) AS n_eval
      FROM cong GROUP BY sensor_id, hour""")
    hourly.createOrReplaceTempView("sensor_hour")

    counts["sensor_profiles"] = push("sensor_profiles", spark.sql("""
      SELECT h.sensor_id AS _id,
             SUM(h.n) AS n_valid,
             ROUND(SUM(h.sum_speed) / NULLIF(SUM(h.n_speed), 0), 3) AS avg_speed,
             ROUND(b.ref_speed, 3) AS ref_speed,
             b.occ_crit,
             ROUND(100.0 * SUM(h.n_cong) / NULLIF(SUM(h.n_eval), 0), 3) AS cong_pct,
             COLLECT_LIST(NAMED_STRUCT(
                'hour', h.hour, 'n', h.n,
                'avg_speed', ROUND(h.sum_speed / NULLIF(h.n_speed, 0), 3),
                'avg_flow', ROUND(h.sum_flow / NULLIF(h.n, 0), 2),
                'cong_pct', ROUND(100.0 * h.n_cong / NULLIF(h.n_eval, 0), 3))) AS hourly
      FROM sensor_hour h
      LEFT JOIN base b ON h.sensor_id = b.sensor_id
      GROUP BY h.sensor_id, b.ref_speed, b.occ_crit"""))

    meta = (spark.read.option("header", True).option("inferSchema", True)
            .option("encoding", "UTF-8").csv(RAW_META_PATH)
            .withColumnRenamed(META_KEY, "_id")
            .withColumn("_id", F.col("_id").cast("string")))
    # GeoJSON point only when both coordinates exist.
    meta = meta.withColumn("location", F.expr(
        "CASE WHEN longitude IS NOT NULL AND latitude IS NOT NULL "
        "THEN named_struct('type', 'Point', 'coordinates', array(longitude, latitude)) END"))
    counts["sensors_meta"] = push("sensors_meta", meta)

    db.hourly_stats.create_index([("month", 1), ("day_type", 1), ("hour", 1)])
    db.sensor_month_congestion.create_index([("sensor_id", 1), ("month", 1)])
    db.sensor_profiles.create_index([("_id", 1)])
    db.sensors_meta.create_index([("location", "2dsphere")])

    with open(f"{REPORTS}/mongo_export_counts.json", "w", encoding="utf-8") as fh:
        json.dump(counts, fh, indent=2)
    banner("MONGO EXPORT")
    for k, v in counts.items():
        print(f"{k}: {v}")
    print("database:", MONGO_DB, "collections:", sorted(db.list_collection_names()))
    spark.stop()


if __name__ == "__main__":
    main()
