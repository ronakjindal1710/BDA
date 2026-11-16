-- D01 modified: join baseline reference speed
SELECT s.sensor_id, s.lat, s.lon, ROUND(b.ref_speed, 2) AS ref_speed
FROM sensors s
LEFT JOIN sensor_baseline b ON s.sensor_id = b.sensor_id
WHERE s.lat IS NOT NULL AND s.lon IS NOT NULL;
