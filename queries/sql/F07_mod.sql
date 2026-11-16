-- F07 modified: top-5 slowest hours per sensor
WITH sh AS (
  SELECT sensor_id, hour, AVG(speed) AS avg_speed
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY sensor_id, hour
), r AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY sensor_id ORDER BY avg_speed) AS rn FROM sh
)
SELECT * FROM r WHERE rn <= 5
ORDER BY sensor_id, rn
LIMIT 100;
