-- F12 modified: largest drop first
WITH m AS (
  SELECT month, AVG(speed) AS avg_speed
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY month
)
SELECT month, ROUND(avg_speed, 2) AS avg_speed,
       ROUND(100 * (avg_speed - LAG(avg_speed) OVER (ORDER BY month))
             / LAG(avg_speed) OVER (ORDER BY month), 2) AS pct_change
FROM m ORDER BY pct_change ASC;
