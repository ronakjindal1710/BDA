-- B07 Morning vs evening peak (windows set from B01/B02)
SELECT CASE WHEN hour BETWEEN 7 AND 9 THEN 'AM peak'
            WHEN hour BETWEEN 16 AND 19 THEN 'PM peak'
            ELSE 'Off-peak' END AS period,
       is_weekend,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(occupancy), 3) AS avg_occ
FROM traffic_valid
GROUP BY 1, 2
ORDER BY 1, 2;
