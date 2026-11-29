"""
Version HDFS des 8 requetes SQL : lit le Parquet nettoye DANS HDFS et ecrit les resultats DANS HDFS.
N'utilise pas pandas (non necessaire dans l'image Docker de Spark).

Lit   : hdfs://namenode:9000/data/clean/reviews_100k   (--input)
Ecrit : hdfs://namenode:9000/data/results/sql/<requete>/part-*.csv   (--output)
Lance (depuis la racine du depot, cluster Hadoop demarre) :
  docker run --rm --network tp-hadoop_default -v "D:\\BigDataProject:/project" \
    -v "D:\\BigDataProject\\config\\hadoop:/opt/spark/conf" -e HADOOP_CONF_DIR=/opt/spark/conf \
    apache/spark:3.5.9-python3 python3 /project/sql/run_queries_hdfs.py
Test hors HDFS : python sql/run_queries_hdfs.py --input handoff/reviews_100k --output sql/results_hdfs_test
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_queries import QUERIES  # memes requetes que la version locale  # noqa: E402

from pyspark.sql import SparkSession  # noqa: E402
from pyspark.sql import functions as F  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="hdfs://namenode:9000/data/clean/reviews_100k")
    ap.add_argument("--output", default="hdfs://namenode:9000/data/results/sql")
    args = ap.parse_args()

    spark = (SparkSession.builder.master("local[2]").appName("YelpSQLQueriesHDFS")
             .config("spark.sql.shuffle.partitions", "8").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")

    df = spark.read.parquet(args.input)
    print("Source :", args.input, "| nombre d'avis :", df.count())
    ts = F.to_timestamp("date")
    df = (df.withColumn("annee", F.year(ts)).withColumn("mois", F.month(ts))
            .withColumn("nb_mots", F.size(F.split(F.trim("text"), r"\s+")))
            .withColumn("sentiment", F.when(F.col("stars") <= 2, "negatif")
                        .when(F.col("stars") == 3, "neutre").otherwise("positif")))
    df.createOrReplaceTempView("avis")

    base = args.output.rstrip("/")
    for name, query in QUERIES.items():
        out = f"{base}/{name}"
        (spark.sql(query).coalesce(1).write.mode("overwrite").option("header", "true").csv(out))
        print("OK", name, "->", out)
    print("\nTermine :", len(QUERIES), "requetes ecrites dans", base)
    spark.stop()


if __name__ == "__main__":
    main()
