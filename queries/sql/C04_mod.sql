-- C04 modified: stricter 5th-percentile cut
WITH s AS (
  SELECT sensor_id, percentile_approx(speed, 0.5, 10000) AS med_speed, COUNT(*) AS n
  FROM traffic_valid
  WHERE flow > 0 AND speed > 0 AND is_interpolated = 0
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
), q AS (
  SELECT percentile_approx(med_speed, 0.05) AS p05 FROM s
)
SELECT s.sensor_id, ROUND(s.med_speed, 2) AS med_speed, s.n
FROM s CROSS JOIN q
WHERE s.med_speed <= q.p05
ORDER BY s.med_speed;
