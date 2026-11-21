"""Execute the M1-M6 MongoDB aggregation pipelines and save their results.

Equivalent Spark SQL twins live in src/validation/validate_all.py (M2) and
reports/mongo_pipelines.json is the execution evidence.
"""
import json
import sys

sys.path.append(".")
from pymongo import MongoClient  # noqa: E402
from config.settings import MONGO_URI, MONGO_DB, REPORTS  # noqa: E402

PIPELINES = {
    "M1_top10_july": ("sensor_month_congestion", [
        {"$match": {"month": 7, "n_eval": {"$gte": 1000}}},
        {"$project": {"sensor_id": 1,
                      "cong_pct": {"$round": [{"$multiply": [
                          {"$divide": [{"$add": ["$n_moderate", "$n_heavy"]}, "$n_eval"]}, 100]}, 2]}}},
        {"$sort": {"cong_pct": -1}}, {"$limit": 10}]),
    "M2_summer_hourly_speed": ("hourly_stats", [
        {"$match": {"month": {"$in": [6, 7, 8]}}},
        {"$group": {"_id": "$hour", "n": {"$sum": "$n"}, "s": {"$sum": "$sum_speed"}}},
        {"$project": {"_id": 0, "hour": "$_id", "avg_speed": {"$divide": ["$s", "$n"]}}},
        {"$sort": {"hour": 1}}]),
    "M3_slowest_hour": ("sensor_profiles", [
        {"$unwind": "$hourly"},
        {"$match": {"hourly.avg_speed": {"$ne": None}}},
        {"$sort": {"_id": 1, "hourly.avg_speed": 1}},
        {"$group": {"_id": "$_id",
                    "slowest_hour": {"$first": "$hourly.hour"},
                    "speed_then": {"$first": "$hourly.avg_speed"}}},
        {"$limit": 10}]),
    "M4_congestion_by_district": ("sensor_month_congestion", [
        {"$match": {"month": 7}},
        {"$lookup": {"from": "sensors_meta", "localField": "sensor_id",
                     "foreignField": "_id", "as": "meta"}},
        {"$unwind": "$meta"},
        {"$group": {"_id": "$meta.district", "sensors": {"$addToSet": "$sensor_id"},
                    "heavy": {"$sum": "$n_heavy"}, "n_eval": {"$sum": "$n_eval"}}},
        {"$project": {"sensors": {"$size": "$sensors"},
                      "heavy_pct": {"$cond": [
                          {"$gt": ["$n_eval", 0]},
                          {"$round": [{"$multiply": [{"$divide": ["$heavy", "$n_eval"]}, 100]}, 2]},
                          0.0
                      ]}}},
        {"$sort": {"heavy_pct": -1}}]),
    "M5_weekday_weekend": ("hourly_stats", [
        {"$group": {"_id": "$day_type", "n": {"$sum": "$n"},
                    "s": {"$sum": "$sum_speed"}, "f": {"$sum": "$sum_flow"}}},
        {"$project": {"avg_speed": {"$divide": ["$s", "$n"]},
                      "avg_flow": {"$divide": ["$f", "$n"]}}}]),
    "M6_month_over_month": ("monthly_stats", [
        {"$setWindowFields": {"sortBy": {"month": 1},
                              "output": {"prev": {"$shift": {"output": "$avg_speed", "by": -1}}}}},
        {"$project": {"month": 1, "avg_speed": 1,
                      "change": {"$subtract": ["$avg_speed", "$prev"]}}}]),
}


def main():
    db = MongoClient(MONGO_URI)[MONGO_DB]
    out = {}
    for name, (coll, pipeline) in PIPELINES.items():
        rows = list(db[coll].aggregate(pipeline))
        out[name] = rows
        print(f"\n=== {name} ({len(rows)} docs) ===")
        for r in rows[:15]:
            print(r)
    with open(f"{REPORTS}/mongo_pipelines.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, default=str)
    print(f"\nSaved {REPORTS}/mongo_pipelines.json")


if __name__ == "__main__":
    main()
