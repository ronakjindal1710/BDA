-- C10 Intensity vs congestion level
SELECT level, COUNT(*) AS n,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(occupancy), 3) AS avg_occ,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM congestion
GROUP BY level
ORDER BY avg_flow DESC;
