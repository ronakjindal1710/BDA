# Data-Quality Report

- Raw 2024 rows: **166,337,089**
- Duplicates removed: **0**
- Clean rows: **166,337,089**
- Valid rows: **166,183,446** (99.9076%)
- read_error rows (E/S): **0**
- Any-interpolated rows: **10,054,444**
- Suspect speed=0 & flow>0 rows kept: **148,758,346**
- Null speed/flow/occupancy: 0/153643/153643

The valid view (`traffic_valid`) excludes read_error rows and impossible values;
interpolated rows remain valid but are excluded from the sensor baseline.
Rows are never deleted, so coverage and data loss are measurable.

| Month | Rows | Valid % | Interpolated | read_error |
|---:|---:|---:|---:|---:|
| 1 | 14,080,624 | 100.0 | 772,996 | 0 |
| 2 | 13,188,212 | 100.0 | 680,867 | 0 |
| 3 | 14,097,548 | 100.0 | 672,383 | 0 |
| 4 | 13,645,320 | 100.0 | 656,296 | 0 |
| 5 | 14,125,288 | 100.0 | 792,563 | 0 |
| 6 | 13,665,130 | 100.0 | 772,606 | 0 |
| 7 | 14,096,247 | 99.991 | 772,114 | 0 |
| 8 | 14,082,652 | 99.979 | 909,543 | 0 |
| 9 | 13,604,466 | 99.969 | 854,019 | 0 |
| 10 | 14,063,600 | 99.871 | 1,171,112 | 0 |
| 11 | 13,604,080 | 99.734 | 1,127,710 | 0 |
| 12 | 14,083,922 | 99.355 | 872,235 | 0 |
