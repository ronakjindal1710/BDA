-- C11 modified: same equal-sensor weighting for the weekday x hour heat map
WITH s AS (
  SELECT sensor_id, dow, hour, COUNT(*) AS n,
         AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS frac
  FROM cong_eval
  GROUP BY sensor_id, dow, hour
)
SELECT dow, hour, COUNT(*) AS sensors,
       ROUND(100 * AVG(frac), 2) AS pct_congested_equal_sensor,
       ROUND(100 * SUM(frac * n) / SUM(n), 2) AS pct_congested_pooled
FROM s
GROUP BY dow, hour
ORDER BY dow, hour;
