-- A04 modified: tails by month
SELECT month,
       MIN(speed) AS min_speed,
       MAX(speed) AS max_speed,
       percentile_approx(speed, array(0.01, 0.5, 0.99), 10000) AS p01_p50_p99
FROM traffic_valid
WHERE speed > 0
GROUP BY month
ORDER BY month;
