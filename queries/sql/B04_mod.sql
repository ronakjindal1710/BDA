-- B04 modified: day x hour heat-map table
SELECT dow, hour, COUNT(*) AS n,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY dow, hour
ORDER BY dow, hour;
