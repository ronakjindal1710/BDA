-- F02 Multiple-column aggregation
SELECT month, is_weekend, hour, COUNT(*) AS n,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
GROUP BY month, is_weekend, hour
ORDER BY month, is_weekend, hour;
