-- A08 Coverage per sensor (lowest first)
SELECT sensor_id, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / 35136, 2) AS coverage_pct
FROM traffic
GROUP BY sensor_id
ORDER BY n ASC
LIMIT 20;
