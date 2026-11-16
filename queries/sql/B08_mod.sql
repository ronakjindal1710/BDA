-- B08 modified: add occupancy to the bands
SELECT CASE WHEN hour < 6 THEN '1 Night 00-05'
            WHEN hour < 10 THEN '2 Morning 06-09'
            WHEN hour < 16 THEN '3 Midday 10-15'
            WHEN hour < 20 THEN '4 Evening 16-19'
            ELSE '5 Late 20-23' END AS band,
       COUNT(*) AS n,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(occupancy), 3) AS avg_occ
FROM traffic_valid
GROUP BY 1
ORDER BY 1;
