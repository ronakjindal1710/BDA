# Validation Report

**19 passed, 1 failed**

| Test | Result | Detail |
|---|---|---|
| clean rows <= raw rows | PASS | 166337089 <= 166337089 |
| dates inside 2024 | PASS | 2024-01-01 00:00:00 .. 2024-12-31 23:45:00 |
| 12 months present | PASS |  |
| sensor count raw == clean | PASS | 4810 |
| sensor count clean == congestion | FAIL |  |
| no null keys | PASS |  |
| no duplicate (sensor, ts) | PASS |  |
| types (ts timestamp, metrics double) | PASS | timestamp, double |
| monthly counts sum to total | PASS | 166337089 |
| level counts sum to valid rows | PASS | 166183446 vs 166183446 |
| SQL == PySpark (B01 hourly) | PASS |  |
| heavy rule holds | PASS |  |
| moderate rule holds | PASS |  |
| no congestion when flow = 0 | PASS |  |
| normal only above moderate threshold | PASS |  |
| Mongo == Spark (M2 summer hourly speed) | PASS | 24 hours compared |
| dashboard == Spark (month 7 totals) | PASS | n=14095031, flow=4641301438 |
| E06 histogram bins sum to row count | PASS | 13445859 vs 13445859 |
| metadata join coverage reported | PASS | 4810/4810 sensors with coordinates |
| manual 10-per-level re-derivation | PASS | 30 rows, 0 mismatches |
