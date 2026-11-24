from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("ExportWordCount").getOrCreate()
spark.sparkContext.setLogLevel("WARN")

df = spark.read.parquet("hdfs://namenode:9000/data/results/wordcount_spark")

df.coalesce(1).write.mode("overwrite").option("sep", "\t").csv(
    "hdfs://namenode:9000/data/results/wordcount_spark_tsv"
)

spark.stop()