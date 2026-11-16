-- B02 modified: rank by occupancy instead of flow
SELECT hour, ROUND(AVG(occupancy), 3) AS avg_occ,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY hour
ORDER BY avg_occ DESC
LIMIT 3;
