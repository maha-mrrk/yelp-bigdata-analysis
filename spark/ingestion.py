
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, trim

INPUT_PATH = "hdfs://namenode:9000/data/raw/reviews_100k.json"
OUTPUT_PATH = "hdfs://namenode:9000/data/clean/reviews_100k"

def main():
    spark = (
        SparkSession.builder
        .appName("YelpDataIngestion")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    print("\n=== YELP DATA INGESTION ===")

    reviews = spark.read.json(INPUT_PATH)

    initial_count = reviews.count()
    print(f"Initial reviews: {initial_count}")

    clean_reviews = (
        reviews
        .filter(col("review_id").isNotNull())
        .filter(col("business_id").isNotNull())
        .filter(col("user_id").isNotNull())
        .filter(col("stars").between(1, 5))
        .filter(col("text").isNotNull())
        .filter(trim(col("text")) != "")
    )

    final_count = clean_reviews.count()
    rejected_count = initial_count - final_count

    print(f"Clean reviews: {final_count}")
    print(f"Rejected reviews: {rejected_count}")

    clean_reviews.write.mode("overwrite").parquet(OUTPUT_PATH)

    print(f"Parquet saved to: {OUTPUT_PATH}")

    print("\n=== SAMPLE CLEAN REVIEWS ===")
    clean_reviews.select(
        "review_id", "business_id", "stars", "text"
    ).show(5, truncate=60)

    spark.stop()

if __name__ == "__main__":
    main()
