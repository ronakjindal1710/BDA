-- B07 modified: windows widened by one hour
SELECT CASE WHEN hour BETWEEN 6 AND 10 THEN 'AM peak wide'
            WHEN hour BETWEEN 15 AND 20 THEN 'PM peak wide'
            ELSE 'Off-peak' END AS period,
       is_weekend,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(occupancy), 3) AS avg_occ
FROM traffic_valid
GROUP BY 1, 2
ORDER BY 1, 2;
