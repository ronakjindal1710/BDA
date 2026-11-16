"""inspect_04_metadata.py -- can traffic join to metadata, and are coordinates present?"""
import sys

sys.path.append(".")
from pyspark.sql import functions as F  # noqa: E402
from config.settings import COL, RAW_TRAFFIC_PATH, RAW_META_PATH, META_KEY  # noqa: E402
from src.common import get_spark  # noqa: E402


def main() -> None:
    spark = get_spark("gomo-meta")
    meta = (spark.read.option("header", True).option("inferSchema", True)
            .option("encoding", "UTF-8").csv(RAW_META_PATH))
    print("== metadata schema ==")
    meta.printSchema()
    print("== metadata sample ==")
    meta.show(5, truncate=False)
    print("metadata rows:", meta.count(), "distinct key:", meta.select(META_KEY).distinct().count())

    traffic_ids = (spark.read.option("header", True)
                   .option("timestampFormat", "yyyy-MM-dd HH:mm:ss")
                   .csv(RAW_TRAFFIC_PATH).select(COL["sensor"]).distinct())
    n_traffic = traffic_ids.count()
    print("traffic sensors :", n_traffic)
    print("traffic w/o metadata:", traffic_ids.join(meta, traffic_ids[COL["sensor"]] == meta[META_KEY], "left_anti").count())
    print("metadata w/o traffic:", meta.join(traffic_ids, meta[META_KEY] == traffic_ids[COL["sensor"]], "left_anti").count())

    print("\n== metadata completeness ==")
    meta.select([F.sum(F.col(c).isNull().cast("int")).alias(c) for c in meta.columns]).show(truncate=False)
    for c in ("latitude", "longitude", "district", "element_type", "max_speed", "lanes", "osm_name"):
        if c in meta.columns:
            print(c, "nulls:", meta.filter(F.col(c).isNull()).count())
    print("\n== categorical distributions ==")
    for c in ("element_type", "district"):
        if c in meta.columns:
            meta.groupBy(c).count().orderBy(F.desc("count")).show(30, truncate=False)
    if "latitude" in meta.columns and "longitude" in meta.columns:
        meta.agg(F.min("latitude"), F.max("latitude"), F.min("longitude"), F.max("longitude")).show()
    spark.stop()


if __name__ == "__main__":
    main()
