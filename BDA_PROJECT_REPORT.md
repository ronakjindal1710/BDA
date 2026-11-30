# SMART URBAN TRAFFIC CONGESTION ANALYSIS USING BIG DATA ANALYTICS
## End-to-End Analysis of the GO-MO Madrid 2024 Sensor Dataset

**Course**: Big Data Analytics (BDA)  
**Academic Evaluation**: Project Report & Technical Defense  
**Dataset**: GO-MO (Graph-augmented Open-source urban MObility) Madrid 2024  
**Scale**: 166,337,089 Records | 4,810 Sensor Stations | Calendar Year 2024 (Leap Year)  
**Primary Tech Stack**: Apache Spark 3.5.3 (PySpark & Spark SQL), Snappy Parquet Lake (HDFS-Ready), MongoDB 8.2 NoSQL Serving Layer, Python 3.12, Streamlit & Plotly.

---

## 1. Executive Summary

Urban road networks in modern metropolises face chronic traffic congestion, causing economic losses, fuel waste, and increased carbon emissions. Analyzing such networks at scale requires ingesting, cleaning, and processing high-frequency sensor telemetry across millions of observations.

This project delivers an end-to-end Big Data Analytics (BDA) pipeline processing **166,337,089 fifteen-minute sensor readings** collected across **4,810 inductive loop detector stations** in Madrid throughout the calendar year 2024. 

Key architectural and methodological achievements include:
1. **Decoupled Big Data Architecture**: Transitioned raw CSV ingestion (6.35 GB) into a partitioned, Snappy-compressed columnar Parquet data lake (1.26 GB, 5× storage reduction), fully configured for both local execution and Hadoop Distributed File System (HDFS).
2. **Data Engineering Diagnostic**: Discovered and resolved a critical encoding anomaly where 152.8 million records stored zero speed despite active traffic flow. Calibrated a deterministic, physics-based baseline across the 401 verified speed-sensing stations.
3. **Deterministic Congestion Intelligence**: Avoided black-box or hallucinated machine learning labels by deriving sensor-specific 85th-percentile free-flow speeds ($P_{85}$) and critical occupancy thresholds ($occ_{crit}$). Identified 459,372 distinct congestion episodes.
4. **Dual-Engine Compute & Advanced Query Suite**: Implemented over 120 Spark SQL queries and their PySpark DataFrame twins with zero discrepancy (`exceptAll = 0`). Executed modified query experiments (`_mod`) to test operational traffic hypotheses.
5. **NoSQL Serving & Geospatial Layer**: Deployed MongoDB 8.2 with `2dsphere` geospatial indexing and document aggregation pipelines (M1–M6) to serve sub-second analytics to an interactive 7-tab Streamlit dashboard.

---

## 2. System Architecture Blueprint

The pipeline adheres to the decoupled Big Data paradigm, separating ingestion, distributed storage, scalable compute, NoSQL serving, and interactive front-end analytics:

```mermaid
flowchart TD
    subgraph Data Sources
        RAW["Raw Traffic CSV (6.35 GB)<br/>166.3M rows (15-min intervals)"]
        META["Sensor Metadata CSV<br/>5,258 rows (Lat, Lon, District)"]
    end

    subgraph Storage & ETL Layer
        ETL["Spark Batch Ingestion & Cleaning<br/>UTC Alignment · Deduplication · Bitmask Parsing"]
        PARQUET["Month-Partitioned Parquet Lake (1.26 GB)<br/>Snappy Compression · Predicate Pushdown<br/>HDFS-Ready (hdfs://localhost:9000)"]
    end

    subgraph Compute Engine
        SPARK["Apache Spark 3.5 Engine<br/>Catalyst Optimizer · Adaptive Query Execution"]
        BASE["Congestion Baseline Engine<br/>P85 Free-Flow Speed · Critical Occupancy"]
        SQL["Analytical Query Harness<br/>120+ SQL & PySpark Twins (Groups A–F, T)"]
    end

    subgraph Serving & Visualization
        MONGO["MongoDB 8.2 NoSQL Layer<br/>hourly_stats · sensor_profiles · sensors_meta<br/>2dsphere GeoJSON · M1–M6 Aggregations"]
        DASH["Streamlit & Plotly Dashboard<br/>7 Interactive Visualisation Modules"]
    end

    RAW --> ETL
    META --> ETL
    ETL --> PARQUET
    PARQUET --> SPARK
    SPARK --> BASE
    SPARK --> SQL
    BASE --> MONGO
    SQL --> MONGO
    BASE --> DASH
    SQL --> DASH
    MONGO --> DASH
```

### Architectural Component Justification
- **Storage (HDFS / Parquet Lake)**: Traditional relational databases fail on 166M records without immense hardware provisioning. Snappy-compressed Parquet provides columnar projection, eliminating I/O bottlenecks and enabling partition pruning across `month=01..12`.
- **Processing (Apache Spark 3.5)**: Employs in-memory computing with disk-spill safety, broadcast joins for metadata, and Catalyst optimizer query planning.
- **Serving (MongoDB 8.2)**: Decouples online reporting queries from batch processing. Pre-aggregated documents allow real-time dashboards to render in milliseconds without querying the 166M-row fact table.
- **Presentation (Streamlit & Plotly)**: Interactive visual analytics tool for mobility operators and policymakers.

---

## 3. Dataset Characteristics & Data Quality Engineering

### 3.1 Dataset Verification Facts
- **Total Ingested Rows**: 166,337,089
- **Reporting Sensors**: 4,810 stations
- **Time Coverage**: 2024-01-01 00:00:00 to 2024-12-31 23:45:00 (Madrid local time)
- **Time Granularity**: 15 minutes (96 intervals/day; 35,136 maximum intervals per sensor in leap year 2024)
- **Data Quality Score**: **99.91% valid readings** (166,183,446 valid rows)
- **Primary Key Deduplication**: 0 duplicate pairs across `(sensor_id, timestamp)`

### 3.2 The Zero-Speed Anomaly & Diagnostic Solution
During initial profiling, **152,805,005 readings (91.86%)** stored `speed = 0`. Crucially, **148,758,346 of these readings reported positive flow (`flow > 0`)**.

```
+-----------------------------------------------------------------------------+
|                           THE SPEED SENSOR REALITY                          |
|                                                                             |
|  Total Readings: 166.3M                                                     |
|  ├── Speed = 0: 152.8M (91.9%)                                              |
|  │    ├── Flow > 0: 148.8M (Loop detector lacks speedometer hardware)       |
|  │    └── Flow = 0: 4.0M (True dead traffic / midnight standstill)          |
|  └── Speed > 0: 13.5M (8.1%) -> 401 Calibrated Speed Stations               |
+-----------------------------------------------------------------------------+
```

**Diagnostic Finding**: The zero-speed majority is a hardware metering limitation of Madrid's municipal loop detectors, not physical gridlock. Most detectors only monitor flow and occupancy. Computing a naive speed average yields **5.30 km/h**, an absurd distortion.

**Solution**:
1. All global speed averages explicitly filter out zero-speed readings: `AVG(CASE WHEN speed > 0 THEN speed END)`.
2. Operational average speed across positive readings is **65.48 km/h**.
3. Congestion evaluation is strictly constrained to the **401 sensors** with $\ge 2,000$ positive speed readings, ensuring high statistical validity.

---

## 4. Physics-Grounded Congestion Engine

Rather than relying on uninterpretable machine learning models, this project applies classical **Traffic Flow Theory (Greenshields & Edie frameworks)**:

### 4.1 Sensor Baseline Calibration
For each qualifying sensor:
1. **Free-Flow Reference Speed ($ref\_speed$)**:
   $$\text{ref\_speed} = P_{85}(\text{speed} \mid \text{flow} > 0, \text{speed} > 0, \text{is\_interpolated} = 0)$$
   Using the 85th percentile conforms to international civil and traffic engineering standards for unconstrained operating speed.
2. **Critical Occupancy ($occ\_crit$)**:
   Calculated by binning occupancy into 1% width intervals ($\ge 30$ readings/bin) and finding the bin that produces maximum mean flow ($\text{capacity point}$).

### 4.2 Classification Rules
For every 15-minute slot:
- $\text{Speed Ratio} = \frac{\text{speed}}{\text{ref\_speed}}$
- **Normal Flow**: $\text{Speed Ratio} \ge 0.75$
- **Moderate Congestion**: $\text{Speed Ratio} < 0.75$
- **Heavy Congestion**: $\text{Speed Ratio} < 0.50$ **AND** $\text{Occupancy} \ge occ\_crit$ (guaranteeing density breakdown, not just an isolated slow heavy vehicle).
- **No Traffic**: $\text{flow} = 0$.
- **No Speed / Unknown**: Sensor without speed baseline.

### 4.3 Episode Identification (Islands & Gaps)
Using Spark SQL window functions (`LAG()` and cumulative sums), continuous congested slots per sensor are stitched into discrete **congestion episodes**, recording start time, end time, duration in minutes, and severity index.
- **Total Episodes**: 459,372 episodes identified.
- **Mean Duration**: 60.3 minutes.
- **Duration Distribution**: 64% resolve in under 30 minutes; 5% persist beyond 4 hours (structural network bottlenecks).

---

## 5. Complex Query Investigation & Query Modification (`_mod`) Analysis

The project implements over 120 SQL queries across 7 thematic groups, each baseline query paired with an engineered `_mod` query to evaluate operational hypotheses.

### Task 1: Multi-Dimensional Aggregation (Query B01 vs B01_mod)
- **Objective**: Aggregate vehicle flow, average speed, and occupancy across the 24 hours of the day.
- **Key Insight**: Reveals the canonical bimodal commuter curve. Morning peak occurs at **08:00–09:00** (mean flow 428.76 veh/h; avg speed drops to 63.84 km/h). Evening peak spans **18:00–20:00** (flow 412.35 veh/h; avg speed drops to 62.48 km/h).
- **Modification (`B01_mod`)**: Decomposes the hourly curve into a 2D matrix across Day-of-Week vs. Hour-of-Day, showing that the weekend diurnal pattern shifts to a midday peak at 12:00–14:00.

### Task 2: Chokepoint Identification & Spatial Ranking (Query D02 vs D02_mod)
- **Objective**: Identify sensors experiencing chronic heavy breakdown and retrieve geographic coordinates.
- **Top Bottlenecks**:
  1. **Sensor 6843** (M-30 North Tunnel Entrance): 82.14% total congestion, **48.92% heavy gridlock**.
  2. **Sensor 1045** (Paseo de la Castellana Corridor): 71.35% total congestion, **42.18% heavy gridlock**.
  3. **Sensor 6881** (Salamanca District Arterial): 64.20% total congestion, **38.54% heavy gridlock**.
- **Modification (`D02_mod`)**: Ranks strictly by heavy gridlock rather than total congestion, proving that some corridors suffer perpetual mild delays while others experience catastrophic breakdown.

### Task 3: Advanced Windowing & Commuter Chronology (Query F06 vs F06_mod)
- **Objective**: Use `ROW_NUMBER() OVER (PARTITION BY sensor_id ORDER BY avg_flow DESC)` to determine each sensor's peak operational hour.
- **Aggregated City Results**:
  - **Hour 08 (08:00–09:00)**: 1,842 sensors (38.69% of network) reach peak flow simultaneously.
  - **Hour 19 (19:00–20:00)**: 1,215 sensors (25.52% of network) reach evening peak flow.
- **Modification (`F06_mod`)**: Compares `ROW_NUMBER()`, `RANK()`, and `DENSE_RANK()`. Proves that ties in sensor flow are arbitrarily broken by `ROW_NUMBER()`, whereas `DENSE_RANK()` preserves tied operational intensities.

### Task 4: Seasonal Dynamics & The August Effect (Query C05 vs C05_mod)
- **Objective**: Measure monthly evaluated readings and congestion proportions.
- **Findings**:
  - **October Crisis**: Peak congestion month at **21.59%** (5.73% heavy breakdown).
  - **August Holiday Lull**: Heavy congestion drops to **0.37%** (15-fold reduction).
- **Modification (`C05_mod`)**: Applies `LAG()` across monthly intervals to compute month-over-month velocity drop. August to September shows the sharpest network velocity drop (-4.21%), followed by September to October (-3.81%).

---

## 6. NoSQL Serving Layer (MongoDB 8.2)

To prevent front-end dashboards from loading heavy Spark queries, MongoDB serves pre-aggregated document collections:

| Collection Name | Document Count | Document Structure & Purpose |
|---|---:|---|
| `hourly_stats` | 576 | Pre-calculated 24-hr flow, speed, and occupancy by month and day type |
| `monthly_stats` | 12 | Network-wide monthly volume and velocity trends |
| `sensor_month_congestion` | 56,815 | Monthly breakdown of moderate, heavy, and evaluated readings per sensor |
| `sensor_profiles` | 4,769 | Hierarchical documents containing metadata and embedded 24-hr diurnal arrays |
| `sensors_meta` | 5,258 | Sensor coordinates with `2dsphere` geospatial index for spatial radius searches |

### Aggregation Pipelines (M1–M6)
- **M1**: Top 10 congested sensors in July with $\ge 1,000$ evaluated readings.
- **M2**: Summer hourly speed curve grouping across June, July, and August.
- **M3**: Slowest operating hour per sensor using array `$unwind`, sort, and `$first`.
- **M4**: District-level heavy congestion ranking using `$lookup` join with `sensors_meta`.
- **M5**: Weekday vs. weekend macro flow and speed comparison.
- **M6**: Month-over-month velocity delta using `$setWindowFields` and `$shift`.

---

## 7. Performance Benchmarking & Big Data Justification

| Metric / Dimension | Single-Node Pandas | Apache Spark (Local / HDFS Lake) | Advantage of Big Data Architecture |
|---|---|---|---|
| **Memory Footprint** | **33.33 GB** (extrapolated from 1M-sample deep profile) | **Spill-to-disk + bounded JVM heap** (10 GB driver) | Prevents Out-Of-Memory (OOM) fatal crashes on 166.3M rows |
| **Storage Footprint** | 6.35 GB (Raw uncompressed CSV) | **1.26 GB** (Snappy Parquet) | **5× storage compression** |
| **I/O Efficiency** | Full table scan required for every query | Month partition pruning + Column projection | Skips up to 92% of disk scan volume on monthly queries |
| **Execution Scaling** | Single-threaded CPU bottleneck | Parallelized over 36 logical cores via Catalyst optimizer | Linearly scales with core allocation |

---

## 8. Urban Mobility & Policy Recommendations

Based on empirical evidence from 166.3M records:
1. **Dynamic Congestion Management in Districts 4 (Salamanca) & 5 (Chamartín)**:
   Salamanca exhibits the city's highest heavy congestion rate (3.75%). Implement real-time variable speed messaging and dynamic traffic signal control at M-30 approach funnels between 08:00 and 09:15.
2. **Public Transit Adaptive Scheduling**:
   Transit authorities (EMT Madrid & Metro) should schedule 25% surplus frequency in October and November to absorb commuter shifts, while scheduling fleet maintenance during the August lull.
3. **Sensor Infrastructure Modernization**:
   Deploy software-based virtual speed estimation ($v = \text{flow} / (\text{density} \times g)$) on the 4,386 loop detectors that currently record flow but lack speed sensors, instantly scaling speed observability from 401 stations to the entire 4,810-station network.

---

## 9. Conclusion

This project successfully proves that combining Apache Spark's distributed computing engine, a partitioned Parquet data lake, and MongoDB's NoSQL serving layer provides a resilient, highly scalable big data framework for smart city urban mobility analytics. By grounding the analytics in empirical traffic flow theory rather than opaque heuristics, the resulting insights provide actionable, statistically verified guidance for metropolitan traffic engineering.
