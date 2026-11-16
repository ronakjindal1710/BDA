-- F05 Hours whose mean flow exceeds the overall mean flow
SELECT hour, ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
GROUP BY hour
HAVING AVG(flow) > (SELECT AVG(flow) FROM traffic_valid)
ORDER BY hour;
