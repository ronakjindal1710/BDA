"""Inspect the longest episodes to validate the episode construction."""
import sys

sys.path.append(".")
from src.common import get_spark  # noqa: E402

s = get_spark("ep_check")
e = s.read.parquet("data/lake/results/episodes")
e.createOrReplaceTempView("e")
s.sql("""SELECT COUNT(*) AS n, MAX(duration_min) AS max_min,
                SUM(CASE WHEN duration_min > 1440 THEN 1 ELSE 0 END) AS over_1day
         FROM e""").show(truncate=False)
s.sql("""SELECT * FROM e ORDER BY duration_min DESC LIMIT 5""").show(truncate=False)
worst = s.sql("SELECT * FROM e ORDER BY duration_min DESC LIMIT 1").first()
if worst:
    s.sql(f"""SELECT level, COUNT(*) AS n, MIN(ts) AS a, MAX(ts) AS b
              FROM congestion WHERE sensor_id = '{worst.sensor_id}' AND ts BETWEEN
              '{worst.start_ts}' AND '{worst.end_ts}'
              GROUP BY level ORDER BY level""").show(truncate=False)
s.stop()
