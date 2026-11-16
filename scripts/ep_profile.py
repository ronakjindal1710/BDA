"""Monthly speed profile of the sensors with the longest episodes."""
import sys

sys.path.append(".")
from pyspark.sql import functions as F  # noqa: E402
from src.common import get_spark  # noqa: E402

s = get_spark("ep_profile")
c = s.read.parquet("data/lake/congestion")
c.createOrReplaceTempView("c")
s.sql("""
  SELECT sensor_id, month, COUNT(*) AS n,
         ROUND(MIN(speed),1) AS min_s, ROUND(AVG(CASE WHEN speed>0 THEN speed END),1) AS avg_pos,
         ROUND(percentile_approx(speed, 0.5),1) AS med,
         SUM(CASE WHEN level='heavy' THEN 1 ELSE 0 END) AS heavy
  FROM c WHERE sensor_id IN ('6836','6843','7119')
  GROUP BY sensor_id, month ORDER BY sensor_id, month""").show(60, truncate=False)
s.stop()
