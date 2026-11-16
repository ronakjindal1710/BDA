"""run_query.py -- execute SQL files, save CSV outputs and timings.

Usage:
    python src/spark_apps/run_query.py queries/sql/A01.sql queries/sql/B01.sql
    ROWS=5000 python src/spark_apps/run_query.py queries/sql/*.sql

Each output is written to reports/query_outputs/<ID>.csv and its wall-clock
runtime is appended to reports/query_outputs/timings.csv.  Nothing is
pre-filled: these CSVs are the actual execution evidence.
"""
import glob
import os
import pathlib
import sys
import time

sys.path.append(".")
from config.settings import QUERY_OUTPUTS  # noqa: E402
from src.common import get_spark  # noqa: E402
from src.spark_apps.views import load_views  # noqa: E402


def main(args: list[str]) -> None:
    rows_cap = int(os.environ.get("ROWS", "5000"))
    files = []
    for a in args:
        expanded = sorted(glob.glob(a))
        files.extend(expanded or [a])
    spark = get_spark("queries")
    load_views(spark)
    os.makedirs(QUERY_OUTPUTS, exist_ok=True)
    timings = os.path.join(QUERY_OUTPUTS, "timings.csv")
    if not os.path.exists(timings):
        with open(timings, "w", encoding="utf-8") as fh:
            fh.write("query,seconds,rows\n")

    failures = []
    for f in files:
        name = pathlib.Path(f).stem
        sql = open(f, encoding="utf-8").read().strip().rstrip(";")
        t0 = time.perf_counter()
        try:
            df = spark.sql(sql)
            pdf = df.limit(rows_cap).toPandas()
            dt = time.perf_counter() - t0
            pdf.to_csv(os.path.join(QUERY_OUTPUTS, f"{name}.csv"), index=False)
            with open(timings, "a", encoding="utf-8") as fh:
                fh.write(f"{name},{dt:.3f},{len(pdf)}\n")
            print(f"\n=== {name} ({dt:.2f}s, {len(pdf)} rows) ===", flush=True)
            print(pdf.head(30).to_string(index=False), flush=True)
        except Exception as e:  # noqa: BLE001
            dt = time.perf_counter() - t0
            failures.append((name, str(e)))
            print(f"\n!!! {name} FAILED after {dt:.2f}s: {type(e).__name__}: {e}", flush=True)
            with open(os.path.join(QUERY_OUTPUTS, "errors.log"), "a", encoding="utf-8") as fh:
                fh.write(f"{name}\t{type(e).__name__}\t{e}\n")
    print(f"\nDone. {len(files) - len(failures)}/{len(files)} queries succeeded.")
    if failures:
        print("Failures:", [x[0] for x in failures])
    spark.stop()


if __name__ == "__main__":
    main(sys.argv[1:])
