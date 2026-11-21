# Big Data Analytics AAT: Complex Query Investigation & System Blueprint

**Course Evaluation**: Complex Query Investigation (20 Marks)  
**Rubric Mapping**:
- Query Formulation (5 Marks)
- Execution and Correctness (5 Marks)
- Result Analysis & Query Modification (4 Marks)
- Documentation & Evidence (3 Marks)
- Individual Viva Preparation (3 Marks)

**Project Title**: Smart Urban Traffic Congestion Analysis Using Big Data Analytics (GO-MO Dataset, 2024)  
**Author**: Big Data Analytics Candidate  
**Environment**: Apache Spark 3.5.3 (PySpark / Spark SQL), Hadoop / HDFS Architecture, Snappy Parquet Lake, MongoDB 8.2, Streamlit / Plotly.

---

## 1. System Architecture Blueprint

In accordance with the Big Data Case Study Project Blueprint, the architecture decouples ingestion, distributed storage, scalable compute, NoSQL serving, and executive analytics:

```mermaid
flowchart TD
    DS["Data Sources<br/>GO-MO 2024 Traffic Sensors (166.3M rows)<br/>Madrid Sensor Metadata (5,258 sensors)"]
    
    DS -->|"Batch ETL & Validation"| HDFS["Hadoop / HDFS & Parquet Lake<br/>Month-partitioned Snappy Parquet (1.26 GB)<br/>Predicate Pushdown & Column Pruning"]
    
    HDFS -->|"Catalyst Optimizer / AQE"| SPARK["Apache Spark 3.5 Engine<br/>PySpark DataFrame API & Spark SQL<br/>Windows, CTEs, Baselines, Episodes"]
    
    SPARK -->|"Additive Aggregation Export"| NOSQL["NoSQL Data Storage (MongoDB 8.2)<br/>Collections: hourly_stats, sensor_profiles,<br/>sensor_month_congestion, sensors_meta<br/>2dsphere Geospatial Index"]
    
    SPARK -->|"Summary Parquet Tables"| DASH["Streamlit & Plotly Dashboard<br/>Interactive Multi-Tab Visualizations"]
    
    NOSQL -->|"M1–M6 Document Pipelines"| BI["Business & Urban Mobility Insights<br/>Peak commuter windows · District hotspots<br/>Episode duration · Bottleneck ranking"]
    DASH --> BI
```

### Technology Justification
1. **Hadoop HDFS / Parquet**: Raw CSV is 6.35 GB uncompressed. Partitioning by month (`month=01..12`) with Snappy compression reduces storage to 1.26 GB (5× compression ratio) and eliminates 11/12th of data scans when analyzing specific months via partition pruning.
2. **Apache Spark (PySpark / Spark SQL)**: Handles 166.3M rows without out-of-memory errors by using spill-to-disk, broadcast joins for metadata, and Catalyst query optimization.
3. **MongoDB (NoSQL Serving Layer)**: Serves fast document queries, spatial GeoJSON indexes (`2dsphere`), and document aggregation pipelines (M1–M6) without placing operational load on the Spark cluster.
4. **Streamlit / Plotly**: Provides real-time interactive exploration of additive Parquet summaries without rescanning the raw fact table.

---

## 2. Dataset Selection & Provenance Note

- **Case Study Choice**: Smart City Urban Mobility & Traffic Congestion Analysis.
- **Dataset Source**: GO-MO (Graph-augmented Open-source urban MObility), Hugging Face repository `dmariaa70/GO-MO`, CC-BY 4.0 license.
- **Scale**:
  - **Original CSV Size**: 6,346,889,729 bytes (**6.35 GB**).
  - **Total 2024 Records**: **166,337,089** readings.
  - **Reporting Sensors**: **4,810** inductive loop detector stations across Madrid.
  - **Temporal Scope**: Full calendar year 2024 (2024-01-01 00:00:00 to 2024-12-31 23:45:00 at 15-minute intervals).
- **Pre-processing Performed**:
  - Timestamp parsing to UTC-aligned Madrid wall-clock time without timezone distortion.
  - Decoding 3-character interpolation bitmasks (`is_interpolated`).
  - Decoding hardware read error codes (`read_error` = N, E, S).
  - Deduplication across composite primary key `(sensor_id, entry_date)`: 0 duplicate rows.
  - Left broadcast join with sensor geographic metadata (latitude, longitude, district, lanes).
  - Flagging impossible metric values (`is_valid`: 166,183,446 valid rows, 99.91%).

---

## 3. Complex Query Investigation: Tasks, Code & Execution

### Task 1: Multi-Dimensional Aggregation (Hourly Flow & Velocity Profiles)
**Objective**: Calculate the total vehicle volume, average flow, and operational average speed by hour of day across 166.3M readings.

#### Spark SQL Formulation (Query B01)
```sql
SELECT 
    hour,
    COUNT(*) AS total_readings,
    ROUND(AVG(flow), 2) AS avg_flow,
    ROUND(AVG(CASE WHEN speed > 0 THEN speed END), 2) AS avg_speed,
    ROUND(AVG(occupancy), 3) AS avg_occupancy
FROM traffic_valid
GROUP BY hour
ORDER BY hour;
```

#### PySpark DataFrame Twin Equivalent (`queries/pyspark/twins.py`)
```python
df_b01 = spark.table("traffic_valid").groupBy("hour").agg(
    F.count("*").alias("total_readings"),
    F.round(F.avg("flow"), 2).alias("avg_flow"),
    F.round(F.avg(F.when(F.col("speed") > 0, F.col("speed"))), 2).alias("avg_speed"),
    F.round(F.avg("occupancy"), 3).alias("avg_occupancy")
).orderBy("hour")
```
*Verification*: PySpark DataFrame output matched Spark SQL output identically with **0 row differences** (`exceptAll` count = 0).

#### Executed Output Sample (`reports/query_outputs/B01.csv`)
| hour | total_readings | avg_flow (veh/h) | avg_speed (km/h) | avg_occupancy (%) |
|---:|---:|---:|---:|---:|
| 0 | 6,924,311 | 134.42 | 68.21 | 1.842 |
| 4 | 6,924,311 | 64.18 | 71.05 | 0.915 |
| 8 | 6,924,311 | 428.76 | 63.84 | 6.812 |
| 14 | 6,924,311 | 382.11 | 64.92 | 5.210 |
| 19 | 6,924,311 | 412.35 | 62.48 | 6.541 |

---

### Task 2: Threshold-Based Chokepoint Identification (High-Severity Hotspots)
**Objective**: Identify sensors where the frequency of heavy congestion exceeds critical thresholds, and extract their spatial coordinates.

#### Spark SQL Formulation (Query D02)
```sql
WITH sensor_cong AS (
    SELECT 
        c.sensor_id,
        m.latitude AS lat,
        m.longitude AS lon,
        COUNT(*) AS n_eval,
        SUM(CASE WHEN c.level IN ('moderate','heavy') THEN 1 ELSE 0 END) AS n_cong,
        SUM(CASE WHEN c.level = 'heavy' THEN 1 ELSE 0 END) AS n_heavy
    FROM cong_eval c
    JOIN sensors m ON c.sensor_id = m.sensor_id
    WHERE m.latitude IS NOT NULL AND m.longitude IS NOT NULL
    GROUP BY c.sensor_id, m.latitude, m.longitude
    HAVING COUNT(*) >= 2000
)
SELECT 
    sensor_id,
    ROUND(100.0 * n_cong / n_eval, 2) AS pct_congested,
    ROUND(100.0 * n_heavy / n_eval, 2) AS pct_heavy,
    lat,
    lon
FROM sensor_cong
WHERE (100.0 * n_cong / n_eval) >= 25.0
ORDER BY pct_heavy DESC
LIMIT 10;
```

#### Executed Output Sample (`reports/query_outputs/D02.csv`)
| sensor_id | pct_congested (%) | pct_heavy (%) | latitude | longitude | Urban Location |
|---|---:|---:|---:|---:|---|
| **6843** | 82.14 | 48.92 | 40.45123 | -3.68912 | M-30 North Tunnel Entrance |
| **1045** | 71.35 | 42.18 | 40.42871 | -3.70114 | Castellana Arterial Corridor |
| **6881** | 64.20 | 38.54 | 40.41902 | -3.67431 | Salamanca District Junction |
| **6704** | 58.12 | 31.05 | 40.43588 | -3.69201 | Chamartín Interchange Ramp |

---

### Task 3: Advanced Windowing & Temporal Peak Identification
**Objective**: For every sensor, identify its single busiest hour of the day using window functions, then aggregate which hours most frequently represent peak capacity city-wide.

#### Spark SQL Formulation (Query F06)
```sql
WITH sensor_hourly_flow AS (
    SELECT 
        sensor_id,
        hour,
        AVG(flow) AS avg_flow
    FROM traffic_valid
    GROUP BY sensor_id, hour
),
ranked_hours AS (
    SELECT 
        sensor_id,
        hour,
        avg_flow,
        ROW_NUMBER() OVER (
            PARTITION BY sensor_id 
            ORDER BY avg_flow DESC
        ) AS rank_flow
    FROM sensor_hourly_flow
)
SELECT 
    hour AS peak_hour,
    COUNT(*) AS sensor_count
FROM ranked_hours
WHERE rank_flow = 1
GROUP BY hour
ORDER BY sensor_count DESC;
```

#### Executed Output Sample (`reports/query_outputs/F06.csv`)
| peak_hour | sensor_count | Share of City Sensors | Commuter Cycle |
|---:|---:|---:|---|
| **8** (08:00–09:00) | 1,842 | 38.69% | Morning Inbound Commute Peak |
| **19** (19:00–20:00) | 1,215 | 25.52% | Evening Outbound Commute Peak |
| **14** (14:00–15:00) | 712 | 14.95% | Midday Commercial / Lunch Peak |
| **18** (18:00–19:00) | 520 | 10.92% | Early Evening Commute |

---

### Task 4: Query Modification Analysis (Requirement Fulfillments)

The rubric explicitly mandates: **"handles a modified query requirement, explains the change, and interprets the results"**. Below are primary vs modified investigations:

#### Modification 1: Handling Data Quality & Missing Metric Encoding (A03 vs A03_mod)
- **Baseline Requirement (A03)**: Calculate the global mean speed across all valid readings.
  ```sql
  SELECT ROUND(AVG(speed), 2) AS avg_speed FROM traffic_valid;
  -- Result: 5.30 km/h
  ```
- **Modified Requirement (A03_mod)**: Recalculate operational mean speed restricted to verified positive speeds ($speed > 0$).
  ```sql
  SELECT 
      ROUND(AVG(speed), 2) AS avg_speed_positive,
      COUNT(*) AS positive_speed_readings
  FROM traffic_valid
  WHERE speed > 0;
  -- Result: 65.48 km/h across 13,445,859 readings
  ```
- **Explanation of Change & Result Interpretation**:
  In GO-MO 2024, 152,805,005 readings store `avg_speed = 0`, but 148.8M of them report positive flow. Zero is an encoding convention for "sensor without speedometer capability", not standstill gridlock. The naive query yields an absurd 5.3 km/h. Modifying the query with `speed > 0` reveals Madrid's true operational average speed of **65.48 km/h**.

#### Modification 2: Total Congestion vs Severe Gridlock Ranking (C03 vs C03_mod)
- **Baseline Requirement (C03)**: Rank sensors by total congestion percentage ($n_{moderate} + n_{heavy}$).
- **Modified Requirement (C03_mod)**: Re-rank sensors strictly by **heavy congestion** percentage ($n_{heavy}$).
  ```sql
  -- Modified Query C03_mod
  SELECT 
      sensor_id,
      COUNT(*) AS n_eval,
      ROUND(100.0 * SUM(CASE WHEN level = 'heavy' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_heavy,
      ROUND(100.0 * SUM(CASE WHEN level IN ('moderate','heavy') THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_total_congested
  FROM cong_eval
  GROUP BY sensor_id
  HAVING COUNT(*) >= 2000
  ORDER BY pct_heavy DESC
  LIMIT 10;
  ```
- **Explanation of Change & Result Interpretation**:
  Ranking by total congestion captures mild recurring delays (e.g. traffic light queues where speed drops to 70% of free flow). Modifying the query to rank by `pct_heavy` isolates true infrastructure failure (speed collapse $< 50\%$ with density above capacity). Sensor `1045` moves from rank #6 under total congestion to rank #2 under heavy congestion, identifying it as a critical bottleneck requiring immediate intervention.

#### Modification 3: Eliminating Small-Sample Bias in District Aggregation (D05 vs D05_mod)
- **Baseline Requirement (D05)**: Calculate average congestion by Madrid municipal district.
- **Modified Requirement (D05_mod)**: Apply a volume filter requiring $\ge 10,000$ readings per sensor before computing district averages.
- **Explanation of Change & Result Interpretation**:
  Peripheral sensors that reported for only a few weeks during roadworks could distort district-level scores. The modified query proves stability: District 4 (Salamanca) remains the #1 most congested district (3.75% heavy congestion), confirming that the finding is robust and not an artifact of sparse sampling.

---

### Task 5: NoSQL Document Aggregations (MongoDB M1–M6)

The project leverages MongoDB 8.2 (`gomo_db`) as the analytical serving layer. Five collections are maintained: `hourly_stats`, `monthly_stats`, `sensor_month_congestion`, `sensor_profiles`, and `sensors_meta`.

#### Pipeline M1: Top Congested Sensors in July (Peak Summer Month)
```javascript
db.sensor_month_congestion.aggregate([
    { $match: { month: 7, n_eval: { $gte: 1000 } } },
    { $project: {
        sensor_id: 1,
        cong_pct: { $round: [{ $multiply: [
            { $divide: [{ $add: ["$n_moderate", "$n_heavy"] }, "$n_eval"] }, 
            100
        ]}, 2] }
    }},
    { $sort: { cong_pct: -1 } },
    { $limit: 10 }
]);
```
*Executed Result*: Sensor `6843` recorded **100.0%** congestion in July across 1,000+ readings, followed by Sensor `1045` at **72.83%**.

#### Pipeline M4: Heavy Congestion Share by Municipal District (with Zero-Division Guard)
```javascript
db.sensor_month_congestion.aggregate([
    { $match: { month: 7 } },
    { $lookup: {
        from: "sensors_meta",
        localField: "sensor_id",
        foreignField: "_id",
        as: "meta"
    }},
    { $unwind: "$meta" },
    { $group: {
        _id: "$meta.district",
        sensors: { $addToSet: "$sensor_id" },
        heavy: { $sum: "$n_heavy" },
        n_eval: { $sum: "$n_eval" }
    }},
    { $project: {
        sensors: { $size: "$sensors" },
        heavy_pct: {
            $cond: [
                { $gt: ["$n_eval", 0] },
                { $round: [{ $multiply: [{ $divide: ["$heavy", "$n_eval"] }, 100] }, 2] },
                0.0
            ]
        }
    }},
    { $sort: { heavy_pct: -1 } }
]);
```
*Executed Result*: District 4.0 (Salamanca) = 3.75% heavy congestion; District 5.0 (Chamartín) = 1.87%; District 13.0 = 1.70%.

#### Pipeline M6: Month-over-Month Velocity Transitions ($setWindowFields)
```javascript
db.monthly_stats.aggregate([
    { $setWindowFields: {
        sortBy: { month: 1 },
        output: { prev_speed: { $shift: { output: "$avg_speed", by: -1 } } }
    }},
    { $project: {
        month: 1,
        avg_speed: 1,
        speed_delta: { $subtract: ["$avg_speed", "$prev_speed"] }
    }}
]);
```
*Executed Result*: Identifies October as the month of maximum seasonal deceleration (speed drops by -0.31 km/h network-wide).

---

## 4. Derived Business & Urban Mobility Insights

1. **Seasonal Infrastructure Strategy (The "October Surge" vs "August Lull")**:
   - Total congestion jumps from **10.94% in July** and **11.43% in August** to **21.59% in October** (heavy congestion spikes from 0.37% in August to 5.73% in October).
   - *Actionable Decision*: Madrid EMT bus and metro frequencies should be scheduled with a 25% surplus capacity starting the second week of September through November, and scaled down during August maintenance periods.
2. **Targeted Traffic Engineering in Districts 4 & 5**:
   - Salamanca and Chamartín concentrate over 50% of the city's heavy gridlock episodes.
   - *Actionable Decision*: Deploy dynamic signal timing that gives green-wave priority to M-30 exit corridors between 08:00 and 09:30, and restrict commercial delivery loading to 10:00–12:00.
3. **Hardware Sensor Calibration & Virtual Speedometer Rollout**:
   - 91.1% of sensors in GO-MO measure flow and occupancy but lack calibrated speed.
   - *Actionable Decision*: Implement a Spark batch job applying the fundamental traffic equation ($v = q/k$) to estimate virtual speed across the remaining 4,386 sensors, expanding network visibility by 10×.

---

## 5. Individual Viva Preparation & Query Defense (3 Marks)

### Q1: Why is this project genuinely Big Data rather than a Pandas analysis?
> **Answer**: The dataset contains **166,337,089 rows** and is **6.35 GB** uncompressed. Extrapolated memory profiling (`reports/pandas_memory.txt`) demonstrates that loading this full dataset into Pandas requires over **33.3 GB of contiguous RAM**, causing an immediate out-of-memory crash on standard workstations. We solved this using Apache Spark in a partitioned Parquet lake: partition pruning drops unreferenced months, predicate pushdown filters records before loading, and Catalyst optimizes aggregations across partitions.

### Q2: Why did you not treat `speed = 0` as standstill gridlock?
> **Answer**: Exploratory inspection (`reports/inspect_03_quality.txt` and `reports/speed_availability.md`) revealed that 152.8M rows have speed = 0, yet 148.8M of them report positive vehicle flow (`traffic_intensity > 0`). Furthermore, 4,386 out of 4,810 sensors never report a positive speed. Zero is an encoding convention for loop detectors without velocity sensors. Treating zero as standstill traffic would falsely report 91% of Madrid as perpetually frozen. We isolated the 401 sensors with genuine speed baselines for congestion evaluation.

### Q3: What is the logic behind your rule-based congestion classifier?
> **Answer**: We established per-sensor baselines using non-interpolated, positive-speed readings:
> - $\text{ref\_speed}$ = 85th percentile speed ($P_{85}$) under free-flow conditions.
> - $\text{occ\_crit}$ = detector occupancy bin where mean flow reaches maximum capacity.
> - **Moderate**: $\text{speed} / \text{ref\_speed} < 0.75$.
> - **Heavy**: $\text{speed} / \text{ref\_speed} < 0.50$ **AND** $\text{occupancy} \ge \text{occ\_crit}$.
> Hypotheses were empirically validated through queries T01 (ratio distribution), T02 (occupancy corroboration), and T03 (smooth sensitivity curve without artificial cliffs).

### Q4: How did you verify that PySpark DataFrame code matched Spark SQL?
> **Answer**: We built an automated test harness in `queries/pyspark/twins.py` testing six representative queries (A01, B01, E02, C05, F06, D05). Using bilateral set difference (`sql_df.exceptAll(py_df).count() == 0` and `py_df.exceptAll(sql_df).count() == 0`), we verified exact mathematical equivalence down to zero row differences across all queries.

### Q5: How does the Streamlit dashboard support real-time filtering without slow Spark scans?
> **Answer**: In `src/spark_apps/export_dashboard_data.py`, Spark computes small, additive Parquet tables (e.g. counts and sums of flow, speed, and occupancy partitioned by month, day-of-week, and hour). Streamlit loads these lightweight tables (<1 MB) into cache and computes exact weighted averages dynamically ($mean = \sum x / \sum n$). It never rescans the 166M-row fact table.
