"""
Lit   : Parquet des avis nettoyes (--input, defaut handoff/reviews_100k)
Ecrit : 9 CSV de resultats dans --output (defaut sql/results)
Lance : python sql/run_queries.py
        python sql/run_queries.py --input hdfs://namenode:9000/data/clean/reviews_100k --output sql/results
"""
import argparse
import os
import sys

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

os.environ.setdefault("PYSPARK_PYTHON", sys.executable)


QUERIES = {
    "q1_avis_par_annee_mois": """
        SELECT annee, mois, COUNT(*) AS nb_avis
        FROM avis GROUP BY annee, mois ORDER BY annee, mois
    """,
    "q2_distribution_notes": """
        SELECT CAST(stars AS INT) AS stars, COUNT(*) AS nb_avis,
               ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pourcentage
        FROM avis GROUP BY stars ORDER BY stars
    """,
    "q3_note_moyenne_par_annee": """
        SELECT annee, COUNT(*) AS nb_avis, ROUND(AVG(stars), 4) AS note_moyenne
        FROM avis GROUP BY annee ORDER BY annee
    """,
    "q4_longueur_moyenne_par_note": """
        SELECT CAST(stars AS INT) AS stars,
               ROUND(AVG(nb_mots), 2) AS longueur_moyenne_mots,
               ROUND(AVG(LENGTH(text)), 2) AS longueur_moyenne_chars
        FROM avis GROUP BY stars ORDER BY stars
    """,
    "q5_top10_entreprises_nb_avis": """
        SELECT business_id, COUNT(*) AS nb_avis, ROUND(AVG(stars), 4) AS note_moyenne
        FROM avis GROUP BY business_id
        ORDER BY nb_avis DESC, business_id LIMIT 10
    """,
    "q6a_top10_meilleures_entreprises": """
        SELECT business_id, COUNT(*) AS nb_avis, ROUND(AVG(stars), 4) AS note_moyenne
        FROM avis GROUP BY business_id HAVING COUNT(*) >= 50
        ORDER BY note_moyenne DESC, nb_avis DESC, business_id LIMIT 10
    """,
    "q6b_top10_moins_bonnes_entreprises": """
        SELECT business_id, COUNT(*) AS nb_avis, ROUND(AVG(stars), 4) AS note_moyenne
        FROM avis GROUP BY business_id HAVING COUNT(*) >= 50
        ORDER BY note_moyenne ASC, nb_avis DESC, business_id LIMIT 10
    """,
    "q7_sentiment_par_mois": """
        SELECT annee, mois,
               COUNT(*) AS nb_avis,
               ROUND(100.0 * SUM(CASE WHEN sentiment = 'positif' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_positif,
               ROUND(100.0 * SUM(CASE WHEN sentiment = 'neutre'  THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_neutre,
               ROUND(100.0 * SUM(CASE WHEN sentiment = 'negatif' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_negatif
        FROM avis GROUP BY annee, mois ORDER BY annee, mois
    """,
    "q8a_utilite_par_note": """
        SELECT CAST(stars AS INT) AS stars, COUNT(*) AS nb_avis,
               SUM(useful) AS total_votes_utiles,
               ROUND(AVG(useful), 4) AS moyenne_votes_utiles,
               MAX(useful) AS max_votes_utiles
        FROM avis GROUP BY stars ORDER BY stars
    """,
    "q8b_top3_avis_utiles_par_note": """
        SELECT stars, rang, review_id, useful, SUBSTR(text, 1, 200) AS extrait
        FROM (
            SELECT CAST(stars AS INT) AS stars, review_id, useful, text,
                   ROW_NUMBER() OVER (PARTITION BY stars ORDER BY useful DESC, review_id) AS rang
            FROM avis
        ) t WHERE rang <= 3 ORDER BY stars, rang
    """,
}


def read_reviews(spark, path):
    """Lit le Parquet avec Spark ; sous Windows sans winutils/hadoop.dll, repli sur pandas + pyarrow."""
    try:
        return spark.read.parquet(path)
    except Exception as e:  # noqa: BLE001
        if "PATH_NOT_FOUND" in str(e):
            raise
        print("[INFO] Lecture Parquet par Spark impossible (Windows sans winutils) -> lecture via pandas")
        import pandas as _pd
        return spark.createDataFrame(_pd.read_parquet(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="handoff/reviews_100k")
    ap.add_argument("--output", default="sql/results")
    args = ap.parse_args()
    os.makedirs(args.output, exist_ok=True)

    spark = (SparkSession.builder.master("local[2]").appName("YelpSQLQueries")
             .config("spark.driver.memory", "2g")
             .config("spark.sql.shuffle.partitions", "8")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")

    df = read_reviews(spark, args.input)
    print("Nombre d'avis :", df.count())
    df.printSchema()

    ts = F.to_timestamp("date")
    df = (df.withColumn("annee", F.year(ts))
            .withColumn("mois", F.month(ts))
            .withColumn("nb_mots", F.size(F.split(F.trim("text"), r"\s+")))
            .withColumn("sentiment",
                        F.when(F.col("stars") <= 2, "negatif")
                         .when(F.col("stars") == 3, "neutre")
                         .otherwise("positif")))
    df.createOrReplaceTempView("avis")

    for name, query in QUERIES.items():
        print(f"\n--- {name} ---")
        res = spark.sql(query)
        res.show(10, truncate=60)
        res.toPandas().to_csv(os.path.join(args.output, f"{name}.csv"), index=False)

    print(f"\nTermine : {len(QUERIES)} CSV dans {args.output}/")
    spark.stop()


if __name__ == "__main__":
    main()
