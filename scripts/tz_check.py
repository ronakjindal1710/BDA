"""One-line timezone sanity check: naive GO-MO timestamps must keep their digits."""
import sys

sys.path.append(".")
from pyspark.sql import functions as F  # noqa: E402
from src.common import get_spark  # noqa: E402

s = get_spark("tz_check")
s.createDataFrame([("2024-01-01 00:00:00",)], ["x"]).select(
    F.to_timestamp("x", "yyyy-MM-dd HH:mm:ss").alias("ts"),
    F.to_timestamp("x").alias("ts_auto")).show(truncate=False)
print("jvm tz:", s.sparkContext._jvm.java.util.TimeZone.getDefault().getID())
s.stop()
