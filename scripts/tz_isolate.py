"""Isolate which timezone setting crashes the Python worker."""
import os
import sys

from pyspark.sql import SparkSession
import pyspark.sql.functions as F

mode = sys.argv[1]
b = SparkSession.builder.master("local[2]").appName("iso").config(
    "spark.sql.session.timeZone", "UTC").config("spark.ui.showConsoleProgress", "false")
if "jvm" in mode:
    b = b.config("spark.driver.extraJavaOptions", "-Duser.timezone=UTC")
if "env" in mode:
    os.environ["TZ"] = "UTC"
s = b.getOrCreate()
s.sparkContext.setLogLevel("ERROR")
s.range(3).select(F.col("id").cast("string").alias("x")).show()
print("MODE", mode, "JVM_TZ", s.sparkContext._jvm.java.util.TimeZone.getDefault().getID())
s.stop()
