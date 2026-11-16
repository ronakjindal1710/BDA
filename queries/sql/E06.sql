-- E06 Speed distribution (5 km/h bins)
SELECT FLOOR(speed / 5) * 5 AS speed_bin, COUNT(*) AS n
FROM traffic_valid
WHERE flow > 0 AND speed > 0
GROUP BY 1
ORDER BY 1;
