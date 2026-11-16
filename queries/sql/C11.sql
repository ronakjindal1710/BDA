-- C11 Congestion share by hour: pooled readings vs equal sensor weight
-- Pooling readings over-weights sensors that keep reporting speed at night;
-- averaging per-sensor shares weights every sensor once per hour.
WITH s AS (
  SELECT sensor_id, hour, COUNT(*) AS n,
         AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS frac,
         AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END) AS frac_heavy
  FROM cong_eval
  GROUP BY sensor_id, hour
)
SELECT hour,
       COUNT(*) AS sensors,
       SUM(n) AS evaluated_readings,
       ROUND(100 * AVG(frac), 2) AS pct_congested_equal_sensor,
       ROUND(100 * SUM(frac * n) / SUM(n), 2) AS pct_congested_pooled,
       ROUND(100 * AVG(frac_heavy), 2) AS pct_heavy_equal_sensor
FROM s
GROUP BY hour
ORDER BY hour;
