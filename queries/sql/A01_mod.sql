-- A01 modified: split by interpolation status
SELECT is_interpolated,
       COUNT(*) AS total_rows,
       SUM(CAST(is_valid AS INT)) AS valid_rows,
       ROUND(100 * AVG(CAST(is_valid AS INT)), 2) AS valid_pct
FROM traffic
GROUP BY is_interpolated
ORDER BY is_interpolated;
