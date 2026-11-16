-- C01 modified: full label distribution
SELECT level, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 3) AS pct
FROM congestion
GROUP BY level
ORDER BY n DESC;
