-- D03 Congestion on a 0.01-degree grid (~1.1 km latitude cells)
SELECT ROUND(m.lat, 2) AS lat_cell, ROUND(m.lon, 2) AS lon_cell,
       COUNT(DISTINCT c.sensor_id) AS sensors, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN c.level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval c
JOIN sensors m ON c.sensor_id = m.sensor_id
GROUP BY 1, 2
HAVING COUNT(DISTINCT c.sensor_id) >= 3
ORDER BY pct_congested DESC;
