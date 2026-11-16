"""Generate C (congestion) and D (geography) queries."""
from pathlib import Path

OUT = Path("queries/sql")
Q = {}

Q["C01"] = """-- C01 Individual heavy-congestion readings
SELECT sensor_id, date_format(ts, 'yyyy-MM-dd HH:mm:ss') AS ts, speed,
       ROUND(speed_ratio, 3) AS speed_ratio, occupancy, flow
FROM congestion
WHERE level = 'heavy'
ORDER BY speed_ratio ASC
LIMIT 50;"""

Q["C01_mod"] = """-- C01 modified: full label distribution
SELECT level, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 3) AS pct
FROM congestion
GROUP BY level
ORDER BY n DESC;"""

Q["C02"] = """-- C02 Congestion level by hour
SELECT hour, COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN level = 'moderate' THEN 1.0 ELSE 0.0 END), 2) AS pct_moderate,
  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2)    AS pct_heavy
FROM cong_eval
GROUP BY hour
ORDER BY hour;"""

Q["C02_mod"] = """-- C02 modified: add weekend split
SELECT is_weekend, hour, COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN level = 'moderate' THEN 1.0 ELSE 0.0 END), 2) AS pct_moderate,
  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2)    AS pct_heavy
FROM cong_eval
GROUP BY is_weekend, hour
ORDER BY is_weekend, hour;"""

Q["C03"] = """-- C03 Most congested sensors
SELECT sensor_id, COUNT(*) AS n_eval,
  ROUND(100 * AVG(CASE WHEN level IN ('moderate', 'heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested,
  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy
FROM cong_eval
GROUP BY sensor_id
HAVING COUNT(*) >= 2000
ORDER BY pct_congested DESC
LIMIT 20;"""

Q["C03_mod"] = """-- C03 modified: rank by heavy share
SELECT sensor_id, COUNT(*) AS n_eval,
  ROUND(100 * AVG(CASE WHEN level IN ('moderate', 'heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested,
  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy
FROM cong_eval
GROUP BY sensor_id
HAVING COUNT(*) >= 2000
ORDER BY pct_heavy DESC
LIMIT 20;"""

Q["C04"] = """-- C04 Sensors with consistently low median speeds (CTE + subquery)
WITH s AS (
  SELECT sensor_id, percentile_approx(speed, 0.5, 10000) AS med_speed, COUNT(*) AS n
  FROM traffic_valid
  WHERE flow > 0 AND speed > 0 AND is_interpolated = 0
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
), q AS (
  SELECT percentile_approx(med_speed, 0.10) AS p10 FROM s
)
SELECT s.sensor_id, ROUND(s.med_speed, 2) AS med_speed, s.n
FROM s CROSS JOIN q
WHERE s.med_speed <= q.p10
ORDER BY s.med_speed;"""

Q["C04_mod"] = """-- C04 modified: stricter 5th-percentile cut
WITH s AS (
  SELECT sensor_id, percentile_approx(speed, 0.5, 10000) AS med_speed, COUNT(*) AS n
  FROM traffic_valid
  WHERE flow > 0 AND speed > 0 AND is_interpolated = 0
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
), q AS (
  SELECT percentile_approx(med_speed, 0.05) AS p05 FROM s
)
SELECT s.sensor_id, ROUND(s.med_speed, 2) AS med_speed, s.n
FROM s CROSS JOIN q
WHERE s.med_speed <= q.p05
ORDER BY s.med_speed;"""

Q["C05"] = """-- C05 Congestion across months
SELECT month, COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested,
  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy
FROM cong_eval
GROUP BY month
ORDER BY month;"""

Q["C05_mod"] = """-- C05 modified: exclude interpolated readings
SELECT month, COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested,
  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy
FROM cong_eval
WHERE is_interpolated = 0
GROUP BY month
ORDER BY month;"""

Q["C06"] = """-- C06 Weekday vs weekend congestion
SELECT is_weekend, COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval
GROUP BY is_weekend
ORDER BY is_weekend;"""

Q["C06_mod"] = """-- C06 modified: weekday/weekend by hour
SELECT is_weekend, hour, COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval
GROUP BY is_weekend, hour
ORDER BY is_weekend, hour;"""

Q["C07"] = """-- C07 Recurring congestion: share of weekdays with a congested sensor-hour
WITH d AS (
  SELECT sensor_id, hour, month, day,
         MAX(CASE WHEN level IN ('moderate','heavy') THEN 1 ELSE 0 END) AS cong_day
  FROM cong_eval
  WHERE NOT is_weekend
  GROUP BY sensor_id, hour, month, day
)
SELECT sensor_id, hour, COUNT(*) AS days_observed, SUM(cong_day) AS days_congested,
       ROUND(100 * AVG(cong_day), 1) AS pct_days
FROM d
GROUP BY sensor_id, hour
HAVING COUNT(*) >= 50
ORDER BY pct_days DESC
LIMIT 30;"""

Q["C07_mod"] = """-- C07 modified: weekends instead of weekdays
WITH d AS (
  SELECT sensor_id, hour, month, day,
         MAX(CASE WHEN level IN ('moderate','heavy') THEN 1 ELSE 0 END) AS cong_day
  FROM cong_eval
  WHERE is_weekend
  GROUP BY sensor_id, hour, month, day
)
SELECT sensor_id, hour, COUNT(*) AS days_observed, SUM(cong_day) AS days_congested,
       ROUND(100 * AVG(cong_day), 1) AS pct_days
FROM d
GROUP BY sensor_id, hour
HAVING COUNT(*) >= 15
ORDER BY pct_days DESC
LIMIT 30;"""

Q["C08"] = """-- C08 Rank sensors by congestion frequency (window function)
WITH f AS (
  SELECT sensor_id, COUNT(*) AS n,
         AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS frac
  FROM cong_eval
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
)
SELECT sensor_id, ROUND(100 * frac, 2) AS pct_congested,
       RANK() OVER (ORDER BY frac DESC) AS rnk
FROM f
ORDER BY rnk
LIMIT 25;"""

Q["C08_mod"] = """-- C08 modified: rounded ties; RANK vs DENSE_RANK
WITH f AS (
  SELECT sensor_id, ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 1) AS pct
  FROM cong_eval
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
)
SELECT sensor_id, pct,
       RANK() OVER (ORDER BY pct DESC) AS rk,
       DENSE_RANK() OVER (ORDER BY pct DESC) AS drk
FROM f
ORDER BY pct DESC
LIMIT 30;"""

Q["C09"] = """-- C09 Congestion episodes: frequency and duration
SELECT sensor_id, COUNT(*) AS n_episodes,
       ROUND(AVG(duration_min), 1) AS avg_min,
       MAX(duration_min) AS max_min
FROM episodes
GROUP BY sensor_id
HAVING COUNT(*) >= 10
ORDER BY n_episodes DESC
LIMIT 20;"""

Q["C09_mod"] = """-- C09 modified: episode duration histogram
SELECT duration_min, COUNT(*) AS n_episodes
FROM episodes
GROUP BY duration_min
ORDER BY duration_min;"""

Q["C10"] = """-- C10 Intensity vs congestion level
SELECT level, COUNT(*) AS n,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(occupancy), 3) AS avg_occ,
       ROUND(AVG(speed), 2) AS avg_speed
FROM congestion
GROUP BY level
ORDER BY avg_flow DESC;"""

Q["C10_mod"] = """-- C10 modified: congestion share by flow bucket
SELECT CASE WHEN flow = 0 THEN '0'
            WHEN flow < 500 THEN '1-499'
            WHEN flow < 1000 THEN '500-999'
            WHEN flow < 2000 THEN '1000-1999'
            WHEN flow < 4000 THEN '2000-3999'
            ELSE '4000+' END AS flow_bucket,
       COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM congestion
GROUP BY 1
ORDER BY 1;"""

Q["D01"] = """-- D01 Sensor location map (coordinates verified in metadata)
SELECT sensor_id, lat, lon
FROM sensors
WHERE lat IS NOT NULL AND lon IS NOT NULL;"""

Q["D01_mod"] = """-- D01 modified: join baseline reference speed
SELECT s.sensor_id, s.lat, s.lon, ROUND(b.ref_speed, 2) AS ref_speed
FROM sensors s
LEFT JOIN sensor_baseline b ON s.sensor_id = b.sensor_id
WHERE s.lat IS NOT NULL AND s.lon IS NOT NULL;"""

Q["D02"] = """-- D02 Congestion hotspots: top 5% of sensors by congestion frequency
WITH s AS (
  SELECT sensor_id, COUNT(*) AS n,
         AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS cong_frac,
         AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END) AS heavy_frac
  FROM cong_eval
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
), r AS (
  SELECT *, PERCENT_RANK() OVER (ORDER BY cong_frac) AS pr FROM s
)
SELECT r.sensor_id, ROUND(100 * cong_frac, 2) AS pct_congested,
       ROUND(100 * heavy_frac, 2) AS pct_heavy, m.lat, m.lon
FROM r JOIN sensors m ON r.sensor_id = m.sensor_id
WHERE pr >= 0.95
ORDER BY cong_frac DESC;"""

Q["D02_mod"] = """-- D02 modified: top 10% instead of top 5%
WITH s AS (
  SELECT sensor_id, COUNT(*) AS n,
         AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS cong_frac,
         AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END) AS heavy_frac
  FROM cong_eval
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
), r AS (
  SELECT *, PERCENT_RANK() OVER (ORDER BY cong_frac) AS pr FROM s
)
SELECT r.sensor_id, ROUND(100 * cong_frac, 2) AS pct_congested,
       ROUND(100 * heavy_frac, 2) AS pct_heavy, m.lat, m.lon
FROM r JOIN sensors m ON r.sensor_id = m.sensor_id
WHERE pr >= 0.90
ORDER BY cong_frac DESC;"""

Q["D03"] = """-- D03 Congestion on a 0.01-degree grid (~1.1 km latitude cells)
SELECT ROUND(m.lat, 2) AS lat_cell, ROUND(m.lon, 2) AS lon_cell,
       COUNT(DISTINCT c.sensor_id) AS sensors, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN c.level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval c
JOIN sensors m ON c.sensor_id = m.sensor_id
GROUP BY 1, 2
HAVING COUNT(DISTINCT c.sensor_id) >= 3
ORDER BY pct_congested DESC;"""

Q["D03_mod"] = """-- D03 modified: coarser 0.1-degree cells (~11 km)
SELECT ROUND(m.lat, 1) AS lat_cell, ROUND(m.lon, 1) AS lon_cell,
       COUNT(DISTINCT c.sensor_id) AS sensors, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN c.level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval c
JOIN sensors m ON c.sensor_id = m.sensor_id
GROUP BY 1, 2
ORDER BY pct_congested DESC;"""

Q["D04"] = """-- D04 Sensor ranking within each grid cell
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
ORDER BY lat_cell, lon_cell, rn;"""

Q["D04_mod"] = """-- D04 modified: best sensor per 0.1-degree cell
WITH s AS (
  SELECT c.sensor_id, ROUND(m.lat, 1) AS lat_cell, ROUND(m.lon, 1) AS lon_cell,
         AVG(CASE WHEN c.level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS frac
  FROM cong_eval c
  JOIN sensors m ON c.sensor_id = m.sensor_id
  GROUP BY c.sensor_id, ROUND(m.lat, 1), ROUND(m.lon, 1)
)
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY lat_cell, lon_cell ORDER BY frac DESC) AS rn
  FROM s
) WHERE rn = 1
ORDER BY lat_cell, lon_cell;"""

Q["D05"] = """-- D05 Comparison across Madrid districts (real metadata column)
SELECT CAST(m.district AS INT) AS district,
       COUNT(DISTINCT c.sensor_id) AS sensors,
       ROUND(AVG(c.speed), 2) AS avg_speed,
       ROUND(100 * AVG(CASE WHEN c.level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval c
JOIN sensors m ON c.sensor_id = m.sensor_id
WHERE m.district IS NOT NULL
GROUP BY CAST(m.district AS INT)
ORDER BY pct_congested DESC;"""

Q["D05_mod"] = """-- D05 modified: compare sensor element types instead of districts
SELECT m.element_type AS element_type,
       COUNT(DISTINCT c.sensor_id) AS sensors,
       ROUND(AVG(c.speed), 2) AS avg_speed,
       ROUND(100 * AVG(CASE WHEN c.level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval c
JOIN sensors m ON c.sensor_id = m.sensor_id
GROUP BY m.element_type
ORDER BY pct_congested DESC;"""

for k, v in Q.items():
    (OUT / f"{k}.sql").write_text(v + "\n", encoding="utf-8")
print(f"wrote {len(Q)} C/D query files")
