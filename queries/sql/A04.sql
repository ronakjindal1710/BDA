-- A04 Speed extremes and tails
SELECT MIN(speed) AS min_speed,
       MAX(speed) AS max_speed,
       percentile_approx(speed, array(0.01, 0.5, 0.99), 10000) AS p01_p50_p99
FROM traffic_valid;
