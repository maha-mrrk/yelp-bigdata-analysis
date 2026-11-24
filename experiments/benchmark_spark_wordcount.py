
import csv
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, explode, lower, regexp_replace, split

ROOT = Path("/project")
CSV_FILE = ROOT / "experiments" / "results.csv"
HDFS = "hdfs://namenode:9000/data/benchmarks/parquet_"

def worker(volume, master):
    spark = (
        SparkSession.builder
        .appName("BenchmarkWordCount")
        .master(master)
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    start = time.perf_counter()

    reviews = spark.read.parquet(HDFS + volume)
    result = (
        reviews.select(
            explode(
                split(
                    regexp_replace(lower(col("text")), r"[^a-z]+", " "),
                    r"\s+"
                )
            ).alias("word")
        )
        .filter(col("word") != "")
        .groupBy("word")
        .count()
    )

    words = result.count()
    elapsed = time.perf_counter() - start

    print(f"RESULT: {volume}, {master}, {words} words, {elapsed:.3f}s")
    spark.stop()
    return elapsed


def main():
    if "--worker" in sys.argv:
        volume = sys.argv[sys.argv.index("--volume") + 1]
        master = sys.argv[sys.argv.index("--master") + 1]
        worker(volume, master)
        return

    CSV_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_header = not CSV_FILE.exists()

    with CSV_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow([
                "experience", "volume", "configuration",
                "run", "secondes", "date"
            ])

    tests = [
        ("E1_Scaling", v, "local[2]")
        for v in ["10k", "50k", "100k"]
    ] + [
        ("E2_Parallelism", "100k", master)
        for master in ["local[1]", "local[4]"]
    ]

    for experience, volume, master in tests:
        print(f"\n=== {experience}: {volume}, {master} ===")

        for run in range(4):
            label = "warm-up" if run == 0 else str(run)

            command = [
                sys.executable, __file__, "--worker",
                "--volume", volume, "--master", master
            ]

            result = subprocess.run(
                command, capture_output=True, text=True
            )

            if result.returncode != 0:
                print(result.stderr)
                raise RuntimeError("Benchmark execution failed")

            line = next(
                x for x in result.stdout.splitlines()
                if x.startswith("RESULT:")
            )
            seconds = float(line.split(",")[-1].replace("s", "").strip())

            print(f"{label}: {seconds:.3f}s")

            if run > 0:
                with CSV_FILE.open(
                    "a", newline="", encoding="utf-8"
                ) as f:
                    csv.writer(f).writerow([
                        experience, volume, master, run,
                        round(seconds, 3),
                        datetime.now().isoformat(timespec="seconds")
                    ])

    print(f"\nALL BENCHMARKS COMPLETED: {CSV_FILE}")


if __name__ == "__main__":
    main()
