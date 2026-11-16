-- F06 Each sensor's busiest hour
WITH sh AS (
  SELECT sensor_id, hour, AVG(flow) AS avg_flow
  FROM traffic_valid GROUP BY sensor_id, hour
), r AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY sensor_id ORDER BY avg_flow DESC) AS rn FROM sh
)
SELECT hour AS busiest_hour, COUNT(*) AS sensors
FROM r WHERE rn = 1
GROUP BY hour
ORDER BY sensors DESC;
