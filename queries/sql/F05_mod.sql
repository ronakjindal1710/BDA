-- F05 modified: compare with the overall median flow
SELECT hour, ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
GROUP BY hour
HAVING AVG(flow) > (SELECT percentile_approx(flow, 0.5) FROM traffic_valid)
ORDER BY hour;
