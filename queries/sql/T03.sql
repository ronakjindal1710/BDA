-- T03 Sensitivity of the congested share to the threshold (single pass)
SELECT COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.40 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_040,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.50 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_050,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.60 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_060,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.70 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_070,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.75 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_075,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.80 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_080
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0 AND t.is_interpolated = 0;
