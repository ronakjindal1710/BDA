"""Measure the memory cost of a Pandas DataFrame on the GO-MO CSV (guide 21.1).

Reads 1,000,000 rows (not the whole file), measures deep memory usage and
extrapolates to the real 166,337,089 rows.  The result is labelled an estimate.
"""
import os
import sys

import pandas as pd

sys.path.append(".")
from config.settings import RAW_TRAFFIC_PATH, REPORTS  # noqa: E402

TOTAL_ROWS = 166_337_089
N = 1_000_000


def main():
    df = pd.read_csv(RAW_TRAFFIC_PATH, nrows=N, dtype={
        "sensor_id": "int64", "traffic_intensity": "int64",
        "sensor_occupancy": "int64", "avg_speed": "int64",
        "read_error": "string", "is_interpolated": "string"})
    mem = int(df.memory_usage(deep=True).sum())
    est = mem * TOTAL_ROWS / N
    per_row = mem / N
    text = (
        "# Pandas memory estimate (extrapolated)\n\n"
        f"- Rows measured: {N:,}\n"
        f"- Deep memory of the sample: {mem / 1e6:.2f} MB\n"
        f"- Bytes per row: {per_row:.1f}\n"
        f"- Extrapolated for {TOTAL_ROWS:,} rows: **{est / 1e9:.2f} GB**\n\n"
        "This is an estimate: the 1M-row sample is read with compact dtypes and "
        "average string lengths may differ from the full file.  It shows why the "
        "full 2024 table is processed in Spark and only aggregates reach Pandas.\n"
    )
    with open(os.path.join(REPORTS, "pandas_memory.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
