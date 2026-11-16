-- A05 modified: morning window 07:00-09:59
SELECT ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(STDDEV(flow), 2) AS sd_flow,
       COUNT(*) AS n
FROM traffic_valid
WHERE hour BETWEEN 7 AND 9;
