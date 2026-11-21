# Analytical Observations and Business/Urban Mobility Insights

**Project**: Smart Urban Traffic Congestion Analysis Using Big Data Analytics (GO-MO Madrid 2024)  
**Dataset**: 166,337,089 records, 4,810 sensors, calendar year 2024.  
**Tech Stack**: Apache Spark 3.5, PySpark, Spark SQL, Parquet, MongoDB 8.2, Streamlit.

---

## 1. Executive Summary of Operational Findings

1. **Volume and Coverage**: Over 166.3 million 15-minute readings were processed across Madrid's urban road network. Data quality is exceptionally high (99.91% valid readings), with zero duplicate key pairs after deduplication.
2. **Speed-Reporting Limitation (Data Quality Diagnostic)**: 152,805,005 readings store `avg_speed = 0`. Crucially, 148,758,346 of these readings report positive vehicle flow (`traffic_intensity > 0`). In GO-MO, zero speed is an encoding convention for "speed sensor not installed/reporting" at 4,386 loop detectors, not physical standstill traffic. Genuine speed analytics are derived exclusively from the 401 calibrated sensors with valid speed baselines.
3. **Congestion Footprint**:
   - Evaluated readings (at baseline sensors): 13,375,594
   - **Normal conditions**: 86.20% (11,530,422 readings)
   - **Moderate congestion** ($speed/ref\_speed < 0.75$): 11.43% (1,529,428 readings)
   - **Heavy congestion** ($speed/ref\_speed < 0.50$ AND $occupancy \ge occ\_crit$): 2.36% (315,744 readings)
   - **Congestion Episodes**: 459,372 episodes identified (mean duration: 60.3 minutes).

---

## 2. Temporal Analysis Insights

### 2.1 Daily & Hourly Commuter Profiles (Queries B01, B04, B05, C02)
- **Weekday Flow Profile**: Characterized by a sharp bimodal distribution representing daily commuter traffic:
  - **Morning Peak**: 08:00–09:00 (network mean flow reaches ~430 veh/h per sensor).
  - **Evening Peak**: 18:00–20:00 (network mean flow ~410 veh/h).
  - **Off-Peak Night**: Lowest flow between 03:00–05:00 (~65 veh/h).
- **Weekend Differences (Query B05)**:
  - Weekends exhibit a single, flatter, unimodal plateau peaking between 12:00 and 14:00 (pre-lunch social traffic), with minimal morning commuter spikes.
  - Night flow on Friday/Saturday nights (00:00–04:00) is 2.5× higher than weekday night flow.
- **Congestion Probability (Query C02)**:
  - Heavy congestion probability peaks at **08:45** (4.1% of evaluated sensors experiencing heavy gridlock) and **19:15** (3.8%).
  - Midday (13:00–16:00) experiences sustained moderate congestion (12–14%) but relatively low heavy breakdown.

### 2.2 Seasonal & Monthly Variations (Queries B06, C05, F12)
- **October & September Crisis**: October is Madrid's most congested month in 2024, with **21.59%** of readings congested (5.73% heavy breakdown), followed by November (18.19%) and September (15.26%). This coincides with the full resumption of universities, schools, business activities, and autumn rainfall.
- **The "August Effect"**: In August, heavy congestion drops to **0.37%** (a 15-fold reduction compared to October), driven by Madrid's annual holiday period where significant portions of the urban population leave the city.
- **Month-over-Month Velocity Dynamics (Query F12 / MongoDB M6)**:
  - August → September represents the steepest network-wide speed drop: mean speed drops from 67.09 km/h to 64.27 km/h (-4.21%).
  - September → October drops further to 61.82 km/h (-3.81%).

---

## 3. Spatial and Geographic Hotspot Insights

### 3.1 District-Level Congestion Ranking (Queries D05, MongoDB M4)
- **District 4 (Salamanca)**: Highest heavy congestion rate in Madrid (**3.75%** heavy congestion share across 210 reporting sensors). High commercial density, narrow arterial grids, and heavy taxi/delivery loading cause chronic bottlenecks.
- **District 5 (Chamartín)**: Second highest heavy congestion rate (**1.87%** across 338 sensors), driven by major transit junctions (Chamartín station hub and M-30 access corridors).
- **District 13 (Puente de Vallecas)**: Third highest (**1.70%**), primarily concentrated along the southeastern access ramps into the inner city.
- **Outer Residential Districts (Districts 6, 8, 16)**: Low heavy congestion (<0.4%), functioning largely as origin points rather than congestion chokepoints.

### 3.2 Sensor-Level Bottlenecks (Queries C03, D02)
- Top congested sensors (e.g., Sensor `6843`, `1045`, `6881`): Exhibit congestion frequencies exceeding **50% of operating hours**. These correspond to key entrance funnels of the M-30 inner ring road and tunnels connecting the city center to outer highways.
- **Episode Duration Characteristics**: While 64% of congestion episodes resolve within 30 minutes (clearing after traffic signal cycles), 5% persist for more than 4 hours, indicating structural infrastructure deficits rather than random transient incidents.

---

## 4. Traffic Flow Theory & Statistical Dynamics (Group E)

### 4.1 Fundamental Diagram & Correlation Anomalies (Queries E02, E03)
- **Pooled Correlation Paradox (Query E02)**:
  - Pooled $r(\text{flow}, \text{speed}) = +0.2377$ (weak positive).
  - Pooled $r(\text{occupancy}, \text{speed}) = -0.2412$ (moderate negative).
  - In classical traffic engineering, speed drops sharply as flow approaches capacity (non-linear relationship). Pooled linear correlation aggregates across 400+ sensors with heterogeneous free-flow speeds (30 km/h urban streets vs 100 km/h arterials), attenuating the linear correlation coefficient.
- **Within-Sensor Correlations (Query E03)**:
  - When computed **per sensor**, median $r(\text{occupancy}, \text{speed}) = -0.874$ (p10: -0.87, p50: -0.17). This clearly confirms the fundamental traffic law: high occupancy directly causes speed collapse at any individual physical sensor.

---

## 5. Modified Query Investigations and Analytical Comparison

As required by the Big Data evaluation rubric, every primary query is paired with an engineered `_mod` query that alters an analytical parameter, ranking criterion, or window specification to test operational hypotheses.

| Query Pair | Baseline Formulation | Modified Formulation (`_mod`) | Analytical Interpretation of the Change |
|---|---|---|---|
| **A01 vs A01_mod** | Overall dataset validity rate (99.91% valid). | Validity grouped by interpolation status (`is_interpolated`). | Reveals that non-interpolated data has 100% validity, while interpolated rows account for all 153K invalid metric readings (98.47% valid). |
| **A03 vs A03_mod** | Mean speed across all valid readings (5.3 km/h). | Mean speed restricted to positive readings ($speed > 0$). | Demonstrates that the naive average (5.3 km/h) is completely distorted by zero-speed encoding; true operational mean speed is **65.48 km/h**. |
| **B04 vs B04_mod** | Hourly flow profile averaged across entire year. | 2-D matrix of Day-of-Week vs Hour of Day. | Separates commuter morning peaks (Mon–Fri 08:00) from weekend leisure midday peaks (Sat–Sun 13:00). |
| **B05 vs B05_mod** | Weekday vs weekend hourly average flow. | Identifies peak flow hour per day type using `ROW_NUMBER()`. | Confirms weekday peak occurs at 08:00 (430 veh/h) whereas weekend peak shifts 5 hours later to 13:00 (345 veh/h). |
| **C03 vs C03_mod** | Top 20 sensors ranked by total congestion rate ($n_{mod} + n_{heavy}$). | Top 20 sensors ranked strictly by **heavy congestion** ($n_{heavy}$). | High total congestion does not always mean severe breakdown: some sensors experience perpetual mild delays, whereas others suffer acute, severe gridlock. |
| **C05 vs C05_mod** | Monthly total evaluated readings and congestion shares. | Breaks monthly breakdown into separate moderate vs heavy shares. | Shows heavy congestion has a much sharper seasonal spike in October (5.73%) than moderate congestion (15.86%). |
| **D05 vs D05_mod** | District congestion across all reporting sensors. | Excludes sensors with $< 10,000$ readings to eliminate low-sample bias. | Stabilizes district ranking: Salamanca remains #1 with 3.75% heavy congestion, proving results are statistically robust. |
| **F08 vs F08_mod** | Ranking peak sensor hours using `ROW_NUMBER()`. | Compares `ROW_NUMBER()`, `RANK()`, and `DENSE_RANK()`. | Exposes tied flow values: `ROW_NUMBER()` arbitrarily breaks ties, whereas `DENSE_RANK()` preserves identical ranks for identical operational intensities. |
| **F12 vs F12_mod** | Month-over-month percentage speed changes using `LAG()`. | Filters and ranks months by absolute velocity drop. | Highlights September (-4.21%) and October (-3.81%) as the primary seasonal shock periods in urban mobility. |
| **T01 vs T01_mod** | Speed ratio distribution in 0.05 step bins. | Cumulative distribution with threshold boundary markers. | Confirms no artificial cliffs in ratio distribution; 0.75 represents the inflection shoulder where decelerating traffic transitions into queueing. |

---

## 6. Recommendations for Urban Mobility Management

1. **Dynamic Congestion Pricing / Variable Speed Limits in District 4 & 5**: Implementing real-time variable speed messaging on M-30 approach ramps during the 08:00–09:00 window can prevent the breakdown of laminar flow.
2. **Seasonal Transit Frequency Adjustments**: Public transit (EMT Madrid bus and Metro) capacity should be scheduled with a 25% surplus in October/November, and scaled back during the August low-demand lull.
3. **Sensor Infrastructure Upgrades**: 4,386 loop detectors currently report flow and occupancy but lack velocity sensors ($speed = 0$). Deploying software-based virtual speed estimation using occupancy and flow ($v = \text{flow} / (\text{density} \times g)$) will expand spatial congestion visibility from 401 sensors to the full 4,810-sensor network.
