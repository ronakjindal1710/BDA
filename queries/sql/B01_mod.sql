-- B01 modified: 15-minute resolution (slot 0-95)
SELECT slot, COUNT(*) AS n,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(occupancy), 3) AS avg_occ
FROM traffic_valid
GROUP BY slot
ORDER BY slot;
