-- A07 Records per month
SELECT month,
       COUNT(*) AS n,
       SUM(CAST(is_valid AS INT)) AS valid_n
FROM traffic
GROUP BY month
ORDER BY month;
