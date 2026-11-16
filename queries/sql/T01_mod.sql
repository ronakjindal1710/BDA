-- T01 modified: 0.10 ratio bins
SELECT FLOOR(t.speed / b.ref_speed * 10) / 10.0 AS ratio_bin, COUNT(*) AS n
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0 AND t.is_interpolated = 0
GROUP BY 1
ORDER BY 1;
