# Congestion threshold decision record (T01–T03)

**Scope.** Descriptive, rule-based classification of GO-MO 2024 readings. No model is
fitted and no future congestion is predicted.

**Rule under test.** For each sensor with a baseline:

```
speed_ratio = speed / ref_speed          (ref_speed = P85 of positive, non-interpolated speeds with flow > 0)
heavy       : speed_ratio < T_HEAVY  AND occupancy >= occ_crit
moderate    : speed_ratio < T_MODERATE (and not heavy)
normal      : otherwise
```

**Starting hypotheses.** `T_MODERATE = 0.75`, `T_HEAVY = 0.50`, occupancy scale 0–100.

**Evidence base.** 12,364,928 evaluated readings at 401 sensors with ≥2,000 positive-speed,
non-interpolated readings. `reports/query_outputs/T01*.csv`, `T02*.csv`, `T03*.csv` and
`reports/figures/T01_ratio_histogram.png`, `T02_occupancy_corroboration.png`,
`T03_sensitivity.png`.

---

## Test 1 (T01): is there a valley or shoulder in the speed-ratio distribution?

| ratio bin | readings | cumulative % |
|---|---:|---:|
| 0.00–0.05 | 7,559 | 0.06 |
| 0.20–0.25 | 78,388 | 1.74 |
| 0.40–0.45 | 93,495 | 4.92 |
| 0.50–0.55 | 128,986 | 6.72 |
| 0.65–0.70 | 168,818 | 10.39 |
| 0.70–0.75 | 215,735 | 12.13 |
| 0.75–0.80 | 322,748 | 14.74 |
| 0.80–0.85 | 564,343 | 19.31 |
| 0.90–0.95 | 2,799,209 | 51.58 |
| 0.95–1.00 | 3,627,540 | 80.92 |
| 1.00–1.05 | 2,048,534 | 97.49 |

**Result: no valley, no bimodality.** Counts rise monotonically from the lowest ratios to
the 0.95–1.00 bin (29.3% of all evaluated readings) and fall steeply afterwards. The
distribution is a single free-flow peak with a long left tail; there is no local minimum at
0.75 or at 0.50 that could *locate* a threshold. Ratios above 1.0 exist by construction,
because `ref_speed` is the 85th percentile of the same distribution.

**Consequence.** T01 supports using a published, interpretable threshold, but it cannot
select one. It also refutes a "slowest x% of each sensor" shortcut: since a cut at the
0.95 bin would simply re-label the free-flow peak, any quantile-based rule would be circular.

## Test 2 (T02): does low speed ratio coincide with occupancy at/above the critical point?

| ratio band | readings | % at/above occ_crit | mean occupancy |
|---|---:|---:|---:|
| 0.0–0.1 | 35,998 | 18.4 | 13.67 |
| 0.2–0.3 | 162,991 | **43.3** | 17.62 |
| 0.3–0.4 | 197,221 | 38.2 | 13.66 |
| 0.4–0.5 | 204,038 | 31.6 | 10.83 |
| 0.5–0.6 | 264,224 | 22.0 | 7.20 |
| 0.7–0.8 | 538,483 | 14.1 | 6.85 |
| 0.9–1.0 | 6,426,749 | 1.2 | 5.21 |
| 1.0–1.1 | 2,282,851 | 0.7 | 2.71 |

**Result: clear corroboration.** Below ratio 0.5 the share of readings at or above the
sensor's capacity occupancy is 22–43%; above 0.9 it is ~1%. Low reported speed therefore
coincides with detector saturation, i.e. the left tail is congestion, not noise. Requiring
occupancy ≥ `occ_crit` for the **heavy** label is what separates "slow because saturated"
from "slow for other reasons" (roadworks, signal timing, a stuck detector).

## Test 3 (T03): is the classified share brittle to the exact threshold?

| candidate | % of evaluated readings below |
|---|---:|
| 0.40 | 4.02 |
| 0.50 | 5.67 |
| 0.60 | 7.81 |
| 0.70 | 10.39 |
| 0.75 | 12.13 |
| 0.80 | 14.74 |

**Result: smooth, no cliff.** Moving the threshold by 0.05 changes the classified share by
about 1.7–2.6 percentage points. The interpretation of the results is therefore not
sensitive to a small change of threshold, and any value in 0.70–0.80 would produce the
same qualitative conclusions (peaks, hotspots, month ordering).

---

## Decision

| Parameter | Value | Justification |
|---|---|---|
| `T_MODERATE` | **0.75** | Conventional "clearly below free flow" degradation level; T03 shows the share changes smoothly around it (10.4% at 0.70 → 14.7% at 0.80) and T01 cannot justify a sharper cut. |
| `T_HEAVY` | **0.50** | Half of the sensor's free-flow speed; below this band T02 shows the strongest occupancy corroboration (31–43% at/above `occ_crit`) and only 5.7% of readings qualify, which keeps "heavy" a minority, actionable label. |
| `occ_crit` | per-sensor, whole-percent bin of maximum mean flow (≥30 readings) | Makes "heavy" require saturation evidence rather than speed alone. |

The thresholds live in `config/settings.py` (`T_MODERATE`, `T_HEAVY`) and every downstream
label, query and dashboard reads them from there.

## Executed consequence

`reports/congestion_summary.json` (produced by `src/spark_apps/congestion_report.py`):

- 166,183,446 labelled valid rows; **13,375,594 (8.05%) evaluable** at the 401 baseline
  sensors; 148,820,817 `unknown` (sensors with no positive-speed baseline) and 7,794
  `no_speed` readings.
- normal 11,530,422 · moderate 1,529,428 (0.92% of valid rows) · heavy 315,744 (0.19%).
- 459,372 episodes; the median episode lasts one 15-minute slot, the p99 lasts about a day,
  and a small number of detectors report walking pace for months (see
  `reports/stuck_sensors.md`), which is a detector diagnostic rather than a traffic jam.

## Limitations carried forward

1. Only 401 of 4,769 reporting sensors have enough positive-speed readings for a baseline;
   congestion statistics describe that subset, not the whole network.
2. The rule is descriptive. A reading at or below the threshold is *classified* as congested;
   no causal claim, prediction or forecast is made.
3. Per-sensor `ref_speed` protects against comparing a 30 km/h street with a 100 km/h
   motorway, but a sensor whose speed calibration drifts changes its own baseline.
4. Long episodes caused by stuck detectors are reported, not silently removed.
