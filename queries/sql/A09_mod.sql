-- A09 modified: no minimum-count filter
SELECT sensor_id, COUNT(*) AS n,
       ROUND(AVG(speed), 2) AS avg_speed
FROM traffic_valid
WHERE speed > 0
GROUP BY sensor_id
ORDER BY avg_speed ASC
LIMIT 20;
