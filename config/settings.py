"""
Single source of truth for schema names, paths and analytical parameters.

Everything downstream imports from here.  After the Phase-2 inspection the
only entries that normally need editing are the COL mapping, META_KEY,
META_LAT/META_LON, OCC_MAX and the congestion thresholds.

Environment overrides
---------------------
GOMO_STORAGE   "local" (default on this Windows host) or "hdfs"
GOMO_LAKE      lake root for local mode (default <project>/data/lake)
GOMO_HDFS_URI  NameNode URI for hdfs mode (default hdfs://localhost:9000)
GOMO_DRIVER_MEMORY / GOMO_SHUFFLE_PARTS   Spark sizing
"""
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
BASE_STR = str(BASE)

def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)

# ---------------------------------------------------------------------------
# Raw inputs (verified in Phase 2 against the real GO-MO release)
# ---------------------------------------------------------------------------
RAW_TRAFFIC_PATH = str(BASE / "data/raw/traffic_data_2024.csv")
RAW_META_PATH = str(BASE / "data/raw/traffic_sensors.csv")

# GO-MO timestamps are Madrid local wall-clock time (no UTC offset in file).
TS_FORMAT = "yyyy-MM-dd HH:mm:ss"   # verified in inspect_01/02 (space separator)
SOURCE_TZ = None          # do NOT convert: timestamps are already local
LOCAL_TZ = "Europe/Madrid"  # documented for the report, not applied

# ---------------------------------------------------------------------------
# Logical -> actual column names (Phase 2 verified)
# ---------------------------------------------------------------------------
COL = {
    "sensor": "sensor_id",
    "ts": "entry_date",
    "flow": "traffic_intensity",
    "occ": "sensor_occupancy",
    "speed": "avg_speed",
    "err": "read_error",
    "interp": "is_interpolated",
}

META_KEY = "id"            # join key in traffic_sensors.csv
META_LAT, META_LON = "latitude", "longitude"

# GO-MO semantics -----------------------------------------------------------
# read_error: N = no error, E = suboptimal values, S = erroneous values.
# We flag E and S as an error (1) so they are excluded from analytics.
READ_ERROR_TRUE = {"E", "S", "1", "TRUE", "T", "YES", "Y"}
# is_interpolated: 3-character string; position 1=flow, 2=occupancy, 3=speed.
# A row is marked interpolated (1) when ANY position is '1'.
INTERP_ANY_CHAR = True
OCC_MAX = 100.0            # sensor_occupancy is a percentage (0..100)
FLOW_UNIT = "vehicles/hour"  # GO-MO documentation: intensity is veh/h
SPEED_UNIT = "km/h"

# ---------------------------------------------------------------------------
# Storage layer.  Local lake is the executed configuration on this Windows
# machine; the HDFS code path is identical and enabled with GOMO_STORAGE=hdfs.
# ---------------------------------------------------------------------------
STORAGE = _env("GOMO_STORAGE", "local").lower()
HDFS_URI = _env("GOMO_HDFS_URI", "hdfs://localhost:9000")
LAKE_LOCAL = Path(_env("GOMO_LAKE", str(BASE / "data/lake")))

if STORAGE == "hdfs":
    HDFS_RAW24 = f"{HDFS_URI}/gomo/raw2024"
    HDFS_CLEAN = f"{HDFS_URI}/gomo/clean"
    HDFS_DIM = f"{HDFS_URI}/gomo/dim"
    HDFS_RESULTS = f"{HDFS_URI}/gomo/results"
    HDFS_CONG = f"{HDFS_URI}/gomo/congestion"
    HDFS_BENCH = f"{HDFS_URI}/gomo/bench"
else:
    LAKE_LOCAL.mkdir(parents=True, exist_ok=True)

    def _uri(p: Path) -> str:
        return p.resolve().as_uri()

    HDFS_RAW24 = _uri(LAKE_LOCAL / "raw2024")
    HDFS_CLEAN = _uri(LAKE_LOCAL / "clean")
    HDFS_DIM = _uri(LAKE_LOCAL / "dim")
    HDFS_RESULTS = _uri(LAKE_LOCAL / "results")
    HDFS_CONG = _uri(LAKE_LOCAL / "congestion")
    HDFS_BENCH = _uri(LAKE_LOCAL / "bench")

HDFS_BASELINE = f"{HDFS_RESULTS}/sensor_baseline"
HDFS_EPISODES = f"{HDFS_RESULTS}/episodes"
LOCAL_CLEAN = str(BASE / "data/processed/clean")
YEAR = 2024
MAX_READINGS_PER_SENSOR = 96 * 366  # 2024 is a leap year = 35,136

# ---------------------------------------------------------------------------
# Congestion decision parameters (T01-T03 evidence is stored in
# reports/congestion_decision_record.md; these values are the starting
# hypotheses and are updated only if the evidence supports it).
# ---------------------------------------------------------------------------
CONG_MIN_BASE = 2000
T_MODERATE = 0.75
T_HEAVY = 0.50

# ---------------------------------------------------------------------------
# Spark sizing
# ---------------------------------------------------------------------------
DRIVER_MEMORY = _env("GOMO_DRIVER_MEMORY", "48g")
SHUFFLE_PARTS = int(_env("GOMO_SHUFFLE_PARTS", "96"))
MASTER = _env("GOMO_MASTER", "local[*]")

# ---------------------------------------------------------------------------
# MongoDB / dashboard
# ---------------------------------------------------------------------------
MONGO_URI = _env("GOMO_MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = _env("GOMO_MONGO_DB", "gomo_db")
DASHBOARD_DATA = str(BASE / "dashboard/data")
REPORTS = str(BASE / "reports")
QUERY_OUTPUTS = str(BASE / "reports/query_outputs")
FIGURES = str(BASE / "reports/figures")


def local_path(uri_or_path: str) -> str:
    """Convert a file:// URI (or plain path) into an OS path.

    Raises for non-file URIs so a mistaken HDFS path never silently reads the
    wrong directory.
    """
    s = str(uri_or_path)
    if s.startswith("file:///"):
        from urllib.parse import unquote, urlparse
        p = urlparse(s).path
        # Windows: /C:/x -> C:/x
        if os.name == "nt" and len(p) > 2 and p[0] == "/" and p[2] == ":":
            p = p[1:]
        return unquote(p)
    if "://" in s:
        raise ValueError(f"not a local file URI: {s}")
    return s
