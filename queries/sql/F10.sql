-- F10 Weekly aggregation
SELECT CAST(date_trunc('week', ts) AS DATE) AS week_start,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY 1
ORDER BY 1;
