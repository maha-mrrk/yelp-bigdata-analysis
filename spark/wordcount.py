
import re
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, explode, split, lower, regexp_replace

INPUT_PATH = "hdfs://namenode:9000/data/clean/reviews_100k"
OUTPUT_PATH = "hdfs://namenode:9000/data/results/wordcount_spark"

def main():
    spark = (
        SparkSession.builder
        .appName("YelpWordCount")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    reviews = spark.read.parquet(INPUT_PATH)

    words = (
        reviews
        .select(
            explode(
                split(
                    regexp_replace(lower(col("text")), r"[^a-z]+", " "),
                    r"\s+"
                )
            ).alias("word")
        )
        .filter(col("word") != "")
    )

    result = (
        words
        .groupBy("word")
        .count()
        .orderBy(col("count").desc())
    )

    result.write.mode("overwrite").parquet(OUTPUT_PATH)

    print("\n=== TOP 20 WORDS ===")
    result.show(20, truncate=False)

    spark.stop()

if __name__ == "__main__":
    main()
