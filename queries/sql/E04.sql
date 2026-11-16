-- E04 Share of speed variance explained by hour of day (eta squared)
WITH h AS (
  SELECT hour, COUNT(*) AS n, AVG(speed) AS m, VAR_POP(speed) AS v
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY hour
), g AS (
  SELECT SUM(n * m) / SUM(n) AS gm FROM h
)
SELECT ROUND(SUM(n * POW(m - gm, 2)) /
             (SUM(n * POW(m - gm, 2)) + SUM(n * v)), 4) AS eta_squared_speed_by_hour
FROM h CROSS JOIN g;
