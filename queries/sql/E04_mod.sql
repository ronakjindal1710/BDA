-- E04 modified: weekday instead of hour
WITH h AS (
  SELECT dow, COUNT(*) AS n, AVG(speed) AS m, VAR_POP(speed) AS v
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY dow
), g AS (
  SELECT SUM(n * m) / SUM(n) AS gm FROM h
)
SELECT ROUND(SUM(n * POW(m - gm, 2)) /
             (SUM(n * POW(m - gm, 2)) + SUM(n * v)), 4) AS eta_squared_speed_by_dow
FROM h CROSS JOIN g;
