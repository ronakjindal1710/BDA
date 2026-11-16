-- F09 modified: 14-day moving average
WITH d AS (
  SELECT to_date(ts) AS d, AVG(speed) AS avg_speed
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY to_date(ts)
)
SELECT d, ROUND(avg_speed, 2) AS daily_avg,
       ROUND(AVG(avg_speed) OVER (ORDER BY d ROWS BETWEEN 13 PRECEDING AND CURRENT ROW), 2) AS ma14
FROM d ORDER BY d;
