-- F06 modified: each sensor's busiest 15-minute slot
WITH ss AS (
  SELECT sensor_id, slot, AVG(flow) AS avg_flow
  FROM traffic_valid GROUP BY sensor_id, slot
), r AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY sensor_id ORDER BY avg_flow DESC) AS rn FROM ss
)
SELECT slot AS busiest_slot, COUNT(*) AS sensors
FROM r WHERE rn = 1
GROUP BY slot
ORDER BY sensors DESC
LIMIT 96;
