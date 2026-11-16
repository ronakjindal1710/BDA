-- F13 modified: interpolation effect by month
SELECT month, is_interpolated, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval
GROUP BY month, is_interpolated
ORDER BY month, is_interpolated;
