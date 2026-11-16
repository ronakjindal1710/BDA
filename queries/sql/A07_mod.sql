-- A07 modified: coverage % using distinct active sensors and month length
WITH m AS (
  SELECT month, COUNT(*) AS n, COUNT(DISTINCT sensor_id) AS sensors
  FROM traffic GROUP BY month
)
SELECT month, n, sensors,
       ROUND(100.0 * n / (sensors * (datediff(last_day(make_date(2024, month, 1)),
                                             make_date(2024, month, 1)) + 1) * 96), 2) AS coverage_pct
FROM m
ORDER BY month;
