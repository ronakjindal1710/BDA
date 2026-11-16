-- A06 modified: weekday vs weekend
SELECT is_weekend,
       COUNT(*) AS n,
       ROUND(AVG(occupancy), 3) AS avg_occ,
       MAX(occupancy) AS max_occ
FROM traffic_valid
GROUP BY is_weekend
ORDER BY is_weekend;
