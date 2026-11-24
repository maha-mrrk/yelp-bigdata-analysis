from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, avg, round

INPUT_PATH = "hdfs://namenode:9000/data/clean/reviews_100k"
OUTPUT_PATH = "hdfs://namenode:9000/data/results/average_rating_spark"
OUTPUT_TSV = "hdfs://namenode:9000/data/results/average_rating_spark_tsv"


def main():
    spark = (
        SparkSession.builder
        .appName("YelpAverageRating")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    reviews = spark.read.parquet(INPUT_PATH)

    result = (
        reviews
        .groupBy("business_id")
        .agg(
            count("*").alias("review_count"),
            round(avg(col("stars")), 6).alias("avg_stars")
        )
    )

    # Save the result in Parquet
    result.write.mode("overwrite").parquet(OUTPUT_PATH)

    # Save a TSV copy for comparison with MapReduce
    result.coalesce(1).write.mode("overwrite") \
        .option("sep", "\t") \
        .csv(OUTPUT_TSV)

    print("\n=== AVERAGE RATING RESULTS ===")
    result.show(20, truncate=False)

    print("Number of businesses:", result.count())

    spark.stop()


if __name__ == "__main__":
    main()