"""Set the JVM timezone programmatically (no extraJavaOptions) and verify parsing."""
import sys

from pyspark.sql import SparkSession
import pyspark.sql.functions as F

b = (SparkSession.builder.master("local[2]").appName("iso3")
     .config("spark.sql.session.timeZone", "UTC")
     .config("spark.ui.showConsoleProgress", "false"))
s = b.getOrCreate()
s.sparkContext.setLogLevel("ERROR")
jvm = s.sparkContext._jvm
jvm.java.util.TimeZone.setDefault(jvm.java.util.TimeZone.getTimeZone("UTC"))
print("JVM", jvm.java.util.TimeZone.getDefault().getID())
df = s.createDataFrame([("2024-01-01 00:00:00",)], ["x"]).select(
    F.to_timestamp("x", "yyyy-MM-dd HH:mm:ss").alias("ts"))
df.show(truncate=False)
pdf = df.toPandas()
print("PANDAS", pdf["ts"].iloc[0])
s.stop()
