-- A05 Traffic intensity: mean and dispersion
SELECT ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(STDDEV(flow), 2) AS sd_flow
FROM traffic_valid;
