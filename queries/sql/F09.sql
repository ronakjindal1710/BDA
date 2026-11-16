-- F09 7-day moving average of daily network speed (historical smoothing)
WITH d AS (
  SELECT to_date(ts) AS d, AVG(speed) AS avg_speed
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY to_date(ts)
)
SELECT d, ROUND(avg_speed, 2) AS daily_avg,
       ROUND(AVG(avg_speed) OVER (ORDER BY d ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS ma7
FROM d ORDER BY d;
