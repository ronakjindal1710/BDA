-- C06 modified: weekday/weekend by hour
SELECT is_weekend, hour, COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval
GROUP BY is_weekend, hour
ORDER BY is_weekend, hour;
