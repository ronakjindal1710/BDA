-- B09 modified: heavy congestion only
SELECT dow, hour, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy
FROM congestion
WHERE level IN ('normal', 'moderate', 'heavy')
GROUP BY dow, hour
ORDER BY dow, hour;
