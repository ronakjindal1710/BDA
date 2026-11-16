-- B06 modified: median next to the mean
SELECT month,
       ROUND(AVG(flow), 2) AS avg_flow,
       percentile_approx(flow, 0.5) AS median_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY month
ORDER BY month;
