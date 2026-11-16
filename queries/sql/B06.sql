-- B06 Monthly variation with dispersion
SELECT month,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(STDDEV(flow), 2) AS sd_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY month
ORDER BY month;
