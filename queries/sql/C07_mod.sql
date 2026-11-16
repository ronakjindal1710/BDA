-- C07 modified: weekends instead of weekdays
WITH d AS (
  SELECT sensor_id, hour, month, day,
         MAX(CASE WHEN level IN ('moderate','heavy') THEN 1 ELSE 0 END) AS cong_day
  FROM cong_eval
  WHERE is_weekend
  GROUP BY sensor_id, hour, month, day
)
SELECT sensor_id, hour, COUNT(*) AS days_observed, SUM(cong_day) AS days_congested,
       ROUND(100 * AVG(cong_day), 1) AS pct_days
FROM d
GROUP BY sensor_id, hour
HAVING COUNT(*) >= 15
ORDER BY pct_days DESC
LIMIT 30;
