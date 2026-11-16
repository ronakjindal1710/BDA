"""Narrow the timestamp crash: which JVM timezone, and does count() survive?"""
import sys

from pyspark.sql import SparkSession
import pyspark.sql.functions as F

tz = sys.argv[1]
action = sys.argv[2]
b = (SparkSession.builder.master("local[2]").appName("iso2")
     .config("spark.sql.session.timeZone", "UTC")
     .config("spark.driver.extraJavaOptions", f"-Duser.timezone={tz}")
     .config("spark.ui.showConsoleProgress", "false"))
s = b.getOrCreate()
s.sparkContext.setLogLevel("ERROR")
df = s.createDataFrame([("2024-01-01 00:00:00",)], ["x"]).select(
    F.to_timestamp("x", "yyyy-MM-dd HH:mm:ss").alias("ts"))
if action == "count":
    print("COUNT", df.count())
else:
    df.show(truncate=False)
print("JVM", s.sparkContext._jvm.java.util.TimeZone.getDefault().getID())
s.stop()
