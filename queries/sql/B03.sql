-- B03 Lowest-traffic hours
SELECT hour, ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
GROUP BY hour
ORDER BY avg_flow ASC
LIMIT 3;
