-- E06 modified: flow distribution in 500 veh/h bins
SELECT FLOOR(flow / 500) * 500 AS flow_bin, COUNT(*) AS n
FROM traffic_valid
GROUP BY 1
ORDER BY 1;
