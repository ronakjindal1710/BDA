"""Storage-layer report for the executed local Parquet lake.

HDFS was not available on this Windows host (no WSL, no native Hadoop
distribution); the guide explicitly allows pointing the HDFS_* settings at
local file:/// folders and migrating later.  This script produces the same
evidence categories as `hdfs dfs -ls / -du / fsck` would: directory tree,
per-directory sizes, file counts, partition list and block-ish file sizes.
"""
import os
import sys

sys.path.append(".")
from config.settings import (BASE_STR, STORAGE, HDFS_URI, LAKE_LOCAL,  # noqa: E402
                             HDFS_CLEAN, HDFS_RAW24, HDFS_CONG, HDFS_RESULTS,
                             REPORTS)


def human(n):
    for u in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} PB"


def scan(root):
    rows = []
    total = files = 0
    for dp, dns, fs in os.walk(root):
        size = sum(os.path.getsize(os.path.join(dp, f)) for f in fs)
        total += size
        files += len(fs)
        rows.append((os.path.relpath(dp, root), len(fs), size))
    return rows, total, files


def main():
    out = []
    out.append("# Storage Report (executed local Parquet lake)\n")
    out.append(f"- STORAGE mode: `{STORAGE}`")
    out.append(f"- Root URI: `{HDFS_URI}`")
    out.append(f"- Local lake: `{LAKE_LOCAL}`")
    out.append("- HDFS templates: `config/hadoop/core-site.xml`, `hdfs-site.xml`")
    out.append("- HDFS scripts: `src/hdfs/setup_hdfs.sh`, `src/hdfs/hdfs_report.sh`\n")

    for label, uri in [("raw2024", HDFS_RAW24), ("clean", HDFS_CLEAN),
                       ("congestion", HDFS_CONG), ("results", HDFS_RESULTS)]:
        root = uri.replace("file:///", "").replace("/", os.sep)
        if os.name == "nt" and root.startswith(os.sep) and len(root) > 2 and root[2] == ":":
            root = root[1:]
        if not os.path.isdir(root):
            out.append(f"## {label}\n\n_missing: {root}_\n")
            continue
        rows, total, files = scan(root)
        out.append(f"## {label}\n")
        out.append(f"- path: `{root}`")
        out.append(f"- total: **{human(total)}** in **{files:,} files**\n")
        out.append("| subdirectory | files | size |")
        out.append("|---|---:|---:|")
        for rel, nf, size in sorted(rows, key=lambda r: -r[2])[:40]:
            if rel == ".":
                rel = "(root)"
            out.append(f"| {rel} | {nf:,} | {human(size)} |")
        out.append("")

    # Partition directory names, equivalent to `hdfs dfs -ls /gomo/clean`.
    clean_root = HDFS_CLEAN.replace("file:///", "").replace("/", os.sep)
    if os.name == "nt" and clean_root.startswith(os.sep) and len(clean_root) > 2 and clean_root[2] == ":":
        clean_root = clean_root[1:]
    if os.path.isdir(clean_root):
        parts = sorted(p for p in os.listdir(clean_root) if p.startswith("month="))
        out.append(f"## clean partitions ({len(parts)})\n")
        out.append(", ".join(parts))

    text = "\n".join(out) + "\n"
    os.makedirs(REPORTS, exist_ok=True)
    with open(os.path.join(REPORTS, "storage_report.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    print("written to reports/storage_report.md")


if __name__ == "__main__":
    main()
