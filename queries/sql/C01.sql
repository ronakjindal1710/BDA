-- C01 Individual heavy-congestion readings
SELECT sensor_id, date_format(ts, 'yyyy-MM-dd HH:mm:ss') AS ts, speed,
       ROUND(speed_ratio, 3) AS speed_ratio, occupancy, flow
FROM congestion
WHERE level = 'heavy'
ORDER BY speed_ratio ASC
LIMIT 50;
