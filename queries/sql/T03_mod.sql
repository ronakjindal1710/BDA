-- T03 modified: heavy-congestion share by threshold (requires occupancy at crit)
SELECT COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.45 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_045,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.50 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_050,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.55 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_055,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.60 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_060,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.65 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_065,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.70 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_070
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0 AND t.is_interpolated = 0 AND b.occ_crit IS NOT NULL;
