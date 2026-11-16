"""Reconcile the speed-reporting sensor counts (raw vs valid layer)."""
import sys

sys.path.append(".")
from pyspark.sql import functions as F  # noqa: E402
from src.common import get_spark  # noqa: E402

s = get_spark("speed_sensors")
t = s.read.parquet("data/lake/clean")
t.createOrReplaceTempView("t")
s.sql("""
  SELECT
    COUNT(DISTINCT CASE WHEN speed > 0 THEN sensor_id END) AS sensors_pos_all,
    COUNT(DISTINCT CASE WHEN speed > 0 AND is_valid THEN sensor_id END) AS sensors_pos_valid,
    COUNT(DISTINCT sensor_id) AS sensors_all,
    COUNT(DISTINCT CASE WHEN is_valid THEN sensor_id END) AS sensors_valid,
    SUM(CASE WHEN speed > 0 THEN 1 ELSE 0 END) AS rows_pos,
    SUM(CASE WHEN speed > 0 AND is_valid THEN 1 ELSE 0 END) AS rows_pos_valid
  FROM t""").show(truncate=False)
s.stop()
