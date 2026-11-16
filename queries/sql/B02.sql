-- B02 Peak hours by mean flow
SELECT hour, ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
GROUP BY hour
ORDER BY avg_flow DESC
LIMIT 3;
