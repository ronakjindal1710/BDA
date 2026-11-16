-- T02 Occupancy corroboration by ratio band
SELECT FLOOR(t.speed / b.ref_speed * 10) / 10.0 AS ratio_band, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 1) AS pct_at_or_above_crit,
       ROUND(AVG(t.occupancy), 2) AS avg_occ
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0 AND t.is_interpolated = 0 AND b.occ_crit IS NOT NULL
GROUP BY 1
ORDER BY 1;
