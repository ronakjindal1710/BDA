-- A08 modified: problem sensors below 90% coverage
SELECT sensor_id, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / 35136, 2) AS coverage_pct
FROM traffic
GROUP BY sensor_id
HAVING 100.0 * COUNT(*) / 35136 < 90
ORDER BY coverage_pct ASC;
