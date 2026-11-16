-- E02 modified: Spearman (rank) correlations on a 5% sample
WITH s AS (
  SELECT PERCENT_RANK() OVER (ORDER BY speed) AS r_speed,
         PERCENT_RANK() OVER (ORDER BY flow) AS r_flow,
         PERCENT_RANK() OVER (ORDER BY occupancy) AS r_occ
  FROM traffic_valid
  WHERE flow > 0 AND speed > 0 AND rand(42) < 0.05
)
SELECT ROUND(corr(r_flow, r_speed), 4) AS rho_flow_speed,
       ROUND(corr(r_occ, r_speed), 4) AS rho_occ_speed,
       ROUND(corr(r_flow, r_occ), 4) AS rho_flow_occ,
       COUNT(*) AS n_sample
FROM s;
