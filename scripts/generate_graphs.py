import csv, os, statistics
import matplotlib.pyplot as plt
from collections import defaultdict
from decimal import Decimal
CSV = "experiments/results.csv"
OUT = "reports/figures"
os.makedirs(OUT, exist_ok=True)
groups = defaultdict(list)
with open(CSV, newline="", encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        value = float(Decimal(r["secondes"].replace(",", ".")))
        groups[(r["experience"], r["volume"], r["configuration"])].append(value)
med = {k: statistics.median(v) for k, v in groups.items()}
volumes = ["10k", "50k", "100k"]
def save(name):
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, name), dpi=300, bbox_inches="tight")
    plt.close()
    print("Created:", os.path.join(OUT, name))
plt.figure(figsize=(8,5))
y = [med[("E1_Scaling", v, "local[2]")] for v in volumes]
plt.plot(volumes, y, marker="o", linewidth=2, label="Spark local[2]")
plt.title("E1 - Spark execution time vs data volume")
plt.xlabel("Dataset size")
plt.ylabel("Median execution time (seconds)")
plt.grid(True, alpha=.3)
plt.legend()
save("E1_spark_scaling.png")
plt.figure(figsize=(8,5))
configs = ["local[1]", "local[2]", "local[4]"]
y = [med[("E2_Parallelism", "100k", c)] if c != "local[2]" else med[("E1_Scaling", "100k", c)] for c in configs]
plt.bar(configs, y)
plt.title("E2 - Impact of Spark parallelism (100k reviews)")
plt.xlabel("Spark configuration")
plt.ylabel("Median execution time (seconds)")
plt.grid(axis="y", alpha=.3)
save("E2_spark_parallelism.png")
plt.figure(figsize=(8,5))
mr = [med[("E3_MapReduce_WordCount", v, "Hadoop_Streaming")] for v in volumes]
sp = [med[("E3_Spark_WordCount", v, "Spark_local[2]")] for v in volumes]
plt.plot(volumes, mr, marker="o", label="Hadoop MapReduce")
plt.plot(volumes, sp, marker="o", label="Apache Spark")
plt.title("E3 - Word Count: MapReduce vs Spark")
plt.xlabel("Dataset size")
plt.ylabel("Median end-to-end time (seconds)")
plt.grid(True, alpha=.3)
plt.legend()
save("E3_wordcount_comparison.png")
plt.figure(figsize=(8,5))
mr = [med[("E4_MapReduce_AverageRating", v, "Hadoop_Streaming")] for v in volumes]
sp = [med[("E5_Spark_AverageRating", v, "Spark_local[2]")] for v in volumes]
plt.plot(volumes, mr, marker="o", label="Hadoop MapReduce")
plt.plot(volumes, sp, marker="o", label="Apache Spark")
plt.title("E4/E5 - Average Rating: MapReduce vs Spark")
plt.xlabel("Dataset size")
plt.ylabel("Median end-to-end time (seconds)")
plt.grid(True, alpha=.3)
plt.legend()
save("E4_E5_average_rating_comparison.png")
print("\\nAll 4 graphs generated successfully.")
