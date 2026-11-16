"""Generate E (statistics), F (advanced SQL) and T (threshold evidence) queries."""
from pathlib import Path

OUT = Path("queries/sql")
Q = {}

Q["E01"] = """-- E01 Descriptive statistics (speed only where a positive speed exists)
SELECT 'speed' AS variable, ROUND(AVG(speed), 3) AS mean,
       ROUND(STDDEV(speed), 3) AS sd, MIN(speed) AS min,
       percentile_approx(speed, array(0.05, 0.25, 0.5, 0.75, 0.95), 10000) AS pcts,
       MAX(speed) AS max
FROM traffic_valid WHERE flow > 0 AND speed > 0
UNION ALL
SELECT 'flow', ROUND(AVG(flow), 3), ROUND(STDDEV(flow), 3), MIN(flow),
       percentile_approx(flow, array(0.05, 0.25, 0.5, 0.75, 0.95), 10000), MAX(flow)
FROM traffic_valid
UNION ALL
SELECT 'occupancy', ROUND(AVG(occupancy), 3), ROUND(STDDEV(occupancy), 3), MIN(occupancy),
       percentile_approx(occupancy, array(0.05, 0.25, 0.5, 0.75, 0.95), 10000), MAX(occupancy)
FROM traffic_valid;"""

Q["E01_mod"] = """-- E01 modified: weekend only
SELECT 'speed' AS variable, ROUND(AVG(speed), 3) AS mean,
       ROUND(STDDEV(speed), 3) AS sd, MIN(speed) AS min,
       percentile_approx(speed, array(0.05, 0.25, 0.5, 0.75, 0.95), 10000) AS pcts,
       MAX(speed) AS max
FROM traffic_valid WHERE is_weekend AND flow > 0 AND speed > 0
UNION ALL
SELECT 'flow', ROUND(AVG(flow), 3), ROUND(STDDEV(flow), 3), MIN(flow),
       percentile_approx(flow, array(0.05, 0.25, 0.5, 0.75, 0.95), 10000), MAX(flow)
FROM traffic_valid WHERE is_weekend
UNION ALL
SELECT 'occupancy', ROUND(AVG(occupancy), 3), ROUND(STDDEV(occupancy), 3), MIN(occupancy),
       percentile_approx(occupancy, array(0.05, 0.25, 0.5, 0.75, 0.95), 10000), MAX(occupancy)
FROM traffic_valid WHERE is_weekend;"""

Q["E02"] = """-- E02 Pearson correlations (pooled)
SELECT ROUND(corr(flow, speed), 4) AS r_flow_speed,
       ROUND(corr(occupancy, speed), 4) AS r_occ_speed,
       ROUND(corr(flow, occupancy), 4) AS r_flow_occ,
       COUNT(*) AS n
FROM traffic_valid
WHERE flow > 0 AND speed > 0;"""

Q["E02_mod"] = """-- E02 modified: Spearman (rank) correlations on a 5% sample
WITH s AS (
  SELECT PERCENT_RANK() OVER (ORDER BY speed) AS r_speed,
         PERCENT_RANK() OVER (ORDER BY flow) AS r_flow,
         PERCENT_RANK() OVER (ORDER BY occupancy) AS r_occ
  FROM traffic_valid
  WHERE flow > 0 AND speed > 0 AND rand(42) < 0.05
)
SELECT ROUND(corr(r_flow, r_speed), 4) AS rho_flow_speed,
       ROUND(corr(r_occ, r_speed), 4) AS rho_occ_speed,
       ROUND(corr(r_flow, r_occ), 4) AS rho_flow_occ,
       COUNT(*) AS n_sample
FROM s;"""

Q["E03"] = """-- E03 Within-sensor correlations
WITH c AS (
  SELECT sensor_id,
         corr(occupancy, speed) AS r_occ_speed,
         corr(flow, speed) AS r_flow_speed
  FROM traffic_valid
  WHERE flow > 0 AND speed > 0
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
)
SELECT percentile_approx(r_occ_speed, array(0.1, 0.5, 0.9)) AS occ_speed_p10_p50_p90,
       percentile_approx(r_flow_speed, array(0.1, 0.5, 0.9)) AS flow_speed_p10_p50_p90,
       COUNT(*) AS sensors
FROM c;"""

Q["E03_mod"] = """-- E03 modified: exclude interpolated readings
WITH c AS (
  SELECT sensor_id,
         corr(occupancy, speed) AS r_occ_speed,
         corr(flow, speed) AS r_flow_speed
  FROM traffic_valid
  WHERE flow > 0 AND speed > 0 AND is_interpolated = 0
  GROUP BY sensor_id HAVING COUNT(*) >= 2000
)
SELECT percentile_approx(r_occ_speed, array(0.1, 0.5, 0.9)) AS occ_speed_p10_p50_p90,
       percentile_approx(r_flow_speed, array(0.1, 0.5, 0.9)) AS flow_speed_p10_p50_p90,
       COUNT(*) AS sensors
FROM c;"""

Q["E04"] = """-- E04 Share of speed variance explained by hour of day (eta squared)
WITH h AS (
  SELECT hour, COUNT(*) AS n, AVG(speed) AS m, VAR_POP(speed) AS v
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY hour
), g AS (
  SELECT SUM(n * m) / SUM(n) AS gm FROM h
)
SELECT ROUND(SUM(n * POW(m - gm, 2)) /
             (SUM(n * POW(m - gm, 2)) + SUM(n * v)), 4) AS eta_squared_speed_by_hour
FROM h CROSS JOIN g;"""

Q["E04_mod"] = """-- E04 modified: weekday instead of hour
WITH h AS (
  SELECT dow, COUNT(*) AS n, AVG(speed) AS m, VAR_POP(speed) AS v
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY dow
), g AS (
  SELECT SUM(n * m) / SUM(n) AS gm FROM h
)
SELECT ROUND(SUM(n * POW(m - gm, 2)) /
             (SUM(n * POW(m - gm, 2)) + SUM(n * v)), 4) AS eta_squared_speed_by_dow
FROM h CROSS JOIN g;"""

Q["E05"] = """-- E05 Weekday vs weekend behaviour
SELECT is_weekend, COUNT(*) AS n,
       ROUND(AVG(speed), 2) AS mean_speed,
       percentile_approx(speed, 0.5) AS median_speed,
       ROUND(STDDEV(speed), 2) AS sd_speed,
       ROUND(AVG(flow), 2) AS mean_flow,
       percentile_approx(flow, 0.5) AS median_flow
FROM traffic_valid
WHERE flow > 0 AND speed > 0
GROUP BY is_weekend
ORDER BY is_weekend;"""

Q["E05_mod"] = """-- E05 modified: July only
SELECT is_weekend, COUNT(*) AS n,
       ROUND(AVG(speed), 2) AS mean_speed,
       percentile_approx(speed, 0.5) AS median_speed,
       ROUND(STDDEV(speed), 2) AS sd_speed,
       ROUND(AVG(flow), 2) AS mean_flow,
       percentile_approx(flow, 0.5) AS median_flow
FROM traffic_valid
WHERE flow > 0 AND speed > 0 AND month = 7
GROUP BY is_weekend
ORDER BY is_weekend;"""

Q["E06"] = """-- E06 Speed distribution (5 km/h bins)
SELECT FLOOR(speed / 5) * 5 AS speed_bin, COUNT(*) AS n
FROM traffic_valid
WHERE flow > 0 AND speed > 0
GROUP BY 1
ORDER BY 1;"""

Q["E06_mod"] = """-- E06 modified: flow distribution in 500 veh/h bins
SELECT FLOOR(flow / 500) * 500 AS flow_bin, COUNT(*) AS n
FROM traffic_valid
GROUP BY 1
ORDER BY 1;"""

Q["E07"] = """-- E07 Shape: skewness and kurtosis
SELECT ROUND(skewness(speed), 3) AS skew_speed,
       ROUND(kurtosis(speed), 3) AS kurt_speed,
       ROUND(skewness(flow), 3) AS skew_flow,
       ROUND(skewness(occupancy), 3) AS skew_occ
FROM traffic_valid
WHERE flow > 0 AND speed > 0;"""

Q["E07_mod"] = """-- E07 modified: shape by weekday/weekend
SELECT is_weekend,
       ROUND(skewness(speed), 3) AS skew_speed,
       ROUND(kurtosis(speed), 3) AS kurt_speed,
       ROUND(skewness(flow), 3) AS skew_flow,
       ROUND(skewness(occupancy), 3) AS skew_occ
FROM traffic_valid
WHERE flow > 0 AND speed > 0
GROUP BY is_weekend
ORDER BY is_weekend;"""

Q["E08"] = """-- E08 2-D binned density: occupancy vs speed
SELECT FLOOR(occupancy / 2) * 2 AS occ_bin,
       FLOOR(speed / 5) * 5 AS speed_bin,
       COUNT(*) AS n
FROM traffic_valid
WHERE flow > 0 AND speed > 0
GROUP BY 1, 2
ORDER BY 1, 2;"""

Q["E08_mod"] = """-- E08 modified: coarser bins (5 occupancy / 10 speed)
SELECT FLOOR(occupancy / 5) * 5 AS occ_bin,
       FLOOR(speed / 10) * 10 AS speed_bin,
       COUNT(*) AS n
FROM traffic_valid
WHERE flow > 0 AND speed > 0
GROUP BY 1, 2
ORDER BY 1, 2;"""

Q["F01"] = """-- F01 GROUP BY + HAVING + CTE: sensors slower than the network average
WITH net AS (SELECT AVG(speed) AS a FROM traffic_valid WHERE flow > 0 AND speed > 0)
SELECT sensor_id, ROUND(AVG(speed), 2) AS avg_speed, COUNT(*) AS n
FROM traffic_valid CROSS JOIN net
WHERE flow > 0 AND speed > 0
GROUP BY sensor_id, net.a
HAVING COUNT(*) >= 2000 AND AVG(speed) < net.a
ORDER BY avg_speed
LIMIT 20;"""

Q["F01_mod"] = """-- F01 modified: sensors faster than the network average
WITH net AS (SELECT AVG(speed) AS a FROM traffic_valid WHERE flow > 0 AND speed > 0)
SELECT sensor_id, ROUND(AVG(speed), 2) AS avg_speed, COUNT(*) AS n
FROM traffic_valid CROSS JOIN net
WHERE flow > 0 AND speed > 0
GROUP BY sensor_id, net.a
HAVING COUNT(*) >= 2000 AND AVG(speed) > net.a
ORDER BY avg_speed DESC
LIMIT 20;"""

Q["F02"] = """-- F02 Multiple-column aggregation
SELECT month, is_weekend, hour, COUNT(*) AS n,
       ROUND(AVG(speed), 2) AS avg_speed,
       ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
GROUP BY month, is_weekend, hour
ORDER BY month, is_weekend, hour;"""

Q["F02_mod"] = """-- F02 modified: July only
SELECT month, is_weekend, hour, COUNT(*) AS n,
       ROUND(AVG(speed), 2) AS avg_speed,
       ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
WHERE month = 7
GROUP BY month, is_weekend, hour
ORDER BY month, is_weekend, hour;"""

Q["F03"] = """-- F03 Monthly share in speed-to-reference bands
SELECT month,
  ROUND(100 * AVG(CASE WHEN speed_ratio >= 0.9 THEN 1.0 ELSE 0.0 END), 2) AS pct_near_free_flow,
  ROUND(100 * AVG(CASE WHEN speed_ratio >= 0.6 AND speed_ratio < 0.9 THEN 1.0 ELSE 0.0 END), 2) AS pct_reduced,
  ROUND(100 * AVG(CASE WHEN speed_ratio < 0.6 THEN 1.0 ELSE 0.0 END), 2) AS pct_low
FROM cong_eval
GROUP BY month
ORDER BY month;"""

Q["F03_mod"] = """-- F03 modified: add the heavy-congestion share
SELECT month,
  ROUND(100 * AVG(CASE WHEN speed_ratio >= 0.9 THEN 1.0 ELSE 0.0 END), 2) AS pct_near_free_flow,
  ROUND(100 * AVG(CASE WHEN speed_ratio >= 0.6 AND speed_ratio < 0.9 THEN 1.0 ELSE 0.0 END), 2) AS pct_reduced,
  ROUND(100 * AVG(CASE WHEN speed_ratio < 0.6 THEN 1.0 ELSE 0.0 END), 2) AS pct_low,
  ROUND(100 * AVG(CASE WHEN level = 'heavy' THEN 1.0 ELSE 0.0 END), 2) AS pct_heavy
FROM cong_eval
GROUP BY month
ORDER BY month;"""

Q["F04"] = """-- F04 Join traffic with the sensor baseline
SELECT t.sensor_id, ROUND(b.ref_speed, 2) AS ref_speed,
       ROUND(100 * AVG(CASE WHEN t.speed < b.ref_speed THEN 1.0 ELSE 0.0 END), 2) AS pct_below_ref
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0
GROUP BY t.sensor_id, b.ref_speed
ORDER BY pct_below_ref DESC
LIMIT 20;"""

Q["F04_mod"] = """-- F04 modified: sensors least often below their reference
SELECT t.sensor_id, ROUND(b.ref_speed, 2) AS ref_speed,
       ROUND(100 * AVG(CASE WHEN t.speed < b.ref_speed THEN 1.0 ELSE 0.0 END), 2) AS pct_below_ref
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0
GROUP BY t.sensor_id, b.ref_speed
ORDER BY pct_below_ref ASC
LIMIT 20;"""

Q["F05"] = """-- F05 Hours whose mean flow exceeds the overall mean flow
SELECT hour, ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
GROUP BY hour
HAVING AVG(flow) > (SELECT AVG(flow) FROM traffic_valid)
ORDER BY hour;"""

Q["F05_mod"] = """-- F05 modified: compare with the overall median flow
SELECT hour, ROUND(AVG(flow), 2) AS avg_flow
FROM traffic_valid
GROUP BY hour
HAVING AVG(flow) > (SELECT percentile_approx(flow, 0.5) FROM traffic_valid)
ORDER BY hour;"""

Q["F06"] = """-- F06 Each sensor's busiest hour
WITH sh AS (
  SELECT sensor_id, hour, AVG(flow) AS avg_flow
  FROM traffic_valid GROUP BY sensor_id, hour
), r AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY sensor_id ORDER BY avg_flow DESC) AS rn FROM sh
)
SELECT hour AS busiest_hour, COUNT(*) AS sensors
FROM r WHERE rn = 1
GROUP BY hour
ORDER BY sensors DESC;"""

Q["F06_mod"] = """-- F06 modified: each sensor's busiest 15-minute slot
WITH ss AS (
  SELECT sensor_id, slot, AVG(flow) AS avg_flow
  FROM traffic_valid GROUP BY sensor_id, slot
), r AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY sensor_id ORDER BY avg_flow DESC) AS rn FROM ss
)
SELECT slot AS busiest_slot, COUNT(*) AS sensors
FROM r WHERE rn = 1
GROUP BY slot
ORDER BY sensor_id DESC
LIMIT 96;"""

Q["F07"] = """-- F07 Top-3 slowest hours per sensor
WITH sh AS (
  SELECT sensor_id, hour, AVG(speed) AS avg_speed
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY sensor_id, hour
), r AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY sensor_id ORDER BY avg_speed) AS rn FROM sh
)
SELECT * FROM r WHERE rn <= 3
ORDER BY sensor_id, rn
LIMIT 60;"""

Q["F07_mod"] = """-- F07 modified: top-5 slowest hours per sensor
WITH sh AS (
  SELECT sensor_id, hour, AVG(speed) AS avg_speed
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY sensor_id, hour
), r AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY sensor_id ORDER BY avg_speed) AS rn FROM sh
)
SELECT * FROM r WHERE rn <= 5
ORDER BY sensor_id, rn
LIMIT 100;"""

Q["F08"] = """-- F08 RANK vs DENSE_RANK vs ROW_NUMBER on tied values
WITH f AS (
  SELECT sensor_id, ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 0) AS pct
  FROM cong_eval GROUP BY sensor_id HAVING COUNT(*) >= 2000
)
SELECT sensor_id, pct,
       RANK() OVER (ORDER BY pct DESC) AS rk,
       DENSE_RANK() OVER (ORDER BY pct DESC) AS drk,
       ROW_NUMBER() OVER (ORDER BY pct DESC) AS rn
FROM f
ORDER BY pct DESC
LIMIT 30;"""

Q["F08_mod"] = """-- F08 modified: one-decimal rounding creates more ties
WITH f AS (
  SELECT sensor_id, ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 1) AS pct
  FROM cong_eval GROUP BY sensor_id HAVING COUNT(*) >= 2000
)
SELECT sensor_id, pct,
       RANK() OVER (ORDER BY pct DESC) AS rk,
       DENSE_RANK() OVER (ORDER BY pct DESC) AS drk,
       ROW_NUMBER() OVER (ORDER BY pct DESC) AS rn
FROM f
ORDER BY pct DESC
LIMIT 30;"""

Q["F09"] = """-- F09 7-day moving average of daily network speed (historical smoothing)
WITH d AS (
  SELECT to_date(ts) AS d, AVG(speed) AS avg_speed
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY to_date(ts)
)
SELECT d, ROUND(avg_speed, 2) AS daily_avg,
       ROUND(AVG(avg_speed) OVER (ORDER BY d ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS ma7
FROM d ORDER BY d;"""

Q["F09_mod"] = """-- F09 modified: 14-day moving average
WITH d AS (
  SELECT to_date(ts) AS d, AVG(speed) AS avg_speed
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY to_date(ts)
)
SELECT d, ROUND(avg_speed, 2) AS daily_avg,
       ROUND(AVG(avg_speed) OVER (ORDER BY d ROWS BETWEEN 13 PRECEDING AND CURRENT ROW), 2) AS ma14
FROM d ORDER BY d;"""

Q["F10"] = """-- F10 Weekly aggregation
SELECT CAST(date_trunc('week', ts) AS DATE) AS week_start,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(speed), 2) AS avg_speed
FROM traffic_valid
GROUP BY 1
ORDER BY 1;"""

Q["F10_mod"] = """-- F10 modified: weekday vs weekend within each week
SELECT CAST(date_trunc('week', ts) AS DATE) AS week_start, is_weekend,
       ROUND(AVG(flow), 2) AS avg_flow,
       ROUND(AVG(speed), 2) AS avg_speed
FROM traffic_valid
GROUP BY 1, 2
ORDER BY 1, 2;"""

Q["F11"] = """-- F11 Top-5 congested sensors each month
WITH m AS (
  SELECT month, sensor_id, COUNT(*) AS n,
         AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS frac
  FROM cong_eval GROUP BY month, sensor_id HAVING COUNT(*) >= 500
), r AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY month ORDER BY frac DESC) AS rn FROM m
)
SELECT month, sensor_id, ROUND(100 * frac, 2) AS pct_congested
FROM r WHERE rn <= 5
ORDER BY month, rn;"""

Q["F11_mod"] = """-- F11 modified: DENSE_RANK instead of ROW_NUMBER
WITH m AS (
  SELECT month, sensor_id, COUNT(*) AS n,
         AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END) AS frac
  FROM cong_eval GROUP BY month, sensor_id HAVING COUNT(*) >= 500
), r AS (
  SELECT *, DENSE_RANK() OVER (PARTITION BY month ORDER BY frac DESC) AS rn FROM m
)
SELECT month, sensor_id, ROUND(100 * frac, 2) AS pct_congested
FROM r WHERE rn <= 5
ORDER BY month, rn;"""

Q["F12"] = """-- F12 Month-over-month speed change (LAG)
WITH m AS (
  SELECT month, AVG(speed) AS avg_speed
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY month
)
SELECT month, ROUND(avg_speed, 2) AS avg_speed,
       ROUND(100 * (avg_speed - LAG(avg_speed) OVER (ORDER BY month))
             / LAG(avg_speed) OVER (ORDER BY month), 2) AS pct_change
FROM m ORDER BY month;"""

Q["F12_mod"] = """-- F12 modified: largest drop first
WITH m AS (
  SELECT month, AVG(speed) AS avg_speed
  FROM traffic_valid WHERE flow > 0 AND speed > 0 GROUP BY month
)
SELECT month, ROUND(avg_speed, 2) AS avg_speed,
       ROUND(100 * (avg_speed - LAG(avg_speed) OVER (ORDER BY month))
             / LAG(avg_speed) OVER (ORDER BY month), 2) AS pct_change
FROM m ORDER BY pct_change ASC;"""

Q["F13"] = """-- F13 Interpolation sensitivity of the congestion share
SELECT is_interpolated, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval
GROUP BY is_interpolated
ORDER BY is_interpolated;"""

Q["F13_mod"] = """-- F13 modified: interpolation effect by month
SELECT month, is_interpolated, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM cong_eval
GROUP BY month, is_interpolated
ORDER BY month, is_interpolated;"""

Q["T01"] = """-- T01 Speed-ratio histogram (0.05 bins) for the valley/shoulder test
SELECT FLOOR(t.speed / b.ref_speed * 20) / 20.0 AS ratio_bin, COUNT(*) AS n
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0 AND t.is_interpolated = 0
GROUP BY 1
ORDER BY 1;"""

Q["T01_mod"] = """-- T01 modified: 0.10 ratio bins
SELECT FLOOR(t.speed / b.ref_speed * 10) / 10.0 AS ratio_bin, COUNT(*) AS n
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0 AND t.is_interpolated = 0
GROUP BY 1
ORDER BY 1;"""

Q["T02"] = """-- T02 Occupancy corroboration by ratio band
SELECT FLOOR(t.speed / b.ref_speed * 10) / 10.0 AS ratio_band, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 1) AS pct_at_or_above_crit,
       ROUND(AVG(t.occupancy), 2) AS avg_occ
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0 AND t.is_interpolated = 0 AND b.occ_crit IS NOT NULL
GROUP BY 1
ORDER BY 1;"""

Q["T02_mod"] = """-- T02 modified: finer 0.05 bands and mean flow
SELECT FLOOR(t.speed / b.ref_speed * 20) / 20.0 AS ratio_band, COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 1) AS pct_at_or_above_crit,
       ROUND(AVG(t.flow), 1) AS avg_flow
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0 AND t.is_interpolated = 0 AND b.occ_crit IS NOT NULL
GROUP BY 1
ORDER BY 1;"""

Q["T03"] = """-- T03 Sensitivity of the congested share to the threshold (single pass)
SELECT COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.40 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_040,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.50 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_050,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.60 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_060,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.70 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_070,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.75 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_075,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.80 THEN 1.0 ELSE 0.0 END), 2) AS pct_lt_080
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0 AND t.is_interpolated = 0;"""

Q["T03_mod"] = """-- T03 modified: heavy-congestion share by threshold (requires occupancy at crit)
SELECT COUNT(*) AS n,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.45 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_045,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.50 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_050,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.55 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_055,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.60 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_060,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.65 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_065,
  ROUND(100 * AVG(CASE WHEN t.speed / b.ref_speed < 0.70 AND t.occupancy >= b.occ_crit THEN 1.0 ELSE 0.0 END), 2) AS heavy_lt_070
FROM traffic_valid t
JOIN sensor_baseline b ON t.sensor_id = b.sensor_id
WHERE t.flow > 0 AND t.speed > 0 AND t.is_interpolated = 0 AND b.occ_crit IS NOT NULL;"""

for k, v in Q.items():
    (OUT / f"{k}.sql").write_text(v + "\n", encoding="utf-8")
print(f"wrote {len(Q)} E/F/T query files")
