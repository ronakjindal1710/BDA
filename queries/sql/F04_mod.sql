-- F04 modified: sensors least often below their reference
SELECT t.sensor_id, ROUND(b.ref_speed, 2) AS ref_speed,
       ROUND(100 * AVG(CASE WHEN t.speed < b.ref_speed THEN 1.0 ELSE 0.0 END), 2) AS pct_below_ref
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0
GROUP BY t.sensor_id, b.ref_speed
ORDER BY pct_below_ref ASC
LIMIT 20;
