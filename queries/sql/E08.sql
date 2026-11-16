-- E08 2-D binned density: occupancy vs speed
SELECT FLOOR(occupancy / 2) * 2 AS occ_bin,
       FLOOR(speed / 5) * 5 AS speed_bin,
       COUNT(*) AS n
FROM traffic_valid
WHERE flow > 0 AND speed > 0
GROUP BY 1, 2
ORDER BY 1, 2;
