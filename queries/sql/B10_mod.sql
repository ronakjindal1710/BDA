-- B10 modified: monthly detail
SELECT month,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       COUNT(*) AS n
FROM traffic_valid
GROUP BY month
ORDER BY month;
