"""inspect_01_files.py -- read-only directory/file inspection.

Streams headers and a few sample lines; never loads a whole file.  Handles
CSV/CSV.GZ/TSV/TXT/Parquet/JSON.  Usage:
    python scripts/inspect/inspect_01_files.py data/raw
"""
import csv
import gzip
import os
import sys


def human(n: float) -> str:
    for u in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} PB"


def peek(p: str, n: int = 5) -> None:
    low = p.lower()
    if low.endswith((".csv", ".csv.gz", ".txt", ".tsv", ".gz")):
        opener = gzip.open if low.endswith(".gz") else open
        with opener(p, "rt", errors="replace") as fh:
            head = [fh.readline() for _ in range(3)]
            try:
                print("    delimiter:", repr(csv.Sniffer().sniff("".join(head)).delimiter))
            except Exception:
                print("    delimiter: unknown")
            fh.seek(0)
            for i, line in enumerate(fh):
                print("   ", line.rstrip()[:300])
                if i >= n:
                    break
    elif low.endswith(".parquet"):
        import pyarrow.parquet as pq
        pf = pq.ParquetFile(p)
        print("    rows:", pf.metadata.num_rows, "row groups:", pf.metadata.num_row_groups)
        print("   ", pf.schema_arrow)
    elif low.endswith(".json"):
        with open(p, errors="replace") as fh:
            print("   ", fh.read(500))


def main(root: str) -> None:
    total = 0
    files = []
    for dp, _, fs in os.walk(root):
        for f in sorted(fs):
            p = os.path.join(dp, f)
            sz = os.path.getsize(p)
            total += sz
            files.append((p, sz))
            print(f"{human(sz):>10}  {os.path.relpath(p, root)}")
    print("TOTAL:", human(total), f"({len(files)} files)\n")
    for p, _ in files:
        print("\n==", os.path.relpath(p, root))
        try:
            peek(p)
        except Exception as e:  # noqa: BLE001
            print("    (could not peek:", e, ")")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/raw")
