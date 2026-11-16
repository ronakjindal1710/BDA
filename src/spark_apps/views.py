"""Register the analytical views used by every query.

traffic       : all clean rows (including invalid) -- data-quality questions
traffic_valid : is_valid = true                      -- all analytics
sensors       : metadata joined view with sensor_id, lat, lon
congestion    : labelled rows (built by build_congestion.py)
cong_eval     : labels normal/moderate/heavy only (congestion can be judged)
sensor_baseline / episodes : small result tables
"""
import sys

sys.path.append(".")
from pyspark.sql import functions as F  # noqa: E402
from config.settings import (HDFS_CLEAN, HDFS_CONG, HDFS_BASELINE,  # noqa: E402
                             HDFS_EPISODES, RAW_META_PATH, META_KEY,
                             META_LAT, META_LON)


def load_views(spark, with_congestion: bool = True):
    spark.read.parquet(HDFS_CLEAN).createOrReplaceTempView("traffic")
    spark.sql("CREATE OR REPLACE TEMP VIEW traffic_valid AS SELECT * FROM traffic WHERE is_valid")

    try:
        m = (spark.read.option("header", True).option("inferSchema", True)
             .option("encoding", "UTF-8").csv(RAW_META_PATH))
        m = m.withColumn("sensor_id", F.col(META_KEY).cast("string"))
        if META_LAT and META_LON:
            m = (m.withColumn("lat", F.col(META_LAT).cast("double"))
                   .withColumn("lon", F.col(META_LON).cast("double")))
        m = m.dropDuplicates(["sensor_id"])
        m.createOrReplaceTempView("sensors")
    except Exception as e:  # noqa: BLE001
        print("sensors view unavailable:", type(e).__name__, e)

    # The baseline is built before the congestion layer (T01-T03 need it), so it
    # is registered independently: a missing congestion layer must not hide it.
    try:
        spark.read.parquet(HDFS_BASELINE).createOrReplaceTempView("sensor_baseline")
    except Exception as e:  # noqa: BLE001
        print("sensor_baseline view unavailable:", type(e).__name__, e)

    if with_congestion:
        try:
            spark.read.parquet(HDFS_CONG).createOrReplaceTempView("congestion")
            spark.sql("""CREATE OR REPLACE TEMP VIEW cong_eval AS
                         SELECT * FROM congestion
                         WHERE level IN ('normal','moderate','heavy')""")
        except Exception as e:  # noqa: BLE001
            print("congestion views not built yet:", type(e).__name__, e)
    try:
        spark.read.parquet(HDFS_EPISODES).createOrReplaceTempView("episodes")
    except Exception as e:  # noqa: BLE001
        print("episodes view unavailable:", type(e).__name__, e)
    return spark
