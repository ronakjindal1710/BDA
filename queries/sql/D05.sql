-- D05 Comparison across Madrid districts (real metadata column)
SELECT CAST(m.district AS INT) AS district,
       COUNT(DISTINCT c.sensor_id) AS sensors,
       ROUND(AVG(CASE WHEN c.speed > 0 THEN c.speed END), 2) AS avg_speed,
       ROUND(100 * AVG(CASE WHEN c.level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval c
JOIN sensors m ON c.sensor_id = m.sensor_id
WHERE m.district IS NOT NULL
GROUP BY CAST(m.district AS INT)
ORDER BY pct_congested DESC;
