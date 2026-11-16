-- A10 Monthly traffic intensity
SELECT month,
       ROUND(AVG(flow), 2) AS avg_flow,
       SUM(flow) AS total_flow
FROM traffic_valid
GROUP BY month
ORDER BY month;
