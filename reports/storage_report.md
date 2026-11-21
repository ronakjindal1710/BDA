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
- total: **1.3 GB** in **74 files**

| subdirectory | files | size |
|---|---:|---:|
| month=5 | 6 | 110.8 MB |
| month=1 | 6 | 110.1 MB |
| month=7 | 6 | 109.7 MB |
| month=3 | 6 | 109.6 MB |
| month=10 | 6 | 108.9 MB |
| month=12 | 6 | 107.4 MB |
| month=8 | 6 | 107.0 MB |
| month=11 | 6 | 106.4 MB |
| month=6 | 6 | 106.0 MB |
| month=9 | 6 | 105.2 MB |
| month=4 | 6 | 105.2 MB |
| month=2 | 6 | 103.0 MB |
| (root) | 2 | 8.0 B |

## congestion

- path: `/Users/ishanthg/Desktop/bda/BDA/data/lake/congestion`
- total: **1.1 GB** in **74 files**

| subdirectory | files | size |
|---|---:|---:|
| month=1 | 6 | 99.3 MB |
| month=3 | 6 | 99.2 MB |
| month=7 | 6 | 99.0 MB |
| month=5 | 6 | 98.9 MB |
| month=10 | 6 | 97.6 MB |
| month=12 | 6 | 97.4 MB |
| month=8 | 6 | 97.1 MB |
| month=6 | 6 | 94.9 MB |
| month=4 | 6 | 94.9 MB |
| month=9 | 6 | 94.7 MB |
| month=11 | 6 | 94.2 MB |
| month=2 | 6 | 92.1 MB |
| (root) | 2 | 8.0 B |

## results

- path: `/Users/ishanthg/Desktop/bda/BDA/data/lake/results`
- total: **5.7 MB** in **38 files**

| subdirectory | files | size |
|---|---:|---:|
| episodes | 34 | 5.7 MB |
| sensor_baseline | 4 | 11.9 KB |
| (root) | 0 | 0.0 B |

## clean partitions (12)

month=1, month=10, month=11, month=12, month=2, month=3, month=4, month=5, month=6, month=7, month=8, month=9
