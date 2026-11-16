-- E02 Pearson correlations (pooled)
SELECT ROUND(corr(flow, speed), 4) AS r_flow_speed,
       ROUND(corr(occupancy, speed), 4) AS r_occ_speed,
       ROUND(corr(flow, occupancy), 4) AS r_flow_occ,
       COUNT(*) AS n
FROM traffic_valid
WHERE flow > 0 AND speed > 0;
