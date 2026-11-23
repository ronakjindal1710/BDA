"""Shared Spark session and timing helpers.

The project runs Spark in local[*] mode on this Windows workstation.  Java and
winutils are bundled under tools/ so the repository is reproducible without
touching the machine-wide PATH.  On Linux/WSL the same functions work; the
bundled paths are simply absent.
"""
from __future__ import annotations

import os
import sys
import time
from contextlib import contextmanager
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


def _bootstrap_windows_toolchain() -> None:
    if not os.environ.get("JAVA_HOME"):
        for cand in [
            "/Library/Java/JavaVirtualMachines/amazon-corretto-11.jdk/Contents/Home",
            "/Library/Java/JavaVirtualMachines/temurin-17.jdk/Contents/Home",
            "/usr/lib/jvm/java-11-openjdk-amd64",
            "/usr/lib/jvm/java-17-openjdk-amd64",
        ]:
            if os.path.isdir(cand):
                os.environ["JAVA_HOME"] = cand
                os.environ["PATH"] = str(Path(cand) / "bin") + os.pathsep + os.environ.get("PATH", "")
                break

    if os.name != "nt":
        os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
        os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
        return
    jdk_dirs = sorted((BASE / "tools").glob("jdk-11*"))
    if jdk_dirs and not os.environ.get("JAVA_HOME"):
        os.environ["JAVA_HOME"] = str(jdk_dirs[0])
    hadoop = BASE / "tools/hadoop"
    if hadoop.exists():
        os.environ.setdefault("HADOOP_HOME", str(hadoop))
        os.environ["PATH"] = str(hadoop / "bin") + os.pathsep + os.environ.get("PATH", "")
    if os.environ.get("JAVA_HOME"):
        os.environ["PATH"] = str(Path(os.environ["JAVA_HOME"]) / "bin") + os.pathsep + os.environ.get("PATH", "")
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
    # Spark's to_timestamp(format) uses the JVM default time zone (verified:
    # Asia/Calcutta on this host).  Force UTC so the naive Madrid wall-clock
    # digits are preserved exactly instead of being shifted by the host offset.
    # (The JVM flag is set in get_spark below; a TZ env var also crashed the
    # Python worker when formatting timestamps on Windows, so it is not used.)


def get_spark(name: str = "gomo", master: str | None = None,
              driver_mem: str | None = None, shuffle_parts: int | None = None):
    """Create (or reuse) the local Spark session.

    ``spark.sql.session.timeZone=UTC`` is deliberate: the GO-MO timestamps are
    naive Madrid wall-clock values, so parsing and formatting them under UTC
    preserves the local hour-of-day exactly (guide section 9.1).
    """
    _bootstrap_windows_toolchain()
    from pyspark.sql import SparkSession
    from config.settings import MASTER, DRIVER_MEMORY, SHUFFLE_PARTS

    master = master or MASTER
    driver_mem = driver_mem or DRIVER_MEMORY
    shuffle_parts = shuffle_parts or SHUFFLE_PARTS

    spark = (SparkSession.builder
             .appName(name)
             .master(master)
             .config("spark.driver.memory", driver_mem)
             .config("spark.sql.shuffle.partitions", str(shuffle_parts))
             .config("spark.sql.adaptive.enabled", "true")
             .config("spark.sql.adaptive.coalescePartitions.enabled", "true")
             .config("spark.sql.session.timeZone", "UTC")
             .config("spark.driver.extraJavaOptions", "-Duser.timezone=UTC")
             .config("spark.executor.extraJavaOptions", "-Duser.timezone=UTC")
             .config("spark.sql.parquet.compression.codec", "snappy")
             .config("spark.sql.files.maxPartitionBytes", "134217728")
             .config("spark.driver.maxResultSize", "2g")
             .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
             .config("spark.ui.showConsoleProgress", "false")
             .getOrCreate())
    spark.sparkContext.setLogLevel(os.environ.get("GOMO_LOG_LEVEL", "WARN"))
    return spark


@contextmanager
def timed(label: str):
    """Wall-clock timer; trigger a Spark ACTION inside the block."""
    t0 = time.perf_counter()
    yield
    print(f"[timing] {label}: {time.perf_counter() - t0:.2f}s", flush=True)


def banner(text: str) -> None:
    print("\n" + "=" * 78 + f"\n{text}\n" + "=" * 78, flush=True)
