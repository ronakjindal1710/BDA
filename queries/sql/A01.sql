-- A01 Total records and usable share
SELECT COUNT(*) AS total_rows,
       SUM(CAST(is_valid AS INT)) AS valid_rows,
       ROUND(100 * AVG(CAST(is_valid AS INT)), 2) AS valid_pct
FROM traffic;
