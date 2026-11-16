-- F10 modified: weekday vs weekend within each week
SELECT CAST(date_trunc('week', ts) AS DATE) AS week_start, is_weekend,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY 1, 2
ORDER BY 1, 2;
