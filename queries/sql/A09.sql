-- A09 Sensor-wise average speed (lowest)
SELECT sensor_id, COUNT(*) AS n,
       ROUND(AVG(speed), 2) AS avg_speed
FROM traffic_valid
WHERE speed > 0
GROUP BY sensor_id
HAVING COUNT(*) >= 2000
ORDER BY avg_speed ASC
LIMIT 20;
