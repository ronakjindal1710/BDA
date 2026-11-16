-- A10 modified: compare flow and speed by month
SELECT month,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       SUM(flow) AS total_flow
FROM traffic_valid
GROUP BY month
ORDER BY month;
