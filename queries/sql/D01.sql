-- D01 Sensor location map (coordinates verified in metadata)
SELECT sensor_id, lat, lon
FROM sensors
WHERE lat IS NOT NULL AND lon IS NOT NULL;
