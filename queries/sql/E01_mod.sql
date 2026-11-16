-- E01 modified: weekend only
SELECT 'speed' AS variable, ROUND(AVG(speed), 3) AS mean,
       ROUND(STDDEV(speed), 3) AS sd, MIN(speed) AS min,
       percentile_approx(speed, array(0.05, 0.25, 0.5, 0.75, 0.95), 10000) AS pcts,
       MAX(speed) AS max
FROM traffic_valid WHERE is_weekend AND flow > 0 AND speed > 0
UNION ALL
SELECT 'flow', ROUND(AVG(flow), 3), ROUND(STDDEV(flow), 3), MIN(flow),
       percentile_approx(flow, array(0.05, 0.25, 0.5, 0.75, 0.95), 10000), MAX(flow)
FROM traffic_valid WHERE is_weekend
UNION ALL
SELECT 'occupancy', ROUND(AVG(occupancy), 3), ROUND(STDDEV(occupancy), 3), MIN(occupancy),
       percentile_approx(occupancy, array(0.05, 0.25, 0.5, 0.75, 0.95), 10000), MAX(occupancy)
FROM traffic_valid WHERE is_weekend;
