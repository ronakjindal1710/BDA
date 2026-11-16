-- C05 Congestion across months
SELECT month, COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested,
  ROUND(100 * AVG(CASE WHEN level = 'moderate' THEN 1.0 ELSE 0.0 END), 2) AS pct_moderate,
  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy
FROM cong_eval
GROUP BY month
ORDER BY month;
