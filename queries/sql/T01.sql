-- T01 Speed-ratio histogram (0.05 bins) for the valley/shoulder test
SELECT FLOOR(t.speed / b.ref_speed * 20) / 20.0 AS ratio_bin, COUNT(*) AS n
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0 AND t.is_interpolated = 0
GROUP BY 1
ORDER BY 1;
