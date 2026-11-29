"""
Classification de sentiment (LogisticRegression vs NaiveBayes) + themes LDA.

Lit   : Parquet des avis nettoyes (--input)
Ecrit : ml/results/*.csv  (+ modeles dans ml/saved_models/, ignores par Git)
Lance : python ml/train_models.py
Regles: label 0 = 1-2 etoiles, 1 = 3 etoiles, 2 = 4-5 etoiles ; seed=42 partout ;
        tokenisation [a-z]+ en minuscules (meme regle que Word Count de Student 1).
"""
import argparse
import os
import re
import sys
import time

import numpy as np
import pandas as pd
from pyspark.ml import Pipeline
from pyspark.ml.classification import LogisticRegression, NaiveBayes
from pyspark.ml.clustering import LDA
from pyspark.ml.evaluation import MulticlassClassificationEvaluator
from pyspark.ml.feature import CountVectorizer, IDF, RegexTokenizer, StopWordsRemover
from pyspark.ml.functions import vector_to_array
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
SEED = 42
NEGATIONS = {"not", "no", "never", "dont", "don", "didn", "doesn", "wasn", "isn", "won",
             "nothing", "nobody", "neither", "nor", "cannot", "couldn", "wouldn"}


def macro_f1_from_confusion(conf: pd.DataFrame) -> float:
    f1s = []
    for c in [0.0, 1.0, 2.0]:
        tp = conf[(conf.label == c) & (conf.prediction == c)]["count"].sum()
        fp = conf[(conf.label != c) & (conf.prediction == c)]["count"].sum()
        fn = conf[(conf.label == c) & (conf.prediction != c)]["count"].sum()
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * p * r / (p + r) if p + r else 0.0)
    return float(np.mean(f1s))


def evaluate(name, model, test_feat, evaluators):
    # temps d'inference : 1 lancement de chauffe ecarte + mediane de 3 lancements
    model.transform(test_feat).count()
    times = []
    for _ in range(3):
        t0 = time.perf_counter()
        n = model.transform(test_feat).count()
        times.append(time.perf_counter() - t0)
    infer = float(np.median(times))
    preds = model.transform(test_feat).select("label", "prediction", "review_id", "stars", "text", "nb_mots").cache()
    m = {k: round(ev.evaluate(preds), 4) for k, ev in evaluators.items()}
    conf = preds.groupBy("label", "prediction").count().toPandas()
    m["f1_macro"] = round(macro_f1_from_confusion(conf), 4)
    return preds, conf, m, n, infer


def cause_proposee(row):
    """Aide au rangement manuel des erreurs : a VERIFIER a la main pour le rapport."""
    words = set(re.findall(r"[a-z]+", str(row["text"]).lower()))
    if row["label"] == 1 or row["prediction"] == 1:
        return "avis a 3 etoiles / ambigu"
    if row["nb_mots"] < 25:
        return "texte trop court"
    if words & NEGATIONS:
        return "negation"
    return "ironie / autre (a lire)"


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
    ap.add_argument("--output", default="ml/results")
    ap.add_argument("--models", default="ml/saved_models")
    ap.add_argument("--stage", choices=["all", "models", "lda"], default="all")
    ap.add_argument("--sentiments", nargs="+", default=["positif", "negatif"], choices=["positif", "negatif"])
    ap.add_argument("--lda-sample", type=int, default=20000,
                    help="nb max d'avis par sentiment pour LDA (0 = tout)")
    args = ap.parse_args()
    os.makedirs(args.output, exist_ok=True)

    spark = (SparkSession.builder.master("local[2]").appName("YelpMLlibAndLDA")
             .config("spark.driver.memory", "3g")
             .config("spark.sql.shuffle.partitions", "8")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")

    df = read_reviews(spark, args.input)
    df = (df.withColumn("label", F.when(F.col("stars") <= 2, 0.0)
                                  .when(F.col("stars") == 3, 1.0).otherwise(2.0))
            .withColumn("nb_mots", F.size(F.split(F.trim("text"), r"\s+"))))

    # --- desequilibre des classes -> ponderation (weightCol) ---
    total = df.count()
    counts = {r["label"]: r["count"] for r in df.groupBy("label").count().collect()}
    print("Distribution des classes :", counts)
    pd.DataFrame([{"label": k, "nb_avis": v, "pourcentage": round(100 * v / total, 2),
                   "poids": round(total / (3.0 * v), 4)} for k, v in sorted(counts.items())]
                 ).to_csv(f"{args.output}/class_distribution.csv", index=False)
    df = df.withColumn("weight", F.when(F.col("label") == 0.0, total / (3.0 * counts[0.0]))
                                  .when(F.col("label") == 1.0, total / (3.0 * counts[1.0]))
                                  .otherwise(total / (3.0 * counts[2.0])))

    tokenizer = RegexTokenizer(inputCol="text", outputCol="tokens", pattern="[^a-z]+",
                               gaps=True, toLowercase=True, minTokenLength=2)
    remover = StopWordsRemover(inputCol="tokens", outputCol="filtered_tokens")

    if args.stage in ("all", "models"):
        train, test = df.randomSplit([0.8, 0.2], seed=SEED)
        print("train =", train.count(), "| test =", test.count())

        # --- pretraitement texte ---
        cv = CountVectorizer(inputCol="filtered_tokens", outputCol="raw_features",
                             vocabSize=10000, minDF=5)
        idf = IDF(inputCol="raw_features", outputCol="features")
        prep = Pipeline(stages=[tokenizer, remover, cv, idf]).fit(train)
        train_f = prep.transform(train).cache()
        test_f = prep.transform(test).cache()
        train_f.count()

        evaluators = {n: MulticlassClassificationEvaluator(metricName=n)
                      for n in ["accuracy", "f1", "weightedPrecision", "weightedRecall"]}
        rows, best = [], {"f1_macro": -1}

        # --- 1. Logistic Regression : 3 valeurs de regParam ---
        for reg in [0.01, 0.1, 0.3]:
            t0 = time.perf_counter()
            model = LogisticRegression(maxIter=30, regParam=reg, weightCol="weight").fit(train_f)
            train_t = time.perf_counter() - t0
            preds, conf, m, n, infer = evaluate("lr", model, test_f, evaluators)
            rows.append({"model": f"LogisticRegression (regParam={reg})", **m,
                         "train_time_s": round(train_t, 2), "infer_time_s": round(infer, 2),
                         "throughput_reviews_per_s": round(n / infer, 1), "resource": "CPU local[2]"})
            print(rows[-1])
            if m["f1_macro"] > best["f1_macro"]:
                best = {"f1_macro": m["f1_macro"], "model": model, "preds": preds, "conf": conf, "reg": reg}

        conf = best["conf"].sort_values(["label", "prediction"])
        conf.to_csv(f"{args.output}/confusion_matrix_lr.csv", index=False)
        print(f"Meilleur regParam (F1 macro) = {best['reg']}")

        # 20 avis mal classes (echantillon aleatoire reproductible)
        mis = (best["preds"].filter(F.col("label") != F.col("prediction"))
               .orderBy(F.rand(SEED)).limit(20)
               .select("review_id", "stars", "label", "prediction", "nb_mots", "text").toPandas())
        mis["cause_proposee"] = mis.apply(cause_proposee, axis=1)
        mis["cause_validee_a_la_main"] = ""
        mis.to_csv(f"{args.output}/misclassified_20_samples.csv", index=False)

        # --- 2. Naive Bayes ---
        t0 = time.perf_counter()
        nb_model = NaiveBayes(smoothing=1.0, modelType="multinomial", weightCol="weight").fit(train_f)
        train_t = time.perf_counter() - t0
        preds, conf_nb, m, n, infer = evaluate("nb", nb_model, test_f, evaluators)
        rows.append({"model": "NaiveBayes (smoothing=1.0)", **m,
                     "train_time_s": round(train_t, 2), "infer_time_s": round(infer, 2),
                     "throughput_reviews_per_s": round(n / infer, 1), "resource": "CPU local[2]"})
        conf_nb.sort_values(["label", "prediction"]).to_csv(f"{args.output}/confusion_matrix_nb.csv", index=False)
        print(rows[-1])

        comp = pd.DataFrame(rows)
        comp.to_csv(f"{args.output}/sentiment_models_comparison.csv", index=False)
        print("\n", comp.to_string(index=False))

        # --- sauvegarde des modeles (peut echouer sous Windows sans winutils : non bloquant) ---
        try:
            os.makedirs(args.models, exist_ok=True)
            prep.write().overwrite().save(f"{args.models}/prep_pipeline")
            best["model"].write().overwrite().save(f"{args.models}/best_logistic_regression")
            nb_model.write().overwrite().save(f"{args.models}/naive_bayes")
        except Exception as e:  # noqa: BLE001
            print("[AVERTISSEMENT] sauvegarde des modeles impossible :", str(e)[:200])

    # --- 3. Themes LDA : positifs et negatifs, k = 5, 8, 10 ---
    topics_rows, select_rows, example_rows = [], [], []
    for sent, lab in [("positif", 2.0), ("negatif", 0.0)]:
        if sent not in args.sentiments or args.stage == "models":
            continue
        sub = df.filter(F.col("label") == lab)
        if args.lda_sample:
            sub = sub.orderBy(F.rand(SEED)).limit(args.lda_sample)
        tok = remover.transform(tokenizer.transform(sub))
        cvm = CountVectorizer(inputCol="filtered_tokens", outputCol="lda_features",
                              vocabSize=5000, minDF=5).fit(tok)
        vec = cvm.transform(tok).cache()
        vocab = cvm.vocabulary
        for k in [5, 8, 10]:
            t0 = time.perf_counter()
            lda_model = LDA(k=k, maxIter=20, featuresCol="lda_features", seed=SEED).fit(vec)
            select_rows.append({"sentiment": sent, "k": k, "n_docs": vec.count(),
                                "log_perplexity": round(lda_model.logPerplexity(vec), 4),
                                "fit_time_s": round(time.perf_counter() - t0, 1)})
            print(select_rows[-1])
            desc = lda_model.describeTopics(10).collect()
            for r in desc:
                topics_rows.append({"sentiment": sent, "k": k, "topic_id": r["topic"],
                                    "top_10_words": ", ".join(vocab[i] for i in r["termIndices"]),
                                    "nom_du_theme_a_remplir": ""})
            if True:   # un avis exemple par theme, pour chaque k teste
                scored = (lda_model.transform(vec)
                          .withColumn("tdist", vector_to_array("topicDistribution"))
                          .select("review_id", "text", "nb_mots", "tdist").toPandas())
                scored["topic"] = scored.tdist.apply(lambda v: int(np.argmax(v)))
                scored["p"] = scored.tdist.apply(lambda v: float(np.max(v)))
                scored = scored[(scored.nb_mots >= 20) & (scored.nb_mots <= 80)]
                for t, g in scored.groupby("topic"):
                    top = g.sort_values("p", ascending=False).iloc[0]
                    example_rows.append({"sentiment": sent, "k": k, "topic_id": t,
                                         "review_id": top.review_id, "proba": round(top.p, 3),
                                         "text": top.text})
        vec.unpersist()

    def merge_save(rows, name):
        """Idempotent : remplace les lignes des sentiments recalcules, garde les autres."""
        if not rows:
            return
        path = f"{args.output}/{name}"
        new = pd.DataFrame(rows)
        if os.path.exists(path):
            old = pd.read_csv(path)
            new = pd.concat([old[~old.sentiment.isin(new.sentiment.unique())], new], ignore_index=True)
        new.sort_values(["sentiment", "k", *(["topic_id"] if "topic_id" in new else [])]).to_csv(path, index=False)

    merge_save(topics_rows, "lda_topics.csv")
    merge_save(select_rows, "lda_k_selection.csv")
    merge_save(example_rows, "lda_topic_examples.csv")
    print("Termine. Resultats dans", args.output)
    spark.stop()


if __name__ == "__main__":
    main()