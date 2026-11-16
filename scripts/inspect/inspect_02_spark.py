"""inspect_02_spark.py -- schema, range, 2024 count, sensors, nulls, duplicates.

Usage: python scripts/inspect/inspect_02_spark.py data/raw/traffic_data_2024.csv
Read-only: never writes into the raw folder.
"""
import sys

sys.path.append(".")
from pyspark.sql import functions as F  # noqa: E402
from config.settings import COL  # noqa: E402
from src.common import get_spark  # noqa: E402


def main(path: str) -> None:
    spark = get_spark("gomo-inspect")
    rd = spark.read
    df = (rd.parquet(path) if path.lower().endswith(".parquet")
          else rd.option("header", True).option("inferSchema", True)
          .option("timestampFormat", "yyyy-MM-dd HH:mm:ss")
          .csv(path))
    print("== inferred schema ==")
    df.printSchema()
    print("== first 5 rows ==")
    df.show(5, truncate=False)

    df = df.withColumn("_ts", F.to_timestamp(F.col(COL["ts"])))
    bad = df.filter(F.col("_ts").isNull() & F.col(COL["ts"]).isNotNull()).count()
    print("unparsable timestamps:", bad)
    df.agg(F.min("_ts").alias("min_ts"), F.max("_ts").alias("max_ts")).show(truncate=False)

    d24 = df.filter(F.year("_ts") == 2024).cache()
    print("2024 rows   :", d24.count())
    print("2024 sensors:", d24.select(COL["sensor"]).distinct().count())
    print("== rows per month ==")
    d24.groupBy(F.month("_ts").alias("month")).count().orderBy("month").show(12)

    print("== null counts ==")
    d24.select([F.sum(F.col(c).isNull().cast("int")).alias(c) for c in d24.columns]).show(truncate=False)

    print("== duplicate (sensor, ts) ==")
    print(d24.count() - d24.dropDuplicates([COL["sensor"], "_ts"]).count())

    num = [c for c, t in d24.dtypes if t in ("int", "bigint", "double", "float")]
    print("== numeric profile ==")
    d24.select(num).summary("min", "1%", "25%", "50%", "75%", "99%", "max").show(truncate=False)

    print("== distinct values of flag columns ==")
    for c, t in d24.dtypes:
        if c in (COL.get("err"), COL.get("interp")):
            d24.groupBy(c).count().orderBy(F.desc("count")).show(20, truncate=False)

    d24.unpersist()
    spark.stop()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/raw/traffic_data_2024.csv")
