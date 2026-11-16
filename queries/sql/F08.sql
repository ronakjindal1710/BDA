-- F08 RANK vs DENSE_RANK vs ROW_NUMBER on tied values
WITH f AS (
  SELECT sensor_id, ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 0) AS pct
  FROM cong_eval GROUP BY sensor_id HAVING COUNT(*) >= 2000
)
SELECT sensor_id, pct,
       RANK() OVER (ORDER BY pct DESC) AS rk,
       DENSE_RANK() OVER (ORDER BY pct DESC) AS drk,
       ROW_NUMBER() OVER (ORDER BY pct DESC) AS rn
FROM f
ORDER BY pct DESC
LIMIT 30;
