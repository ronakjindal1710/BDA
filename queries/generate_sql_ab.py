"""Generate the query catalogue from the implementation guide.

The SQL files are the deliverable; this script is kept so the catalogue can be
regenerated and reviewed in one place.  Every query is adapted to the verified
GO-MO schema (flow in veh/h, occupancy 0-100, Madrid local timestamps).
"""
from pathlib import Path

OUT = Path("queries/sql")
OUT.mkdir(parents=True, exist_ok=True)

Q = {}

Q["A01"] = """-- A01 Total records and usable share
SELECT COUNT(*) AS total_rows,
       SUM(CAST(is_valid AS INT)) AS valid_rows,
       ROUND(100 * AVG(CAST(is_valid AS INT)), 2) AS valid_pct
FROM traffic;"""

Q["A01_mod"] = """-- A01 modified: split by interpolation status
SELECT is_interpolated,
       COUNT(*) AS total_rows,
       SUM(CAST(is_valid AS INT)) AS valid_rows,
       ROUND(100 * AVG(CAST(is_valid AS INT)), 2) AS valid_pct
FROM traffic
GROUP BY is_interpolated
ORDER BY is_interpolated;"""

Q["A02"] = """-- A02 Unique sensors reporting in 2024
SELECT COUNT(DISTINCT sensor_id) AS sensors
FROM traffic;"""

Q["A02_mod"] = """-- A02 modified: sensors with at least 2,000 valid rows
SELECT COUNT(*) AS sensors_ge_2000_valid
FROM (SELECT sensor_id FROM traffic_valid GROUP BY sensor_id HAVING COUNT(*) >= 2000) s;"""

Q["A03"] = """-- A03 Typical speed
SELECT ROUND(AVG(speed), 2) AS avg_speed
FROM traffic_valid;"""

Q["A03_mod"] = """-- A03 modified: exclude empty-road readings
SELECT ROUND(AVG(speed), 2) AS avg_speed_flow_gt_0
FROM traffic_valid
WHERE flow > 0;"""

Q["A04"] = """-- A04 Speed extremes and tails
SELECT MIN(speed) AS min_speed,
       MAX(speed) AS max_speed,
       percentile_approx(speed, array(0.01, 0.5, 0.99), 10000) AS p01_p50_p99
FROM traffic_valid;"""

Q["A04_mod"] = """-- A04 modified: tails by month
SELECT month,
       MIN(speed) AS min_speed,
       MAX(speed) AS max_speed,
       percentile_approx(speed, array(0.01, 0.5, 0.99), 10000) AS p01_p50_p99
FROM traffic_valid
WHERE speed > 0
GROUP BY month
ORDER BY month;"""

Q["A05"] = """-- A05 Traffic intensity: mean and dispersion
SELECT ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(STDDEV(flow), 2) AS sd_flow
FROM traffic_valid;"""

Q["A05_mod"] = """-- A05 modified: morning window 07:00-09:59
SELECT ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(STDDEV(flow), 2) AS sd_flow,
       COUNT(*) AS n
FROM traffic_valid
WHERE hour BETWEEN 7 AND 9;"""

Q["A06"] = """-- A06 Occupancy
SELECT ROUND(AVG(occupancy), 3) AS avg_occ,
       MAX(occupancy) AS max_occ
FROM traffic_valid;"""

Q["A06_mod"] = """-- A06 modified: weekday vs weekend
SELECT is_weekend,
       COUNT(*) AS n,
       ROUND(AVG(occupancy), 3) AS avg_occ,
       MAX(occupancy) AS max_occ
FROM traffic_valid
GROUP BY is_weekend
ORDER BY is_weekend;"""

Q["A07"] = """-- A07 Records per month
SELECT month,
       COUNT(*) AS n,
       SUM(CAST(is_valid AS INT)) AS valid_n
FROM traffic
GROUP BY month
ORDER BY month;"""

Q["A07_mod"] = """-- A07 modified: coverage % using distinct active sensors and month length
WITH m AS (
  SELECT month, COUNT(*) AS n, COUNT(DISTINCT sensor_id) AS sensors
  FROM traffic GROUP BY month
)
SELECT month, n, sensors,
       ROUND(100.0 * n / (sensors * (datediff(last_day(make_date(2024, month, 1)),
                                             make_date(2024, month, 1)) + 1) * 96), 2) AS coverage_pct
FROM m
ORDER BY month;"""

Q["A08"] = """-- A08 Coverage per sensor (lowest first)
SELECT sensor_id, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / 35136, 2) AS coverage_pct
FROM traffic
GROUP BY sensor_id
ORDER BY n ASC
LIMIT 20;"""

Q["A08_mod"] = """-- A08 modified: problem sensors below 90% coverage
SELECT sensor_id, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / 35136, 2) AS coverage_pct
FROM traffic
GROUP BY sensor_id
HAVING 100.0 * COUNT(*) / 35136 < 90
ORDER BY coverage_pct ASC;"""

Q["A09"] = """-- A09 Sensor-wise average speed (lowest)
SELECT sensor_id, COUNT(*) AS n,
       ROUND(AVG(speed), 2) AS avg_speed
FROM traffic_valid
WHERE speed > 0
GROUP BY sensor_id
HAVING COUNT(*) >= 2000
ORDER BY avg_speed ASC
LIMIT 20;"""

Q["A09_mod"] = """-- A09 modified: no minimum-count filter
SELECT sensor_id, COUNT(*) AS n,
       ROUND(AVG(speed), 2) AS avg_speed
FROM traffic_valid
WHERE speed > 0
GROUP BY sensor_id
ORDER BY avg_speed ASC
LIMIT 20;"""

Q["A10"] = """-- A10 Monthly traffic intensity
SELECT month,
       ROUND(AVG(flow), 2) AS avg_flow,
       SUM(flow) AS total_flow
FROM traffic_valid
GROUP BY month
ORDER BY month;"""

Q["A10_mod"] = """-- A10 modified: compare flow and speed by month
SELECT month,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       SUM(flow) AS total_flow
FROM traffic_valid
GROUP BY month
ORDER BY month;"""

Q["B01"] = """-- B01 Hourly profile
SELECT hour, COUNT(*) AS n,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(occupancy), 3) AS avg_occ
FROM traffic_valid
GROUP BY hour
ORDER BY hour;"""

Q["B01_mod"] = """-- B01 modified: 15-minute resolution (slot 0-95)
SELECT slot, COUNT(*) AS n,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(occupancy), 3) AS avg_occ
FROM traffic_valid
GROUP BY slot
ORDER BY slot;"""

Q["B02"] = """-- B02 Peak hours by mean flow
SELECT hour, ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
GROUP BY hour
ORDER BY avg_flow DESC
LIMIT 3;"""

Q["B02_mod"] = """-- B02 modified: rank by occupancy instead of flow
SELECT hour, ROUND(AVG(occupancy), 3) AS avg_occ,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY hour
ORDER BY avg_occ DESC
LIMIT 3;"""

Q["B03"] = """-- B03 Lowest-traffic hours
SELECT hour, ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
GROUP BY hour
ORDER BY avg_flow ASC
LIMIT 3;"""

Q["B03_mod"] = """-- B03 modified: same hours with speed and occupancy
SELECT hour, ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(occupancy), 3) AS avg_occ
FROM traffic_valid
GROUP BY hour
ORDER BY avg_flow ASC
LIMIT 3;"""

Q["B04"] = """-- B04 Weekday pattern
SELECT dow,
       CASE dow WHEN 1 THEN 'Mon' WHEN 2 THEN 'Tue' WHEN 3 THEN 'Wed'
                WHEN 4 THEN 'Thu' WHEN 5 THEN 'Fri' WHEN 6 THEN 'Sat'
                ELSE 'Sun' END AS day_name,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY dow
ORDER BY dow;"""

Q["B04_mod"] = """-- B04 modified: day x hour heat-map table
SELECT dow, hour, COUNT(*) AS n,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY dow, hour
ORDER BY dow, hour;"""

Q["B05"] = """-- B05 Weekday vs weekend by hour (conditional aggregation)
SELECT hour,
  ROUND(AVG(CASE WHEN NOT is_weekend THEN flow END), 2)  AS wkday_flow,
  ROUND(AVG(CASE WHEN is_weekend THEN flow END), 2)      AS wkend_flow,
  ROUND(AVG(CASE WHEN NOT is_weekend AND speed > 0 THEN speed END), 2) AS wkday_speed,
  ROUND(AVG(CASE WHEN is_weekend AND speed > 0 THEN speed END), 2)     AS wkend_speed
FROM traffic_valid
GROUP BY hour
ORDER BY hour;"""

Q["B05_mod"] = """-- B05 modified: July only
SELECT hour,
  ROUND(AVG(CASE WHEN NOT is_weekend THEN flow END), 2)  AS wkday_flow,
  ROUND(AVG(CASE WHEN is_weekend THEN flow END), 2)      AS wkend_flow,
  ROUND(AVG(CASE WHEN NOT is_weekend AND speed > 0 THEN speed END), 2) AS wkday_speed,
  ROUND(AVG(CASE WHEN is_weekend AND speed > 0 THEN speed END), 2)     AS wkend_speed
FROM traffic_valid
WHERE month = 7
GROUP BY hour
ORDER BY hour;"""

Q["B06"] = """-- B06 Monthly variation with dispersion
SELECT month,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(STDDEV(flow), 2) AS sd_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY month
ORDER BY month;"""

Q["B06_mod"] = """-- B06 modified: median next to the mean
SELECT month,
       ROUND(AVG(flow), 2) AS avg_flow,
       percentile_approx(flow, 0.5) AS median_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY month
ORDER BY month;"""

Q["B07"] = """-- B07 Morning vs evening peak (windows set from B01/B02)
SELECT CASE WHEN hour BETWEEN 7 AND 9 THEN 'AM peak'
            WHEN hour BETWEEN 16 AND 19 THEN 'PM peak'
            ELSE 'Off-peak' END AS period,
       is_weekend,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(occupancy), 3) AS avg_occ
FROM traffic_valid
GROUP BY 1, 2
ORDER BY 1, 2;"""

Q["B07_mod"] = """-- B07 modified: windows widened by one hour
SELECT CASE WHEN hour BETWEEN 6 AND 10 THEN 'AM peak wide'
            WHEN hour BETWEEN 15 AND 20 THEN 'PM peak wide'
            ELSE 'Off-peak' END AS period,
       is_weekend,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(occupancy), 3) AS avg_occ
FROM traffic_valid
GROUP BY 1, 2
ORDER BY 1, 2;"""

Q["B08"] = """-- B08 Time-interval bands
SELECT CASE WHEN hour < 6 THEN '1 Night 00-05'
            WHEN hour < 10 THEN '2 Morning 06-09'
            WHEN hour < 16 THEN '3 Midday 10-15'
            WHEN hour < 20 THEN '4 Evening 16-19'
            ELSE '5 Late 20-23' END AS band,
       COUNT(*) AS n,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed
FROM traffic_valid
GROUP BY 1
ORDER BY 1;"""

Q["B08_mod"] = """-- B08 modified: add occupancy to the bands
SELECT CASE WHEN hour < 6 THEN '1 Night 00-05'
            WHEN hour < 10 THEN '2 Morning 06-09'
            WHEN hour < 16 THEN '3 Midday 10-15'
            WHEN hour < 20 THEN '4 Evening 16-19'
            ELSE '5 Late 20-23' END AS band,
       COUNT(*) AS n,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       ROUND(AVG(occupancy), 3) AS avg_occ
FROM traffic_valid
GROUP BY 1
ORDER BY 1;"""

Q["B09"] = """-- B09 Recurring congestion pattern (weekday x hour)
SELECT dow, hour, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN level IN ('moderate', 'heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM congestion
WHERE level IN ('normal', 'moderate', 'heavy')
GROUP BY dow, hour
ORDER BY dow, hour;"""

Q["B09_mod"] = """-- B09 modified: heavy congestion only
SELECT dow, hour, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy
FROM congestion
WHERE level IN ('normal', 'moderate', 'heavy')
GROUP BY dow, hour
ORDER BY dow, hour;"""

Q["B10"] = """-- B10 Within-year (quarterly) variation
SELECT CEIL(month / 3) AS quarter,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       COUNT(*) AS n
FROM traffic_valid
GROUP BY 1
ORDER BY 1;"""

Q["B10_mod"] = """-- B10 modified: monthly detail
SELECT month,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
       COUNT(*) AS n
FROM traffic_valid
GROUP BY month
ORDER BY month;"""

for k, v in Q.items():
    (OUT / f"{k}.sql").write_text(v + "\n", encoding="utf-8")
print(f"wrote {len(Q)} A/B query files")
