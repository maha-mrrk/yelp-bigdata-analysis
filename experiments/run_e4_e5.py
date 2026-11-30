"""
E6 (plan : E4) : pandas contre Spark (comptage de mots + note moyenne par entreprise), temps et pic memoire.
E7 (plan : E5) : formats de fichiers JSON / CSV / Parquet (taille sur disque + lecture + note moyenne par annee).

Protocole : 1 lancement de chauffe ecarte, 3 lancements mesures, mediane.
Lit   : Parquet des avis nettoyes (--input)
Ecrit : experiments/results_student2_e4_e5.csv  (detail : mediane, memoire, ...)
        experiments/results_student2_for_merge.csv (colonnes de results.csv de Student 1 :
        experience,volume,configuration,run,secondes,date)
        --append-results ajoute aussi ces lignes a experiments/results.csv
Lance : python experiments/run_e4_e5.py            (ajouter --volumes 10000 50000 100000)
Memoire : pic de RSS (Mo) du processus Python + ses enfants (JVM Spark incluse), echantillonne
          toutes les 50 ms avec psutil -> comparaison honnete pandas / Spark.
"""
import argparse
import os
import re
import shutil
import statistics
import sys
import threading
import time
from collections import Counter
from datetime import date

import pandas as pd
import psutil
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
WORD = re.compile(r"[a-z]+")


class PeakMemory:
    """Echantillonne la RSS (processus + enfants) pendant un bloc `with`."""
    def __enter__(self):
        self.proc, self.peak, self._stop = psutil.Process(), 0, threading.Event()
        self.base = self._rss()
        self.t = threading.Thread(target=self._loop, daemon=True)
        self.t.start()
        return self

    def _rss(self):
        try:
            return (self.proc.memory_info().rss +
                    sum(c.memory_info().rss for c in self.proc.children(recursive=True))) / 2**20
        except psutil.Error:
            return 0.0

    def _loop(self):
        while not self._stop.is_set():
            self.peak = max(self.peak, self._rss())
            time.sleep(0.05)

    def __exit__(self, *a):
        self._stop.set()
        self.t.join()
        self.peak = max(self.peak, self._rss())


def measure(fn, *args):
    fn(*args)                                   # chauffe (ecartee)
    times, peaks = [], []
    for _ in range(3):
        with PeakMemory() as pm:
            t0 = time.perf_counter()
            fn(*args)
            times.append(time.perf_counter() - t0)
        peaks.append(pm.peak)
    return [round(t, 4) for t in times], round(statistics.median(times), 4), round(statistics.median(peaks), 1)


def dir_size_mb(path):
    return round(sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(path) for f in fs) / 2**20, 2)


# ----- E4 : jobs -----
def pandas_job(pdf):
    counts = Counter()
    for t in pdf["text"].str.lower():
        counts.update(WORD.findall(t))
    avg = pdf.groupby("business_id")["stars"].agg(["count", "mean"])
    return len(counts), len(avg)


def spark_job(sdf):
    words = (sdf.select(F.explode(F.split(F.lower("text"), "[^a-z]+")).alias("w"))
                .filter(F.col("w") != "").groupBy("w").count())
    n_words = words.count()
    n_biz = sdf.groupBy("business_id").agg(F.avg("stars"), F.count("*")).count()
    return n_words, n_biz


# ----- E5 : ecriture / lecture -----
def write_format(spark, pdf, sdf, fmt, path):
    """Ecriture par Spark ; repli sur pandas si Spark ne sait pas ecrire (Windows sans winutils)."""
    shutil.rmtree(path, ignore_errors=True)
    try:
        if fmt == "json":
            sdf.coalesce(1).write.json(path)
        elif fmt == "csv":
            sdf.coalesce(1).write.option("header", "true").csv(path)
        else:
            sdf.coalesce(1).write.parquet(path)
        return "spark"
    except Exception as e:  # noqa: BLE001
        print(f"[AVERTISSEMENT] ecriture Spark {fmt} impossible ({str(e)[:80]}) -> repli pandas")
        shutil.rmtree(path, ignore_errors=True)
        os.makedirs(path)
        if fmt == "json":
            pdf.to_json(f"{path}/part-0.json", orient="records", lines=True)
        elif fmt == "csv":
            pdf.to_csv(f"{path}/part-0.csv", index=False)
        else:
            pdf.to_parquet(f"{path}/part-0.parquet", index=False)
        return "pandas"


def read_df(spark, fmt, path, writer="spark"):
    if fmt == "json":
        return spark.read.json(path)
    if fmt == "csv":
        r = (spark.read.option("header", "true").option("multiLine", "true").option("inferSchema", "true"))
        if writer == "pandas":              # pandas double les guillemets ; Spark les echappe avec \
            r = r.option("escape", '"')
        return r.csv(path)
    return spark.read.parquet(path)


def read_and_aggregate(spark, fmt, path, writer="spark"):
    d = read_df(spark, fmt, path, writer)
    out = (d.withColumn("annee", F.year(F.to_timestamp("date")))
            .groupBy("annee").agg(F.avg(F.col("stars").cast("double")).alias("m")).collect())
    return len(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="handoff/reviews_100k")
    ap.add_argument("--tmp", default="handoff/tmp_formats")
    ap.add_argument("--volumes", type=int, nargs="+", default=[10000, 50000, 100000])
    ap.add_argument("--output", default="experiments/results_student2_e4_e5.csv")
    ap.add_argument("--skip-e6", action="store_true",
                    help="ne lance que E7 (formats de fichiers)")
    ap.add_argument("--skip-e7", action="store_true",
                    help="ne lance que E6 (utile sous Windows sans winutils)")
    ap.add_argument("--append-results", action="store_true",
                    help="ajoute aussi les lignes a experiments/results.csv")
    a = ap.parse_args()

    spark = (SparkSession.builder.master("local[2]").appName("YelpE4E5")
             .config("spark.driver.memory", "2g")
             .config("spark.sql.shuffle.partitions", "8").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    today = str(date.today())
    full_pdf = pd.read_parquet(a.input)
    rec = []

    if not a.skip_e6:
        # ---------- E4 ----------
        for n in a.volumes:
            pdf = full_pdf.iloc[:n].reset_index(drop=True)
            sdf = spark.createDataFrame(pdf).cache()
            sdf.count()                                  # donnees en memoire avant mesure
            for name, fn, data in [("pandas", pandas_job, pdf), ("Spark_local[2]", spark_job, sdf)]:
                times, med, peak = measure(fn, data)
                print(f"E6 {n:>7} {name:<15} mediane={med:>8.3f}s  pic_memoire={peak:>8.1f} Mo")
                for i, t in enumerate(times, 1):
                    rec.append(dict(experience="E6_Pandas_vs_Spark", volume=f"{n // 1000}k", configuration=name, run=i,
                                    secondes=t, date=today, mediane_s=med, pic_memoire_mo=peak, taille_disque_mo=None))
            sdf.unpersist()

    if not a.skip_e7:
        # ---------- E5 ----------
        n = max(a.volumes)
        pdf = full_pdf.iloc[:n].reset_index(drop=True)
        sdf = spark.createDataFrame(pdf)
        os.makedirs(a.tmp, exist_ok=True)
        for fmt in ["json", "csv", "parquet"]:
            path = os.path.join(a.tmp, f"data_{fmt}")
            writer = write_format(spark, pdf, sdf, fmt, path)
            size = dir_size_mb(path)
            n_rows = read_df(spark, fmt, path, writer).count()
            assert n_rows == n, f"{fmt}: {n_rows} lignes relues au lieu de {n}"
            n_years = read_and_aggregate(spark, fmt, path, writer)
            times, med, _ = measure(read_and_aggregate, spark, fmt, path, writer)
            print(f"E7 {fmt:<8} taille={size:>8.2f} Mo  mediane={med:>7.3f}s  (lignes relues={n_rows}, ecrit par {writer})")
            for i, t in enumerate(times, 1):
                rec.append(dict(experience="E7_File_Formats", volume=f"{n // 1000}k", configuration=fmt, run=i,
                                secondes=t, date=today, mediane_s=med, pic_memoire_mo=None, taille_disque_mo=size))
        shutil.rmtree(a.tmp, ignore_errors=True)

    new = pd.DataFrame(rec)
    out = new
    if os.path.exists(a.output):     # ne pas ecraser les mesures deja presentes (ex. E6 puis E7)
        prev = pd.read_csv(a.output)
        out = pd.concat([prev[~prev.experience.isin(new.experience.unique())], new], ignore_index=True)
    out.to_csv(a.output, index=False)
    merge_cols = ["experience", "volume", "configuration", "run", "secondes", "date"]
    merge_path = os.path.join(os.path.dirname(a.output), "results_student2_for_merge.csv")
    out[merge_cols].to_csv(merge_path, index=False)
    if a.append_results:
        target = os.path.join(os.path.dirname(a.output), "results.csv")
        new[merge_cols].to_csv(target, mode="a", index=False, header=not os.path.exists(target))
        print("Lignes ajoutees a", target)
    print("Ecrit :", a.output, "et", merge_path)
    spark.stop()


if __name__ == "__main__":
    main()