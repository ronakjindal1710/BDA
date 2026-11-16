-- D02 Congestion hotspots: top 5% of sensors by congestion frequency
WITH s AS (
  SELECT sensor_id, COUNT(*) AS n,
         AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS cong_frac,
         AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END) AS heavy_frac
  FROM cong_eval
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
), r AS (
  SELECT *, PERCENT_RANK() OVER (ORDER BY cong_frac) AS pr FROM s
)
SELECT r.sensor_id, ROUND(100 * cong_frac, 2) AS pct_congested,
       ROUND(100 * heavy_frac, 2) AS pct_heavy, m.lat, m.lon
FROM r JOIN sensors m ON r.sensor_id = m.sensor_id
WHERE pr >= 0.95
ORDER BY cong_frac DESC;
