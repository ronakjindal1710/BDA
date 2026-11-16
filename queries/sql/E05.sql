-- E05 Weekday vs weekend behaviour
SELECT is_weekend, COUNT(*) AS n,
       ROUND(AVG(speed), 2) AS mean_speed,
       percentile_approx(speed, 0.5) AS median_speed,
       ROUND(STDDEV(speed), 2) AS sd_speed,
       ROUND(AVG(flow), 2) AS mean_flow,
       percentile_approx(flow, 0.5) AS median_flow
FROM traffic_valid
WHERE flow > 0 AND speed > 0
GROUP BY is_weekend
ORDER BY is_weekend;
