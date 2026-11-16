-- A06 Occupancy
SELECT ROUND(AVG(occupancy), 3) AS avg_occ,
       MAX(occupancy) AS max_occ
FROM traffic_valid;
