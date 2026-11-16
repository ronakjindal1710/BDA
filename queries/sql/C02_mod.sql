-- C02 modified: add weekend split
SELECT is_weekend, hour, COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN level = 'moderate' THEN 1.0 ELSE 0.0 END), 2) AS pct_moderate,
  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2)    AS pct_heavy
FROM cong_eval
GROUP BY is_weekend, hour
ORDER BY is_weekend, hour;
