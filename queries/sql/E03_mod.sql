-- E03 modified: exclude interpolated readings
WITH c AS (
  SELECT sensor_id,
         corr(occupancy, speed) AS r_occ_speed,
         corr(flow, speed) AS r_flow_speed
  FROM traffic_valid
  WHERE flow > 0 AND speed > 0 AND is_interpolated = 0
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
)
SELECT percentile_approx(r_occ_speed, array(0.1, 0.5, 0.9)) AS occ_speed_p10_p50_p90,
       percentile_approx(r_flow_speed, array(0.1, 0.5, 0.9)) AS flow_speed_p10_p50_p90,
       COUNT(*) AS sensors
FROM c;
