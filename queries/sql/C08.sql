-- C08 Rank sensors by congestion frequency (window function)
WITH f AS (
  SELECT sensor_id, COUNT(*) AS n,
         AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS frac
  FROM cong_eval
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
)
SELECT sensor_id, ROUND(100 * frac, 2) AS pct_congested,
       RANK() OVER (ORDER BY frac DESC) AS rnk
FROM f
ORDER BY rnk
LIMIT 25;
