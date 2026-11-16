-- B03 modified: same hours with speed and occupancy
SELECT hour, ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(occupancy), 3) AS avg_occ
FROM traffic_valid
GROUP BY hour
ORDER BY avg_flow ASC
LIMIT 3;
