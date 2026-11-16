-- D04 Sensor ranking within each grid cell
WITH s AS (
  SELECT c.sensor_id, ROUND(m.lat, 2) AS lat_cell, ROUND(m.lon, 2) AS lon_cell,
         AVG(CASE WHEN c.level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS frac
  FROM cong_eval c
  JOIN sensors m ON c.sensor_id = m.sensor_id
  GROUP BY c.sensor_id, ROUND(m.lat, 2), ROUND(m.lon, 2)
)
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY lat_cell, lon_cell ORDER BY frac DESC) AS rn
  FROM s
) WHERE rn <= 3
ORDER BY lat_cell, lon_cell, rn;
