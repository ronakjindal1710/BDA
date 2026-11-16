-- F11 modified: DENSE_RANK instead of ROW_NUMBER
WITH m AS (
  SELECT month, sensor_id, COUNT(*) AS n,
         AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS frac
  FROM cong_eval GROUP BY month, sensor_id HAVING COUNT(*) >= 500
), r AS (
  SELECT *, DENSE_RANK() OVER (PARTITION BY month ORDER BY frac DESC) AS rn FROM m
)
SELECT month, sensor_id, ROUND(100 * frac, 2) AS pct_congested
FROM r WHERE rn <= 5
ORDER BY month, rn;
