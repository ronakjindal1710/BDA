-- F02 modified: July only
SELECT month, is_weekend, hour, COUNT(*) AS n,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
WHERE month = 7
GROUP BY month, is_weekend, hour
ORDER BY month, is_weekend, hour;
