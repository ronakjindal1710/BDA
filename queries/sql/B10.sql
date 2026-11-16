-- B10 Within-year (quarterly) variation
SELECT CEIL(month / 3) AS quarter,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       COUNT(*) AS n
FROM traffic_valid
GROUP BY 1
ORDER BY 1;
