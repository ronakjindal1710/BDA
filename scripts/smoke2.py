import sys
sys.path.append(".")
from src.common import get_spark
from pyspark.sql import functions as F

s = get_spark("smoke2")
s.range(3).select(F.col("id").cast("string").alias("x")).show()
print("JVM_TZ", s.sparkContext._jvm.java.util.TimeZone.getDefault().getID())
s.stop()
