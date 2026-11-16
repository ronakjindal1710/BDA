-- B09 Recurring congestion pattern (weekday x hour)
SELECT dow, hour, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN level IN ('moderate', 'heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM congestion
WHERE level IN ('normal', 'moderate', 'heavy')
GROUP BY dow, hour
ORDER BY dow, hour;
