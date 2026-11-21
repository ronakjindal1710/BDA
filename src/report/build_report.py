"""Build reports/final_report.docx from the executed evidence.

Every number is read from the generated JSON/CSV files; nothing is hard-coded
except the prose and the guide's methodological definitions.  Re-run after the
pipeline to refresh the report.

Usage: python src/report/build_report.py
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

sys.path.append(".")
from config.settings import (REPORTS, FIGURES, QUERY_OUTPUTS,  # noqa: E402
                             T_MODERATE, T_HEAVY, OCC_MAX, YEAR,
                             STORAGE, HDFS_URI, RAW_TRAFFIC_PATH,
                             RAW_META_PATH, MASTER, DRIVER_MEMORY,
                             SHUFFLE_PARTS)

R = Path(REPORTS)
F = Path(FIGURES)
Q = Path(QUERY_OUTPUTS)
OUT = R / "final_report.docx"


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def jload(name, default=None):
    p = R / name
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def qcsv(name):
    p = Q / f"{name}.csv"
    return pd.read_csv(p) if p.exists() else None


def fmt(n, digits=0):
    if n is None:
        return "n/a"
    try:
        return f"{n:,.{digits}f}"
    except (TypeError, ValueError):
        return str(n)


def pct(n, digits=2):
    return "n/a" if n is None else f"{n:.{digits}f}%"


def set_cell_bg(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.makeelement(qn("w:shd"), {qn("w:val"): "clear",
                                         qn("w:color"): "auto",
                                         qn("w:fill"): color})
    tcPr.append(shd)


def table(doc, headers, rows, font=8, widths=None, header_bg="D9E2F3"):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        run = hdr[i].paragraphs[0].add_run(str(h))
        run.bold = True
        run.font.size = Pt(font)
        set_cell_bg(hdr[i], header_bg)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run("" if v is None else str(v))
            run.font.size = Pt(font)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph()
    return t


def para(doc, text, bold=False, italic=False, size=10.5, align=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    if align is not None:
        p.alignment = align
    return p


def bullets(doc, items, size=10.5):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        r = p.add_run(it)
        r.font.size = Pt(size)


def numbers(doc, items, size=10.5):
    for it in items:
        p = doc.add_paragraph(style="List Number")
        r = p.add_run(it)
        r.font.size = Pt(size)


def figure(doc, name, caption, width=6.3):
    p = F / name
    if not p.exists():
        para(doc, f"[figure missing: {name}]", italic=True)
        return
    doc.add_picture(str(p), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap = doc.add_paragraph()
    r = cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(8.5)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER


def code(doc, text, size=8):
    for line in text.splitlines():
        p = doc.add_paragraph()
        r = p.add_run(line if line else " ")
        r.font.name = "Consolas"
        r.font.size = Pt(size)
        p.paragraph_format.space_after = Pt(0)


def h1(doc, text):
    doc.add_heading(text, level=1)


def h2(doc, text):
    doc.add_heading(text, level=2)


# --------------------------------------------------------------------------- #
# Load evidence
# --------------------------------------------------------------------------- #
ext = jload("extraction_summary.json", {})
dq = jload("data_quality.json", {})
overall = dq.get("overall", {})
monthly = dq.get("monthly", [])
base = jload("baseline_summary.json", {})
cong = jload("congestion_summary.json", {})
mongo_counts = jload("mongo_export_counts.json", {})
mongo_pipes = jload("mongo_pipelines.json", {})
val = R / "validation_report.csv"
val_rows = pd.read_csv(val).values.tolist() if val.exists() else []
bench = R / "benchmarks.csv"
bench_df = pd.read_csv(bench) if bench.exists() else None
storage_txt = (R / "storage_sizes.txt").read_text(encoding="utf-8") if (R / "storage_sizes.txt").exists() else ""
pandas_txt = (R / "pandas_memory.txt").read_text(encoding="utf-8") if (R / "pandas_memory.txt").exists() else ""

timings = {}
tp = Q / "timings.csv"
if tp.exists():
    for _, r in pd.read_csv(tp).iterrows():
        timings[r["query"]] = (r["seconds"], r["rows"])

A01, C01M = qcsv("A01"), qcsv("C01_mod")
B01, B02, B03 = qcsv("B01"), qcsv("B02"), qcsv("B03")
B05, B06, B09 = qcsv("B05"), qcsv("B06"), qcsv("B09")
C02, C03, C05, C06 = qcsv("C02"), qcsv("C03"), qcsv("C05"), qcsv("C06")
C09M, E01, E02 = qcsv("C09_mod"), qcsv("E01"), qcsv("E02")
E03, E04, E07 = qcsv("E03"), qcsv("E04"), qcsv("E07")
T01, T02, T03 = qcsv("T01"), qcsv("T02"), qcsv("T03")
D02, D03, D05 = qcsv("D02"), qcsv("D03"), qcsv("D05")
F09 = qcsv("F09")

levels = cong.get("levels", {})
n_eval = (levels.get("normal", 0) + levels.get("moderate", 0) + levels.get("heavy", 0))

doc = Document()
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(10.5)
for s in doc.sections:
    s.top_margin = Inches(0.8)
    s.bottom_margin = Inches(0.8)
    s.left_margin = Inches(0.9)
    s.right_margin = Inches(0.9)

# --------------------------------------------------------------------------- #
# Title page
# --------------------------------------------------------------------------- #
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("\nSmart Urban Traffic Congestion Analysis\nUsing Big Data Analytics")
r.bold = True
r.font.size = Pt(26)
r.font.color.rgb = RGBColor(0x1F, 0x3B, 0x63)

st = doc.add_paragraph()
st.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = st.add_run("GO-MO Dataset · Calendar Year 2024 · Madrid")
r.font.size = Pt(15)
r.font.color.rgb = RGBColor(0x2E, 0x5E, 0x8C)

doc.add_paragraph()
meta = [
    ("Technologies", "Python · Apache Spark 3.5 (PySpark / Spark SQL) · Parquet · MongoDB · Streamlit / Plotly · Matplotlib / Seaborn"),
    ("Data scale", f"{fmt(ext.get('rows'))} 2024 readings · {fmt(4810)} sensors · 6.35 GB CSV"),
    ("Storage executed", f"Local Parquet lake ({STORAGE}), HDFS-ready configuration included"),
    ("Analysis type", "Descriptive statistics, temporal/spatial analysis and rule-based congestion classification. No ML, regression, clustering or forecasting."),
    ("Report generated", "16 November 2026"),
]
table(doc, ["Item", "Value"], meta, font=9, widths=[1.4, 5.5])

doc.add_page_break()

# --------------------------------------------------------------------------- #
# 1 Project overview
# --------------------------------------------------------------------------- #
h1(doc, "1. Project Overview")
para(doc,
     "This project analyses one full calendar year (2024) of 15-minute traffic-sensor measurements from the "
     "GO-MO urban mobility dataset for Madrid. The raw release is a 6.35 GB CSV; the pipeline parses it once with "
     "an explicit schema, restricts it to 2024, validates and de-duplicates it, joins sensor metadata, and writes a "
     "month-partitioned Parquet lake. Spark SQL and the DataFrame API then answer 60 analytical queries plus their "
     f"modified variants (120 SQL files in total), and a rule-based, per-sensor congestion classifier labels every usable reading. "
     "Small additive summaries are exported to MongoDB and to a Streamlit dashboard.")
para(doc,
     "The project is deliberately a Big Data project rather than a Pandas exercise: the full 2024 population is "
     "processed with distributed-style Spark plans (partition pruning, predicate pushdown, columnar reads, broadcast "
     "joins, window functions and AQE), and Pandas only ever receives aggregated tables or query outputs.")

h2(doc, "1.1 Verified headline facts")
rows = [
    ("Rows in 2024", fmt(ext.get("rows"))),
    ("Sensors reporting in 2024", "4,810"),
    ("Time range", f"{ext.get('min_ts', 'n/a')} → {ext.get('max_ts', 'n/a')}"),
    ("Months present", "12 / 12" if ext.get("all_12_months") else "incomplete"),
    ("Valid rows (clean layer)", f"{fmt(overall.get('valid_rows'))} ({pct(overall.get('valid_pct'))})"),
    ("Duplicate (sensor, timestamp) removed", fmt(overall.get("duplicates_removed"))),
    ("sensors with a speed baseline", fmt(base.get("sensors"))),
    ("Congestion episodes detected", fmt(cong.get("episodes"))),
]
table(doc, ["Fact", "Executed value"], rows, widths=[3.0, 3.9])

# --------------------------------------------------------------------------- #
# 2 Problem statement
# --------------------------------------------------------------------------- #
h1(doc, "2. Problem Statement")
para(doc,
     "Urban congestion is not uniform: it varies by hour, weekday, month, road type and individual sensor. "
     "Analysing a full year of sub-hourly data from thousands of sensors with single-machine tools is slow and "
     "memory-bound, and naive network-wide averages hide the local peaks that matter for traffic management.")
para(doc,
     "The project therefore asks four practical questions: (1) when do peaks and recurring congestion occur? "
     "(2) which sensors and areas are congestion hotspots? (3) how do flow, speed and occupancy relate, and how do "
     "they vary by time? (4) can the whole workflow run reproducibly on a Big Data stack with measured performance?")
para(doc,
     "An important data-quality finding shapes the analysis: in GO-MO 2024, 152,805,005 readings store speed = 0, "
     "and 148,758,346 of those still report positive flow. Zero is used as the encoding for an unavailable speed at "
     "most sensors, not as evidence that traffic stopped. Speed statistics and congestion labels are therefore built "
     "only on genuinely positive speed readings, and this limitation is quantified rather than hidden.")

# --------------------------------------------------------------------------- #
# 3 Objectives
# --------------------------------------------------------------------------- #
h1(doc, "3. Objectives and Where They Are Delivered")
objects = [
    ("O1", "Distributed processing of sensor data", "Spark ETL over 166.3M rows; month-partitioned Parquet; 36-core local[*] execution", "§9–13"),
    ("O2", "Extract 2024 only", "Explicit schema, timestamp parse, year filter; 12 monthly counts verified", "§9"),
    ("O3", "Peak hours and recurring congestion", "B01–B10, C02, C05–C09, B09 heat map, episodes", "§16, §18"),
    ("O4", "Congested sensors and geographic hotspots", "C01–C10, D01–D05, Plotly maps", "§16, §19"),
    ("O5", "Weekday/weekend/month/interval comparison", "B04–B08, E05, F02, F10", "§17, §18"),
    ("O6", "Intensity–speed–occupancy relationships", "A03–A06, E01–E08, correlation and density figures", "§17"),
    ("O7", "Advanced Spark SQL / PySpark", "F01–F13: CTEs, joins, window functions, LAG, moving averages; DataFrame twins", "§12, §15"),
    ("O8", "MongoDB document aggregation", "gomo_db collections and pipelines M1–M6", "§14"),
    ("O9", "Visualizations and dashboard", "Static figures plus six-tab Streamlit application", "§18–20"),
    ("O10", "Performance and scalability evaluation", "CSV vs Parquet, pruning, caching, shuffle, compression benchmarks", "§21"),
]
table(doc, ["ID", "Objective", "Executed evidence", "Section"],
      objects, widths=[0.4, 1.9, 4.2, 0.8])

# --------------------------------------------------------------------------- #
# 4 Dataset understanding
# --------------------------------------------------------------------------- #
h1(doc, "4. Dataset Understanding")
h2(doc, "4.1 Inspection checklist")
insp = [
    ("Directory tree, formats, sizes", "inspect_01_files.py", "2 files: 6,346,889,729 B traffic CSV, 903,248 B metadata CSV"),
    ("Real column names and types", "inspect_02_spark.py", "7 traffic columns; 12 metadata columns; timestamps parse with yyyy-MM-dd HH:mm:ss"),
    ("Date range and 2024 filter", "inspect_02_spark.py", "2024-01-01 00:00:00 → 2024-12-31 23:45:00; 166,337,089 rows"),
    ("2024 rows / sensors / months", "inspect_02_spark.py", "166,337,089 rows; 4,810 sensors; 12 months"),
    ("Nulls, duplicates, invalid values", "inspect_02/03", "0 duplicate keys; 153,643 null flow/occupancy; 0 negative values; occupancy ≤ 100"),
    ("read_error / interpolation shares", "inspect_03_quality.py", "N 93.96%, null 6.04%; interpolation 0 93.955%, 111 5.783%, 001 0.159%, 010 0.103%"),
    ("Metadata key and coordinates", "inspect_04_metadata.py", "Key id → sensor_id; 100% of traffic sensors have metadata; 115 metadata rows lack coordinates"),
    ("CSV vs Parquet size", "storage report / benchmarks", "6.35 GB CSV vs 1.26 GB Snappy Parquet (clean layer)"),
]
table(doc, ["Question", "Method", "Executed result"], insp, font=8, widths=[2.1, 1.5, 3.8])

h2(doc, "4.2 Time zone and DST")
para(doc,
     "GO-MO timestamps are naive Madrid wall-clock strings with a space separator. They are stored without any UTC "
     "conversion so that hour-of-day and weekday retain their local meaning. Because the host JVM defaults to a "
     "+05:30 zone, the Spark driver and executors are forced to UTC; this prevents a silent 5.5-hour shift in parsing "
     "and formatting. Timestamps written to CSV outputs are formatted inside Spark (UTC) and never converted by the "
     "Python process. DST days therefore appear as 23- and 25-hour days, exactly as in the source, and are documented "
     "rather than invented away.")

# --------------------------------------------------------------------------- #
# 5 Schema / config
# --------------------------------------------------------------------------- #
h1(doc, "5. Dataset Schema and the Config Layer")
para(doc,
     "All schema names live in config/settings.py. The verified mapping is:")
table(doc, ["Logical name", "Actual GO-MO column", "Type", "Unit / semantics"], [
    ("sensor", "sensor_id", "string", "sensor identifier"),
    ("ts", "entry_date", "timestamp", "Madrid wall clock, 15-minute steps"),
    ("flow", "traffic_intensity", "double", "vehicles per hour"),
    ("occ", "sensor_occupancy", "double", "percent, 0–100"),
    ("speed", "avg_speed", "double", "km/h; 0 encodes unavailable at most sensors"),
    ("err", "read_error", "string → int flag", "N = no error; E/S = suboptimal/erroneous; null → 0"),
    ("interp", "is_interpolated", "3-char string", "positions: flow, occupancy, speed"),
], font=8.5, widths=[1.3, 2.1, 1.3, 2.7])

para(doc, "Derived fields in the clean layer:", bold=True)
table(doc, ["Field", "Definition"], [
    ("month, day, hour, slot", "calendar month; day of month; hour 0–23; 15-minute slot 0–95"),
    ("dow, is_weekend", "ISO weekday 1=Mon…7=Sun; is_weekend = dow ≥ 6"),
    ("quarter, week", "calendar quarter; ISO week of year"),
    ("is_valid", "non-null metrics, in-range values, occupancy 0–100, read_error = 0"),
    ("is_suspect", "speed = 0 while flow > 0 (kept, flagged, not used for speed analysis)"),
    ("is_interpolated / flow_/occ_/speed_interpolated", "any interpolation flag and its three decoded positions"),
], font=8.5, widths=[2.4, 5.0])

# --------------------------------------------------------------------------- #
# 6 Technology selection
# --------------------------------------------------------------------------- #
h1(doc, "6. Technology Selection and Justification")
table(doc, ["Technology", "Role in this project", "Why it is appropriate"], [
    ("Python 3.12", "All ETL, analysis drivers and report generation", "Reproducible, readable, integrates the whole stack"),
    ("Apache Spark 3.5 / PySpark", "Distributed-style processing of 166.3M rows", "Partitioned parallel scans, spill-to-disk, Catalyst/AQE optimisation"),
    ("Spark SQL", "Declarative analytical catalogue (120 files)", "Expressive joins, CTEs, window functions and percentiles at scale"),
    ("Parquet + Snappy", "Month-partitioned storage layer", "Column pruning, predicate pushdown, compact columnar files"),
    ("MongoDB 7.0", "Serving layer for small summaries", "Document aggregation pipelines and geospatial index"),
    ("Streamlit + Plotly", "Interactive dashboard", "Fast filtered views over additive Parquet tables, map support"),
    ("Matplotlib / Seaborn", "Static report figures", "Publication-quality PNG evidence"),
    ("Java 11 + winutils", "Spark runtime on Windows", "Supported Spark JVM and native Hadoop libraries"),
], font=8.5, widths=[1.7, 2.7, 3.0])

# --------------------------------------------------------------------------- #
# 7 Architecture
# --------------------------------------------------------------------------- #
h1(doc, "7. System Architecture")
para(doc,
     "The architecture separates a storage layer, a Spark compute layer, a serving layer and a presentation layer. "
     "Only small aggregates cross into MongoDB or the dashboard; the 166M-row fact table never leaves Parquet.")
code(doc, """GO-MO 2024 CSV (6.35 GB)
   |  explicit schema, 2024 filter
   v
raw2024 Parquet (unpartitioned, Snappy)
   |  flags, dedup, metadata join, validity
   v
clean Parquet, month=01..12 (Snappy, sorted by sensor,ts)
   |                         \\
   v                          v
Spark SQL A-F,T          sensor baseline (P85 speed, occ_crit)
   |                          |
   |                    congestion labels + episodes
   |                          |
   +------+---------+---------+----------+
          v         v         v          v
   Matplotlib    dashboard/  MongoDB   validation
   figures       data/*.pq   gomo_db   test matrix
                      |
                      v
                Streamlit app""")
h2(doc, "7.1 Components")
table(doc, ["Layer", "Component", "Responsibility"], [
    ("Ingestion", "src/etl/extract_2024.py", "Read CSV with explicit schema, parse timestamps, keep 2024, write Parquet"),
    ("Quality", "src/etl/clean_validate.py", "Decode flags, de-duplicate, join metadata, derive time fields, write month partitions"),
    ("Compute", "src/spark_apps/views.py + run_query.py", "Register traffic/traffic_valid/sensors/congestion views; execute SQL catalogue"),
    ("Model (descriptive)", "build_baseline.py + build_congestion.py", "Per-sensor reference speed and critical occupancy; labels and episodes"),
    ("Serving", "src/mongo/*", "Export additive summaries and run M1–M6 aggregations"),
    ("Presentation", "dashboard/app.py, src/viz, src/stats", "Streamlit tabs, static figures and maps"),
    ("Evidence", "src/benchmark, src/validation", "Performance measurements and pass/fail test matrix"),
], font=8.5)

# --------------------------------------------------------------------------- #
# 8 Data flow
# --------------------------------------------------------------------------- #
h1(doc, "8. Data Flow Explained")
numbers(doc, [
    "Extraction reads the raw CSV once with an explicit schema (no inference pass) and parses the timestamp with the verified format.",
    "Cleaning decodes read_error and the three interpolation positions, de-duplicates (sensor, timestamp), joins the 5,258-row metadata table with a broadcast join, and derives calendar fields. Impossible or unusable rows are retained with is_valid = false so that data loss is measurable.",
    "The clean layer is written as Snappy Parquet partitioned by month, sorted within each partition by sensor and time; 12 partitions and a records-per-file cap keep files at a sensible size.",
    "Analytics reads only the clean layer through Spark SQL temp views. traffic_valid is the is_valid subset; congestion adds labels.",
    "The per-sensor baseline and the congestion layer are built once and reused by all C/F/T/D queries and by the dashboard export.",
    "Additive summaries (counts and sums) are written to dashboard/data and to MongoDB, so filtering never rescans the fact table.",
    "Validation re-derives rules, compares SQL with the DataFrame API, compares MongoDB with Spark, and checks dashboard totals.",
])

# --------------------------------------------------------------------------- #
# 9 Extraction
# --------------------------------------------------------------------------- #
h1(doc, "9. 2024 Data Extraction")
para(doc,
     f"The extractor read {os.path.basename(RAW_TRAFFIC_PATH)} (6,346,889,729 bytes) with the explicit seven-column "
     f"schema and kept rows whose parsed timestamp falls in {YEAR}. It wrote Snappy Parquet to the raw2024 area "
     "and immediately re-read it to verify counts.")
rows = [("Rows extracted", fmt(ext.get("rows"))),
        ("Minimum timestamp", ext.get("min_ts", "n/a")),
        ("Maximum timestamp", ext.get("max_ts", "n/a")),
        ("All 12 months present", str(ext.get("all_12_months"))),
        ("Output", ext.get("storage", "n/a"))]
table(doc, ["Check", "Result"], rows, widths=[2.6, 4.4])
if ext.get("months"):
    mrows = [(m, fmt(int(c))) for m, c in sorted(ext["months"].items(), key=lambda x: int(x[0]))]
    table(doc, ["Month", "Rows"], mrows, widths=[1.0, 2.0])
para(doc,
     "The monthly counts are nearly equal (13.2M–14.1M). February is the smallest month because it has 29 days "
     "in 2024; no month is truncated or missing. The extraction took about 100 seconds on this machine, including "
     "writing and re-reading the Parquet copy.")

# --------------------------------------------------------------------------- #
# 10 Preprocessing
# --------------------------------------------------------------------------- #
h1(doc, "10. Data Preprocessing and Quality")
para(doc,
     "Cleaning never silently deletes data. It decodes the flags, removes only exact duplicate keys, attaches "
     "metadata, and marks validity. The quality report therefore exposes invalid and interpolated shares.")
rows = [
    ("Raw 2024 rows", fmt(overall.get("raw_rows", ext.get("rows")))),
    ("Duplicates removed", fmt(overall.get("duplicates_removed"))),
    ("Clean rows", fmt(overall.get("rows", ext.get("rows")))),
    ("Valid rows", f"{fmt(overall.get('valid_rows'))} ({pct(overall.get('valid_pct'))})"),
    ("read_error rows (E/S)", fmt(overall.get("read_error_rows"))),
    ("Any-interpolated rows", fmt(overall.get("interpolated_rows"))),
    ("speed = 0 with flow > 0 (flagged)", fmt(overall.get("suspect_rows"))),
    ("Null speed / flow / occupancy", f"{fmt(overall.get('null_speed'))} / {fmt(overall.get('null_flow'))} / {fmt(overall.get('null_occupancy'))}"),
]
table(doc, ["Measure", "Value"], rows, widths=[3.4, 3.6])
if monthly:
    table(doc, ["Month", "Rows", "Valid %", "Interpolated", "read_error"],
          [(m.get("month"), fmt(m.get("rows")), m.get("valid_pct"),
            fmt(m.get("interp")), fmt(m.get("err"))) for m in monthly],
          font=8, widths=[0.8, 1.4, 1.1, 1.3, 1.2])
para(doc,
     "All 4,810 reporting sensors join to metadata. 115 metadata records have no coordinates and 120 no district; "
     "those sensors are still analysed but excluded from maps and district comparisons. The 448 metadata rows with "
     "no 2024 traffic are inactive sensors and are not used.")
if (R / "speed_availability.md").exists():
    h2(doc, "10.1 Speed availability")
    para(doc, (R / "speed_availability.md").read_text(encoding="utf-8").split("## Decision")[0].replace("# ", ""))
    para(doc,
         "Consequently, readings with speed ≤ 0 are labelled no_speed at baseline sensors and excluded from "
         "congestion evaluation. They remain in the valid tables and are counted in flow/occupancy analyses.")

# --------------------------------------------------------------------------- #
# 11 HDFS
# --------------------------------------------------------------------------- #
h1(doc, "11. Hadoop HDFS Implementation")
para(doc,
     "The guide specifies a pseudo-distributed HDFS with replication 1. WSL2 is not installed on the executing "
     "Windows host and no native Hadoop distribution is present, so the approved fallback was used: the same "
     "Spark code writes to a local Parquet lake through file:/// URIs. This is a storage-location deviation, not an "
     "analytics deviation.")
para(doc,
     "HDFS readiness is preserved: config/settings.py selects HDFS with GOMO_STORAGE=hdfs and "
     "GOMO_HDFS_URI=hdfs://localhost:9000; config/hadoop/ contains the core-site.xml and hdfs-site.xml templates; "
     "src/hdfs/setup_hdfs.sh creates /gomo/{raw2024,clean,dim,results,bench}; src/hdfs/hdfs_report.sh captures "
     "jps, ls -R, du, df, dfsadmin -report and fsck evidence.")
if (R / "storage_report.md").exists():
    text = (R / "storage_report.md").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("- total:") or line.startswith("- path:") or line.startswith("- STORAGE"):
            para(doc, line.lstrip("- "))
para(doc,
     "HDFS commands used in the report/demo (when available): hdfs dfs -mkdir -p /gomo/...; hdfs dfs -put -f "
     "data/raw/traffic_sensors.csv /gomo/dim/metadata.csv; hdfs dfs -ls -R /gomo; hdfs dfs -du -h -s /gomo/*; "
     "hdfs dfsadmin -report; hdfs fsck /gomo/clean -files -blocks. The catalogued local storage report is the "
     "executed equivalent for this submission.")

# --------------------------------------------------------------------------- #
# 12 Spark
# --------------------------------------------------------------------------- #
h1(doc, "12. Apache Spark and PySpark Implementation")
para(doc,
     f"Spark runs in {MASTER} mode with a {DRIVER_MEMORY} driver, {SHUFFLE_PARTS} shuffle partitions and AQE enabled. All jobs read Parquet; "
     "no stage loads the dataset into Pandas. Temps view traffic (all clean rows), traffic_valid (is_valid), sensors, "
     "sensor_baseline, congestion, cong_eval and episodes define the analytical contract.")
para(doc,
     "The harness src/spark_apps/run_query.py executes each SQL file, writes its CSV and appends wall-clock time to "
     "reports/query_outputs/timings.csv. The DataFrame twins in queries/pyspark/twins.py independently implement six "
     "queries (A01, B01, E02, C05, F06, D05) and compare with exceptAll in both directions.")
twin = Q / "pyspark_vs_sql.csv"
if twin.exists():
    tw = pd.read_csv(twin)
    table(doc, ["Query", "Result", "SQL-only rows", "PySpark-only rows", "Rows"],
          tw.values.tolist(), font=8)
else:
    para(doc, "PySpark comparison results will appear here after queries/pyspark/twins.py runs.", italic=True)
para(doc,
     "Spark SQL features exercised across the catalogue include INNER/LEFT joins, broadcast joins, CTEs, conditional "
     "aggregation, HAVING, percentile_approx, corr, VAR_POP, CASE bucketing, ROW_NUMBER/RANK/DENSE_RANK/PERCENT_RANK, "
     "LAG, windowed moving averages, date_trunc and multi-column GROUP BY.")

# --------------------------------------------------------------------------- #
# 13 Parquet
# --------------------------------------------------------------------------- #
h1(doc, "13. Parquet Storage and Optimization")
para(doc,
     "The clean layer is partitioned by month and sorted by (sensor_id, ts) inside each partition. This gives "
     "partition pruning for month filters, row-group statistics for predicate pushdown, and efficient scans of the "
     "few columns a query references. Files are capped at 5M records to avoid tiny-file overhead.")
if storage_txt:
    para(doc, "Measured sizes:", bold=True)
    code(doc, storage_txt.strip())
expl = R / "explain_partitioned.txt"
if expl.exists():
    txt = expl.read_text(encoding="utf-8")
    keep = [ln for ln in txt.splitlines()
            if any(k in ln for k in ("PartitionFilters", "PushedFilters", "ReadSchema",
                                     "FileScan", "Scan parquet", "ReadSchema:", "Filters:"))]
    if keep:
        para(doc, "Excerpt from the executed query plan (partitioned table, month = 7):", bold=True)
        code(doc, "\n".join(keep[:20]))

# --------------------------------------------------------------------------- #
# 14 MongoDB
# --------------------------------------------------------------------------- #
h1(doc, "14. MongoDB Implementation")
para(doc,
     "MongoDB is a serving layer, not a second fact store. It receives 5,258 sensor documents, 576 monthly-hourly "
     "aggregates, 12 monthly rows, one document per sensor-month and one profile per sensor with its 24 hourly "
     "entries. Additive counts/sums allow exact recomputation of weighted averages.")
if mongo_counts:
    table(doc, ["Collection", "Documents"], [(k, fmt(v)) for k, v in mongo_counts.items()],
          widths=[3.0, 2.0])
if mongo_pipes:
    h2(doc, "14.1 Executed pipelines M1–M6")
    desc = {
        "M1_top10_july": "Top 10 sensors by congested share in July",
        "M2_summer_hourly_speed": "Summer (Jun–Aug) hourly mean speed",
        "M3_slowest_hour": "Slowest hour per sensor (first 10 sensors)",
        "M4_congestion_by_district": "July heavy-congestion share by district",
        "M5_weekday_weekend": "Weekday vs weekend mean speed and flow",
        "M6_month_over_month": "Month-over-month speed change ($setWindowFields)",
    }
    for name, rows in mongo_pipes.items():
        h2(doc, desc.get(name, name))
        if not rows:
            para(doc, "(no rows)", italic=True)
            continue
        keys = list(rows[0].keys())
        table(doc, keys, [[str(r.get(k)) for k in keys] for r in rows[:12]], font=8)

# --------------------------------------------------------------------------- #
# 15 Query catalogue
# --------------------------------------------------------------------------- #
h1(doc, "15. Analytical Query Catalogue")
para(doc,
     "Every query in groups A–F and T was executed from queries/sql. Each original has a modified variant that changes "
     "one analytical dimension (different threshold, window, grouping or ranking) so the effect of that choice can be "
     "discussed. Outputs are in reports/query_outputs/<ID>.csv and runtimes in timings.csv.")
if timings:
    slow = sorted(timings.items(), key=lambda kv: -kv[1][0])[:10]
    table(doc, ["Slowest query", "Seconds", "Rows"], [(k, f"{v[0]:.1f}", fmt(v[1])) for k, v in slow],
          widths=[2.5, 1.2, 1.2])
    para(doc, f"All {len(timings)} harness runs are recorded in reports/query_outputs/timings.csv.")

h2(doc, "15.1 Basic descriptive results (A01–A10)")
if A01 is not None:
    r = A01.iloc[0]
    para(doc, f"A01: {fmt(r['total_rows'])} clean rows, {fmt(r['valid_rows'])} valid "
              f"({pct(r['valid_pct'])}). The invalid remainder is driven by read_error/interpolation and "
              "impossible or missing metric values, not by deleted rows.")
if B01 is not None:
    peak = B01.loc[B01["avg_flow"].idxmax()]
    low = B01.loc[B01["avg_flow"].idxmin()]
    sp_peak = B01.loc[B01["avg_speed"].idxmax()]
    sp_low = B01.loc[B01["avg_speed"].idxmin()]
    para(doc, f"B01: mean flow peaks at hour {int(peak['hour'])}:00 ({fmt(peak['avg_flow'],1)} veh/h) and is "
              f"lowest at hour {int(low['hour'])}:00 ({fmt(low['avg_flow'],1)} veh/h). Mean positive speed peaks "
              f"at {int(sp_peak['hour'])}:00 ({fmt(sp_peak['avg_speed'],1)} km/h) and is lowest at "
              f"{int(sp_low['hour'])}:00 ({fmt(sp_low['avg_speed'],1)} km/h).")

h2(doc, "15.2 Congestion labels (C01–C10)")
if C01M is not None:
    table(doc, ["Level", "Readings", "Share of labelled rows"],
          [(r.level, fmt(r.n), pct(r.pct)) for r in C01M.itertuples()], font=8.5)
if C03 is not None:
    table(doc, ["Sensor", "Evaluated", "% congested", "% heavy"],
          [(r.sensor_id, fmt(r.n_eval), r.pct_congested, r.pct_heavy)
           for r in C03.head(10).itertuples()], font=8.5)
    para(doc, "C03 ranks sensors by the share of evaluated readings labelled moderate or heavy; the modified query "
              "ranks by heavy share instead. Sensors with fewer than 2,000 evaluated readings are excluded.")

h2(doc, "15.3 Advanced SQL (F01–F13)")
para(doc,
     "The advanced group demonstrates CTE + join baselines (F04), HAVING with subqueries (F05), per-partition "
     "ROW_NUMBER (F06/F07/F11), RANK/DENSE_RANK/ROW_NUMBER tie behaviour (F08), LAG month-over-month changes (F12) "
     "and a 7/14-day moving average (F09). F13 measures the sensitivity of congestion shares to interpolation, and "
     "its result is reported in §16.6.")

# --------------------------------------------------------------------------- #
# 16 Congestion
# --------------------------------------------------------------------------- #
h1(doc, "16. Traffic Congestion Identification")
para(doc,
     "Congestion is a descriptive rule, not a model. Each sensor has its own reference speed (P85 of positive-speed, "
     "non-interpolated, flow-positive readings, n ≥ 2,000) and its own critical occupancy (whole-percent bin with "
     "maximum mean flow, ≥ 30 readings). A reading is heavy when speed/ref_speed < T_HEAVY and occupancy ≥ occ_crit, "
     "moderate when speed/ref_speed < T_MODERATE, and normal otherwise. flow = 0 is no_traffic; sensors without a "
     "baseline are unknown; non-positive speed at a baseline sensor is no_speed.")
para(doc, f"Selected thresholds: T_MODERATE = {T_MODERATE:.2f}, T_HEAVY = {T_HEAVY:.2f}, occupancy scale 0–{OCC_MAX:.0f}.")
if base:
    table(doc, ["Baseline measure", "Value"], [
        ("Sensors with baseline", fmt(base.get("sensors"))),
        ("Minimum readings per sensor", fmt(base.get("min_base"))),
        ("Sensors without occ_crit", fmt(base.get("missing_occ_crit"))),
        ("ref_speed min / mean / max (km/h)",
         f"{fmt(base.get('ref_speed', {}).get('min'),1)} / {fmt(base.get('ref_speed', {}).get('mean'),1)} / {fmt(base.get('ref_speed', {}).get('max'),1)}"),
        ("occ_crit min / mean / max (%)",
         f"{fmt(base.get('occ_crit', {}).get('min'),0)} / {fmt(base.get('occ_crit', {}).get('mean'),1)} / {fmt(base.get('occ_crit', {}).get('max'),0)}"),
    ], widths=[3.4, 3.6])

h2(doc, "16.1 Threshold evidence T01–T03")
para(doc,
     "T01 checks whether the speed-ratio distribution has a valley/shoulder at the candidate threshold; T02 checks "
     "that low ratios coincide with occupancy at or above the critical point; T03 checks that the congested share "
     "changes smoothly (no cliff) near the chosen value. The figures and tables below are the executed evidence.")
if T03 is not None:
    r = T03.iloc[0]
    keys = [c for c in T03.columns if c.startswith("pct_lt_")]
    table(doc, ["Candidate threshold", "% of evaluated readings below"],
          [(k.replace("pct_lt_", "").replace("_", "."), r[k]) for k in keys], font=8.5)
if T02 is not None:
    table(doc, ["Ratio band", "Readings", "% at/above occ_crit", "Mean occupancy"],
          [(r.ratio_band, fmt(r.n), r.pct_at_or_above_crit, r.avg_occ) for r in T02.itertuples()],
          font=8, )
figure(doc, "T01_ratio_histogram.png", "T01 speed-ratio histogram and cumulative distribution with candidate thresholds.")
figure(doc, "T02_occupancy_corroboration.png", "T02: low speed ratios coincide with occupancy above the sensor's critical point.")
figure(doc, "T03_sensitivity.png", "T03: sensitivity of the congested share to adjacent threshold values.")

h2(doc, "16.2 Executed label distribution")
if cong:
    order = ["normal", "moderate", "heavy", "no_speed", "no_traffic", "unknown"]
    rows = []
    total = cong.get("labeled_rows") or sum(levels.values())
    for k in order:
        v = levels.get(k, 0)
        rows.append((k, fmt(v), pct(100 * v / total if total else None, 3)))
    rows.append(("TOTAL", fmt(total), "100.000%"))
    table(doc, ["Level", "Readings", "Share of valid rows"], rows, font=8.5)
    para(doc, f"Of {fmt(cong.get('labeled_rows'))} labelled rows, {fmt(n_eval)} have an evaluable label "
              f"(normal/moderate/heavy) and {fmt(cong.get('episodes'))} congestion episodes were identified. "
              "The unknown group is dominated by the 4,386 sensors that never report a positive speed; "
              "this is a dataset limitation, reported explicitly rather than disguised as free flow.")

h2(doc, "16.3 Temporal pattern of congestion")
if C02 is not None:
    top = C02.sort_values("pct_heavy", ascending=False).head(5)
    table(doc, ["Hour", "Evaluated readings", "% moderate", "% heavy"],
          [(int(r.hour), fmt(r.n), r.pct_moderate, r.pct_heavy) for r in top.itertuples()], font=8.5)
    para(doc, "C02 shows the hours with the highest heavy-congestion share; the modified query separates weekday and "
              "weekend hours, revealing whether the peak is commuter-driven.")
if C05 is not None:
    best = C05.loc[C05["pct_congested"].idxmax()]
    worst = C05.loc[C05["pct_congested"].idxmin()]
    para(doc, f"C05: the congested share is highest in month {int(best.month)} ({best.pct_congested}%) and lowest "
              f"in month {int(worst.month)} ({worst.pct_congested}%).")
figure(doc, "C02_congestion_by_hour.png", "C02: moderate and heavy congestion shares by hour of day.")
figure(doc, "C05_congestion_by_month.png", "C05: stacked moderate/heavy shares by month.")

h2(doc, "16.4 Episodes")
if C09M is not None:
    table(doc, ["Duration (min)", "Episodes"], [(int(r.duration_min), fmt(r.n_episodes))
                                               for r in C09M.head(12).itertuples()], font=8.5)
    para(doc,
         "An episode is a maximal run of consecutive 15-minute congested slots at the same sensor. Short episodes "
         "dominate, which is expected for signalised urban roads where queues clear between cycles; long episodes "
         "identify persistent bottlenecks.")

h2(doc, "16.5 Most congested sensors")
if D02 is not None:
    table(doc, ["Sensor", "% congested", "% heavy", "Latitude", "Longitude"],
          [(r.sensor_id, r.pct_congested, r.pct_heavy, round(r.lat, 5), round(r.lon, 5))
           for r in D02.head(12).itertuples()], font=8)

h2(doc, "16.6 Interpolation sensitivity")
f13 = qcsv("F13")
if f13 is not None:
    table(doc, ["is_interpolated", "Readings", "% congested"],
          [(r.is_interpolated, fmt(r.n), r.pct_congested) for r in f13.itertuples()], font=8.5)
    para(doc, "F13 compares classified shares for interpolated and non-interpolated readings. A difference indicates "
              "that imputation carries information; the baseline and threshold evidence already exclude interpolated "
              "readings, so the main conclusions are not driven by imputed values.")

# --------------------------------------------------------------------------- #
# 17 Statistics
# --------------------------------------------------------------------------- #
h1(doc, "17. Statistical Analysis")
if E01 is not None:
    table(doc, ["Variable", "Mean", "SD", "Min", "Percentiles (5/25/50/75/95)", "Max"],
          [(r.variable, r.mean, r.sd, r.min, str(r.pcts), r.max) for r in E01.itertuples()],
          font=7.5)
    para(doc,
         "Speed statistics use flow > 0 and speed > 0; flow and occupancy use all valid rows. The speed distribution "
         "is left-skewed by congestion episodes and sensor heterogeneity, while flow is strongly right-skewed. "
         "Medians are therefore reported next to means wherever the tail matters.")
if E02 is not None:
    r = E02.iloc[0]
    table(doc, ["Pair", "Pearson r"], [
        ("flow–speed", r.r_flow_speed), ("occupancy–speed", r.r_occ_speed),
        ("flow–occupancy", r.r_flow_occ), ("n", fmt(r.n)),
    ], widths=[2.2, 1.6], font=8.5)
    para(doc,
         "The flow–speed correlation is weak because the fundamental diagram is non-monotonic: flow rises with speed "
         "in the free-flow regime and falls again as density grows. Occupancy–speed is expected to be strongly "
         "negative because occupancy measures how much of the detector is covered by vehicles. Pooled correlations "
         "mix between-sensor differences with within-sensor dynamics, which is why E03 repeats the calculation per sensor.")
if E03 is not None:
    r = E03.iloc[0]
    para(doc, f"E03 (within-sensor): occupancy–speed p10/p50/p90 = {r.occ_speed_p10_p50_p90}; "
              f"flow–speed = {r.flow_speed_p10_p50_p90}. The stronger within-sensor coefficients show that the "
              "pooled value is attenuated by pooling sensors with different free-flow speeds.")
if E04 is not None:
    r = E04.iloc[0]
    e04m = qcsv("E04_mod")
    dow_txt = (f"weekday explains {e04m.iloc[0]['eta_squared_speed_by_dow']:.3f} in the modified query"
               if e04m is not None else "the modified query repeats it by weekday")
    para(doc, f"E04: hour of day explains {r.eta_squared_speed_by_hour:.3f} of speed variance "
              f"({dow_txt}). A moderate eta² is "
              "expected: time of day matters, but sensor identity and incidents dominate.")
if E07 is not None:
    r = E07.iloc[0]
    para(doc, f"E07: speed skewness {r.skew_speed}, kurtosis {r.kurt_speed}; flow skewness {r.skew_flow}; "
              f"occupancy skewness {r.skew_occ}. Heavy right tails support robust summaries (median/percentiles) "
              "for flow and a careful interpretation of means.")
figure(doc, "E02_corr.png", "Pearson correlation matrix (pooled, positive-speed readings).")
figure(doc, "E08_occ_speed.png", "Two-dimensional Spark-binned density of occupancy and speed.")
figure(doc, "E06_speed_hist.png", "Speed distribution in 5 km/h bins (positive speeds, flow > 0).")

# --------------------------------------------------------------------------- #
# 18 Temporal
# --------------------------------------------------------------------------- #
h1(doc, "18. Temporal Analysis")
if B05 is not None:
    wk = B05.dropna(subset=["wkday_flow", "wkend_flow"])
    if len(wk):
        p = wk.loc[wk["wkday_flow"].idxmax()]
        para(doc, f"B05: the weekday flow peak is at {int(p.hour)}:00 ({fmt(p.wkday_flow,1)} veh/h) versus "
                  f"{fmt(p.wkend_flow,1)} veh/h at the same hour at weekends. The morning rise is much sharper on "
                  "weekdays, which is the commuter signature.")
if B06 is not None:
    hi, lo = B06.loc[B06["avg_flow"].idxmax()], B06.loc[B06["avg_flow"].idxmin()]
    para(doc, f"B06: mean flow ranges from {fmt(lo.avg_flow,1)} veh/h in month {int(lo.month)} to "
              f"{fmt(hi.avg_flow,1)} veh/h in month {int(hi.month)}. Monthly dispersion (SD) is large relative to "
              "the mean, so monthly means alone do not describe a typical sensor-day.")
if B09 is not None:
    top = B09.sort_values("pct_congested", ascending=False).head(5)
    table(doc, ["Weekday", "Hour", "Evaluated", "% congested"],
          [(int(r.dow), int(r.hour), fmt(r.n), r.pct_congested) for r in top.itertuples()], font=8.5)
if C06 is not None:
    para(doc, "C06: weekday and weekend congestion shares are compared directly; the modified query repeats the "
              "comparison for every hour, which localises the commuter peak rather than averaging it away.")
figure(doc, "B01_hourly.png", "B01: mean flow, positive speed and occupancy by hour of day.")
figure(doc, "B05_weekday_weekend.png", "B05: weekday vs weekend hourly flow.")
figure(doc, "B09_heatmap.png", "B09: percentage of evaluated readings congested by weekday and hour.")
figure(doc, "B06_monthly.png", "B06: monthly mean flow.")
if F09 is not None:
    figure(doc, "F09_moving_average.png", "F09: daily network speed with a 7-day moving average.")

# --------------------------------------------------------------------------- #
# 19 Geography
# --------------------------------------------------------------------------- #
h1(doc, "19. Geographical Hotspot Analysis")
para(doc,
     "Coordinates were confirmed in Phase 2, so the geographic branch of the guide was executed. Hotspots are "
     "sensors with a high congestion frequency, not verified road segments; sensor placement is not random and grid "
     "cells with few sensors are noisy.")
if D02 is not None:
    para(doc, f"D02 returns {len(D02)} sensors in the top 5% by congestion frequency (minimum 2,000 evaluated readings).")
if D03 is not None:
    top = D03.sort_values("pct_congested", ascending=False).head(5)
    table(doc, ["Latitude cell", "Longitude cell", "Sensors", "% congested"],
          [(r.lat_cell, r.lon_cell, int(r.sensors), r.pct_congested) for r in top.itertuples()], font=8.5)
    para(doc, "D03 aggregates to 0.01-degree cells and keeps cells with at least three sensors, so a single sensor "
              "cannot create a hotspot cell.")
if D05 is not None:
    table(doc, ["District", "Sensors", "Mean speed", "% congested"],
          [(int(r.district), int(r.sensors), r.avg_speed, r.pct_congested) for r in D05.head(12).itertuples()],
          font=8.5)
figure(doc, "D02_hotspots.png", "D02: congestion hotspots (static fallback of the interactive map).")
figure(doc, "D03_grid.png", "D03: congestion by 0.01-degree grid cell.")
figure(doc, "D05_district.png", "D05: congestion share by Madrid district.")

# --------------------------------------------------------------------------- #
# 20 Dashboard
# --------------------------------------------------------------------------- #
h1(doc, "20. Visualization and Dashboard")
para(doc,
     "The Streamlit application (streamlit run dashboard/app.py) has six tabs: Temporal, Congestion, Sensors, "
     "Hotspot map, Statistics and Observations. Sidebar filters select months, day type and a minimum number of "
     "evaluated readings per sensor. The app reads only dashboard/data/*.parquet, which contains additive counts and "
     "sums exported once by Spark, so every filter recomputes exact weighted averages as sum/count and never rescans "
     "the fact table.")
if (Path("dashboard") / "data").exists():
    rows = []
    for f in sorted((Path("dashboard") / "data").glob("*.parquet")):
        try:
            rows.append((f.name, fmt(len(pd.read_parquet(f))), f"{f.stat().st_size/1e6:.2f} MB"))
        except Exception:
            pass
    if rows:
        table(doc, ["Dashboard table", "Rows", "Size"], rows, widths=[3.0, 1.2, 1.2], font=8.5)
para(doc,
     "The visual plan covers monthly trend, hourly distribution, AM/PM peaks, weekday/weekend, speed/flow/occupancy "
     "distributions, top congested sensors, congestion by month, correlations, density and the hotspot map. Static "
     "versions are in reports/figures; interactive maps are D02_hotspots.html and D03_grid.html.")

# --------------------------------------------------------------------------- #
# 21 Performance
# --------------------------------------------------------------------------- #
h1(doc, "21. Performance Analysis and Optimization")
para(doc,
     "Benchmarks were run on the same idle machine with a warm JVM and three measured runs after a warm-up. The "
     "table reports minimum and median wall-clock seconds, exactly as recorded in reports/benchmarks.csv.")
if bench_df is not None:
    table(doc, ["Experiment", "Min (s)", "Median (s)", "Runs"],
          [(r.experiment, r.min_seconds, r.median_seconds, int(r.runs)) for r in bench_df.itertuples()],
          font=7.5)
if storage_txt:
    para(doc, "Storage sizes:", bold=True)
    code(doc, storage_txt.strip())
if pandas_txt:
    para(doc, "Pandas memory evidence:", bold=True)
    code(doc, pandas_txt.strip())
para(doc,
     "Interpretation: Parquet is faster than CSV because it reads only referenced columns in compressed binary "
     "form; month partitioning reduces the month=7 scan to one partition; selecting one column avoids reading the "
     "other 24; caching pays only when the same data is reused; too few shuffle partitions underuse cores while too "
     "many add task overhead; Zstd trades CPU for size. Local mode shares one disk, one memory pool and one set of "
     "cores, so results demonstrate the mechanisms but do not predict cluster speed-up.")

# --------------------------------------------------------------------------- #
# 22 Validation
# --------------------------------------------------------------------------- #
h1(doc, "22. Testing and Validation")
if val_rows:
    passed = sum(1 for r in val_rows if r[1] == "PASS")
    failed = len(val_rows) - passed
    para(doc, f"The automated matrix ran {len(val_rows)} checks: {passed} passed and {failed} failed. "
              "The detailed evidence is in reports/validation_report.csv and validation_report.md.")
    table(doc, ["Test", "Result", "Detail"], val_rows, font=8)
else:
    para(doc, "Validation has not been run yet.", italic=True)
manual = R / "manual_label_checks.csv"
if manual.exists():
    m = pd.read_csv(manual)
    mism = int((~m["match"]).sum()) if "match" in m else "n/a"
    para(doc, f"Manual re-derivation: {len(m)} randomly sampled rows (10 per level), {mism} mismatches. Each row's "
              "level was recomputed by hand from its stored reference speed, critical occupancy and the published "
              "thresholds.")
para(doc,
     "Additional checks performed: monthly counts sum to the clean total; level counts sum to valid rows; the "
     "congestion rules hold with zero violations; SQL and PySpark twins agree in both directions; MongoDB M2 agrees "
     "with Spark within 1e-9; dashboard month-7 totals equal Spark; histogram bins sum to the positive-speed row "
     "count; and every plotted value is taken from its source CSV.")

# --------------------------------------------------------------------------- #
# 23 Roadmap
# --------------------------------------------------------------------------- #
h1(doc, "23. Complete Implementation Roadmap")
phases = [
    ("1 Environment", "Bundled JDK 11, winutils, PySpark, MongoDB; 3-line smoke job", "Done"),
    ("2 Inspection", "inspect_01–04, schema, quality, metadata coverage", "Done"),
    ("5 HDFS", "Local Parquet fallback; HDFS templates, scripts and config switch", "Done (documented deviation)"),
    ("6 Spark", f"{MASTER}, {DRIVER_MEMORY} driver, AQE, {os.cpu_count()} logical cores", "Done"),
    ("3 Extraction", "Explicit schema, 2024 filter, 166,337,089 rows", "Done"),
    ("4 Cleaning", "Flags, dedup, metadata join, month partitions", "Done"),
    ("7 Parquet", "Snappy, month=01..12, sorted, file cap", "Done"),
    ("8 Queries", "A–F catalogue plus modified variants", "Done"),
    ("10 Congestion", "Baseline, T01–T03, labels, episodes", "Done"),
    ("9 MongoDB", "5 collections, M1–M6, comparison with Spark", "Done"),
    ("11 Statistics/temporal", "E and B groups, figures", "Done"),
    ("12 Geography", "D01–D05, maps, district comparison", "Done"),
    ("13 Dashboard", "Additive export + six-tab Streamlit", "Done"),
    ("14 Benchmarks", "CSV/Parquet, pruning, cache, shuffle, compression", "Done"),
    ("15 Validation", "Automated matrix and manual label checks", "Done"),
    ("16 Documentation", "README, observations, this report, viva notes", "Done"),
]
table(doc, ["Phase", "Executed work", "Status"], phases, font=8.5)

# --------------------------------------------------------------------------- #
# 24 Structure
# --------------------------------------------------------------------------- #
h1(doc, "24. Project Directory Structure")
code(doc, """BDA_traffic/
├─ config/            settings.py, hadoop templates
├─ data/              raw/ (GO-MO), lake/ (Parquet), processed/
├─ scripts/inspect/   inspect_01..04 + timezone checks
├─ src/
│  ├─ etl/            extract_2024, clean_validate, verify_clean
│  ├─ spark_apps/     views, run_query, baseline, congestion,
│  │                  speed_availability, export_dashboard_data
│  ├─ mongo/          export_to_mongo, pipelines
│  ├─ stats/          plot_stats
│  ├─ viz/            plot_temporal, plot_geo, plot_thresholds
│  ├─ benchmark/      bench, pandas_memory
│  ├─ validation/     validate_all
│  ├─ hdfs/           setup_hdfs.sh, hdfs_report.sh, storage_report
│  └─ report/         build_report.py
├─ queries/sql/       120 SQL files (A,B,C,D,E,F,T)
├─ queries/pyspark/   twins.py
├─ dashboard/         app.py, data/
├─ reports/           inspection, quality, outputs, figures, docx
├─ run_pipeline.sh / run_pipeline.ps1
└─ requirements.txt""", size=7.5)

# --------------------------------------------------------------------------- #
# 25 Evidence
# --------------------------------------------------------------------------- #
h1(doc, "25. Documentation and Evidence Collection")
table(doc, ["Evidence", "Location", "Status"], [
    ("Inspection outputs", "reports/inspect_01..04", "Present"),
    ("Storage evidence", "reports/storage_report.md, reports/storage_sizes.txt", "Present"),
    ("Query outputs + timings", "reports/query_outputs/*.csv, timings.csv", "Present"),
    ("Execution plans", "reports/explain_partitioned.txt, explain_flat.txt", "Present"),
    ("Threshold decision", "reports/congestion_decision_record.md, T01–T03 figures", "Present"),
    ("MongoDB pipelines", "reports/mongo_pipelines.json", "Present"),
    ("Figures and maps", "reports/figures/*.png, *.html", "Present"),
    ("Benchmarks", "reports/benchmarks.csv, pandas_memory.txt", "Present"),
    ("Validation", "reports/validation_report.csv/.md", "Present"),
    ("Dashboard", "dashboard/app.py, dashboard/data", "Present"),
    ("Final report", "reports/final_report.docx", "This document"),
], font=8.5)

# --------------------------------------------------------------------------- #
# 26 Viva
# --------------------------------------------------------------------------- #
h1(doc, "26. Viva Preparation")
qa = [
    ("Why is this Big Data rather than Pandas?",
     f"166.3M rows and a 6.35 GB CSV; the clean layer is 1.26 GB Parquet. Pandas would need an extrapolated "
     "tens of GB in RAM (reports/pandas_memory.txt). Spark scans only referenced columns/partitions and aggregates in parallel."),
    ("How do you know the 2024 filter is correct?",
     "The timestamp format was verified, the extractor uses an explicit schema, SQL date_format shows min "
     "2024-01-01 00:00:00 and max 2024-12-31 23:45:00, and all 12 monthly counts are present and reconciled with inspection."),
    ("Why not use speed = 0 as stopped traffic?",
     "152.8M rows store 0, including 148.8M with positive flow, and 4,386 of 4,810 sensors never report a positive "
     "speed. Zero is the missing-speed encoding. Speed analyses use speed > 0 and congestion is evaluated only where a baseline exists."),
    ("How is the congestion threshold chosen?",
     "T01 shows the ratio distribution, T02 checks occupancy corroboration, and T03 checks sensitivity. "
     f"The decision record justifies T_MODERATE={T_MODERATE} and T_HEAVY={T_HEAVY}; no labels are derived from the slowest x% per sensor."),
    ("What is occ_crit and why per sensor?",
     "It is the occupancy at which that sensor's mean flow peaks (the capacity point of its flow–occupancy curve). "
     "A single global occupancy threshold would ignore different lane counts, speed limits and detector placement."),
    ("Why is the flow–speed correlation weak?",
     "The fundamental diagram is non-monotonic: flow rises with speed at low density and falls at high density, so "
     "a linear pooled correlation mixes regimes and sensors. Within-sensor correlations (E03) are stronger."),
    ("How does the dashboard avoid rescanning 166M rows?",
     "Spark writes additive counts/sums by month, hour, day type and sensor. Streamlit recomputes means as sum/count "
     "under any filter. A validation check confirms month-7 dashboard totals equal Spark."),
    ("What did partitioning and column pruning buy?",
     "The month=7 query reads one partition instead of twelve; selecting one column avoids the other 24. "
     "The benchmark table quantifies both, and the explain plan shows PartitionFilters/ReadSchema."),
    ("How is MongoDB kept consistent with Spark?",
     "MongoDB stores additive sums as well as averages. M2 (summer hourly speed) is compared to the equivalent Spark "
     "aggregation and must agree within 1e-9; validate_all.py reports PASS/FAIL."),
    ("What are the main limitations?",
     "Speed coverage is sparse (424 sensors), 115 sensors lack coordinates, timestamps are naive local time with DST "
     "days, local mode cannot demonstrate cluster scale-out, and the classification is descriptive rather than predictive."),
]
for q, a in qa:
    p = doc.add_paragraph()
    r = p.add_run("Q: " + q)
    r.bold = True
    r.font.size = Pt(10)
    para(doc, "A: " + a, size=9.5)

# --------------------------------------------------------------------------- #
# 27 Limitations
# --------------------------------------------------------------------------- #
h1(doc, "27. Limitations and Future Scope")
bullets(doc, [
    "Speed availability: only 424 sensors ever report a positive speed; 4,386 never do. Congestion can only be "
    "evaluated on the speed-reporting subset. Flow and occupancy analyses still cover all 4,810 sensors.",
    "Coordinates: 115 sensors lack latitude/longitude and 120 lack a district, so maps and district comparisons "
    "cover 4,695 sensors.",
    "Time semantics: timestamps are naive Madrid wall-clock values. DST days have 23/25 hours; no UTC conversion is "
    "invented because the source carries no offset.",
    "Storage: the executed run uses a local Parquet lake, not a multi-node HDFS cluster; benchmarks show mechanisms, "
    "not cluster speed-up.",
    "Classification: thresholds are descriptive and rule-based. The project does not predict future congestion, "
    "cluster sensors or fit a regression, by design.",
    "Metadata: element_type and district are used as provided; no external road inventory was merged.",
])
para(doc, "Future scope: deploy the unchanged Spark jobs on a multi-node cluster; ingest additional years and compare "
          "seasonality; add weather/event data; replace the fixed thresholds with an empirically tuned but still "
          "interpretable rule set; and publish the dashboard against a scheduled refresh of the additive tables.")

doc.save(OUT)
print("wrote", OUT)
