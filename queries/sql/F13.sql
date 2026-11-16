-- F13 Interpolation sensitivity of the congestion share
SELECT is_interpolated, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval
GROUP BY is_interpolated
ORDER BY is_interpolated;
