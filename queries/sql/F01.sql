-- F01 GROUP BY + HAVING + CTE: sensors slower than the network average
WITH net AS (SELECT AVG(speed) AS a FROM traffic_valid WHERE flow > 0 AND speed > 0)
SELECT sensor_id, ROUND(AVG(speed), 2) AS avg_speed, COUNT(*) AS n
FROM traffic_valid CROSS JOIN net
WHERE flow > 0 AND speed > 0
GROUP BY sensor_id, net.a
HAVING COUNT(*) >= 2000 AND AVG(speed) < net.a
ORDER BY avg_speed
LIMIT 20;
