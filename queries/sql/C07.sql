-- C07 Recurring congestion: share of weekdays with a congested sensor-hour
WITH d AS (
  SELECT sensor_id, hour, month, day,
         MAX(CASE WHEN level IN ('moderate','heavy') THEN 1 ELSE 0 END) AS cong_day
  FROM cong_eval
  WHERE NOT is_weekend
  GROUP BY sensor_id, hour, month, day
)
SELECT sensor_id, hour, COUNT(*) AS days_observed, SUM(cong_day) AS days_congested,
       ROUND(100 * AVG(cong_day), 1) AS pct_days
FROM d
GROUP BY sensor_id, hour
HAVING COUNT(*) >= 50
ORDER BY pct_days DESC
LIMIT 30;
