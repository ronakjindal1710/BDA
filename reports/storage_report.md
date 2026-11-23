# Storage Report (executed local Parquet lake)

- STORAGE mode: `local`
- Root URI: `hdfs://localhost:9000`
- Local lake: `/Users/ishanthg/Desktop/bda/BDA/data/lake`
- HDFS templates: `config/hadoop/core-site.xml`, `hdfs-site.xml`
- HDFS scripts: `src/hdfs/setup_hdfs.sh`, `src/hdfs/hdfs_report.sh`

## raw2024

- path: `/Users/ishanthg/Desktop/bda/BDA/data/lake/raw2024`
- total: **1.3 GB** in **98 files**

| subdirectory | files | size |
|---|---:|---:|
| (root) | 98 | 1.3 GB |

## clean

- path: `/Users/ishanthg/Desktop/bda/BDA/data/lake/clean`
- total: **1.4 GB** in **74 files**

| subdirectory | files | size |
|---|---:|---:|
| month=7 | 6 | 126.2 MB |
| month=1 | 6 | 125.3 MB |
| month=6 | 6 | 124.8 MB |
| month=3 | 6 | 122.0 MB |
| month=5 | 6 | 120.4 MB |
| month=12 | 6 | 119.9 MB |
| month=10 | 6 | 119.6 MB |
| month=8 | 6 | 119.1 MB |
| month=11 | 6 | 118.4 MB |
| month=4 | 6 | 117.6 MB |
| month=9 | 6 | 117.1 MB |
| month=2 | 6 | 115.4 MB |
| (root) | 2 | 8.0 B |

## congestion

- path: `/Users/ishanthg/Desktop/bda/BDA/data/lake/congestion`
- total: **1.2 GB** in **74 files**

| subdirectory | files | size |
|---|---:|---:|
| month=7 | 6 | 101.9 MB |
| month=1 | 6 | 101.9 MB |
| month=3 | 6 | 101.6 MB |
| month=5 | 6 | 101.1 MB |
| month=8 | 6 | 100.7 MB |
| month=12 | 6 | 100.3 MB |
| month=10 | 6 | 100.0 MB |
| month=6 | 6 | 99.8 MB |
| month=4 | 6 | 98.2 MB |
| month=9 | 6 | 97.8 MB |
| month=11 | 6 | 96.7 MB |
| month=2 | 6 | 94.8 MB |
| (root) | 2 | 8.0 B |

## results

- path: `/Users/ishanthg/Desktop/bda/BDA/data/lake/results`
- total: **6.5 MB** in **70 files**

| subdirectory | files | size |
|---|---:|---:|
| episodes | 66 | 6.5 MB |
| sensor_baseline | 4 | 11.9 KB |
| (root) | 0 | 0.0 B |

## clean partitions (12)

month=1, month=10, month=11, month=12, month=2, month=3, month=4, month=5, month=6, month=7, month=8, month=9
