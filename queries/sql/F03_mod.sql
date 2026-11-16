-- F03 modified: add the heavy-congestion share
SELECT month,
  ROUND(100 * AVG(CASE WHEN speed_ratio >= 0.9 THEN 1.0 ELSE 0.0 END), 2) AS pct_near_free_flow,
  ROUND(100 * AVG(CASE WHEN speed_ratio >= 0.6 AND speed_ratio < 0.9 THEN 1.0 ELSE 0.0 END), 2) AS pct_reduced,
  ROUND(100 * AVG(CASE WHEN speed_ratio < 0.6 THEN 1.0 ELSE 0.0 END), 2) AS pct_low,
  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy
FROM cong_eval
GROUP BY month
ORDER BY month;
