-- A02 modified: sensors with at least 2,000 valid rows
SELECT COUNT(*) AS sensors_ge_2000_valid
FROM (SELECT sensor_id FROM traffic_valid GROUP BY sensor_id HAVING COUNT(*) >= 2000) s;
