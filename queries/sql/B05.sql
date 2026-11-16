-- B05 Weekday vs weekend by hour (conditional aggregation)
SELECT hour,
  ROUND(AVG(CASE WHEN NOT is_weekend THEN flow END), 2)  AS wkday_flow,
  ROUND(AVG(CASE WHEN is_weekend THEN flow END), 2)      AS wkend_flow,
  ROUND(AVG(CASE WHEN NOT is_weekend AND speed > 0 THEN speed END), 2) AS wkday_speed,
  ROUND(AVG(CASE WHEN is_weekend AND speed > 0 THEN speed END), 2)     AS wkend_speed
FROM traffic_valid
GROUP BY hour
ORDER BY hour;
