
import sys
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, avg, round

volume = sys.argv[1]
run = sys.argv[2]

input_path = f"hdfs://namenode:9000/data/benchmarks/parquet_{volume}"
output_path = f"hdfs://namenode:9000/data/benchmarks/spark_average_{volume}_run{run}"

spark = (
    SparkSession.builder
    .appName(f"AverageRating_{volume}_{run}")
    .master("local[2]")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("ERROR")

reviews = spark.read.parquet(input_path)

result = (
    reviews.groupBy("business_id")
    .agg(
        count("*").alias("review_count"),
        round(avg(col("stars")), 6).alias("avg_stars")
    )
)

result.write.mode("overwrite").option("sep", "\t").csv(output_path)

print(f"SUCCESS: {volume}, output={output_path}")

spark.stop()
