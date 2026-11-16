-- E08 modified: coarser bins (5 occupancy / 10 speed)
SELECT FLOOR(occupancy / 5) * 5 AS occ_bin,
       FLOOR(speed / 10) * 10 AS speed_bin,
       COUNT(*) AS n
FROM traffic_valid
WHERE flow > 0 AND speed > 0
GROUP BY 1, 2
ORDER BY 1, 2;
