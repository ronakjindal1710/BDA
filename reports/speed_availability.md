# Speed availability diagnostic

- Sensors in the clean layer: **4,769**
- Sensors that never report a positive speed: **4,366**
- Sensors reporting at least one positive speed: **403**
- Valid rows at speed-reporting sensors: **14,149,595**
- Positive-speed rows there: **13,496,832**
- speed=0 with flow>0 rows there: **7,794** (0.055%)
- Per-sensor zero-speed share p10/p50/p90: [0.0, 0.0, 0.00025614754098360657]

| bucket | sensors |
|---|---:|
| 0% | 248 |
| 0-1% | 153 |
| 1-5% | 1 |
| 5-20% | 1 |

## Decision
Readings with speed <= 0 while flow > 0 are treated as **no_speed** in the
congestion layer rather than as stopped traffic, because zero is also the
encoding used by the majority of sensors that never report speed. They stay
in the valid tables and are excluded only from the speed-based classification.
The baseline and T01-T03 already use positive speeds only.
