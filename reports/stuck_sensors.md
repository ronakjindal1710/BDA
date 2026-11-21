# Stuck-speed detector diagnostic

- Sensor-months with median positive speed <= 5.0 km/h (500+ readings): **12** across **6** sensors.
- Sensors with at least 3 consecutive such months: **1**.

These detectors report a near-constant walking-pace speed for months.  The
readings are real records and are kept, but they generate very long
congestion episodes and rank at the top of the hotspot lists.  The report
therefore interprets hotspot rankings as detector diagnostics as well as
traffic evidence, and uses episode-duration percentiles rather than the
maximum.

| sensor | consecutive months | from | to |
|---|---:|---:|---:|
| 7119 | 3 | 10 | 12 |
