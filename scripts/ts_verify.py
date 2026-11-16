"""Verify the stored wall-clock timestamps through SQL formatting (session TZ = UTC)."""
import sys

sys.path.append(".")
from config.settings import HDFS_RAW24
from src.common import get_spark

s = get_spark("ts_verify")
df = s.read.parquet(HDFS_RAW24)
df.createOrReplaceTempView("r")
s.sql("""SELECT date_format(MIN(ts), 'yyyy-MM-dd HH:mm:ss') AS min_ts,
                date_format(MAX(ts), 'yyyy-MM-dd HH:mm:ss') AS max_ts,
                COUNT(*) AS n FROM r""").show(truncate=False)
s.sql("""SELECT date_format(ts, 'yyyy-MM-dd HH:mm:ss') AS ts,
                hour(ts) AS hour, month(ts) AS month, traffic_intensity, avg_speed
         FROM r ORDER BY ts LIMIT 5""").show(truncate=False)
s.sql("""SELECT year(ts) AS y, COUNT(*) AS n FROM r GROUP BY y ORDER BY y""").show()
s.stop()
