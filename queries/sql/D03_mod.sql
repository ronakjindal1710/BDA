-- D03 modified: coarser 0.1-degree cells (~11 km)
SELECT ROUND(m.lat, 1) AS lat_cell, ROUND(m.lon, 1) AS lon_cell,
       COUNT(DISTINCT c.sensor_id) AS sensors, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN c.level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval c
JOIN sensors m ON c.sensor_id = m.sensor_id
GROUP BY 1, 2
ORDER BY pct_congested DESC;
