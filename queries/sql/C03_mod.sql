-- C03 modified: rank by heavy share
SELECT sensor_id, COUNT(*) AS n_eval,
  ROUND(100 * AVG(CASE WHEN level IN ('moderate', 'heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested,
  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy
FROM cong_eval
GROUP BY sensor_id
HAVING COUNT(*) >= 2000
ORDER BY pct_heavy DESC
LIMIT 20;
