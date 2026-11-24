from pathlib import Path

BASE_DIR = Path(__file__).parent

def load_counts(filename):
    counts = {}
    with (BASE_DIR / filename).open("r", encoding="utf-8") as f:
        for line in f:
            word, count = line.rstrip("\n").split("\t")
            counts[word] = int(count)
    return counts

mr = load_counts("wordcount_mapreduce.tsv")
spark = load_counts("wordcount_spark.tsv")

all_words = set(mr) | set(spark)
differences = [
    (word, mr.get(word, 0), spark.get(word, 0))
    for word in all_words
    if mr.get(word, 0) != spark.get(word, 0)
]

print(f"MapReduce unique words : {len(mr)}")
print(f"Spark unique words     : {len(spark)}")
print(f"Words compared         : {len(all_words)}")
print(f"Mismatches             : {len(differences)}")

if differences:
    print("\nFirst 20 differences:")
    for word, mr_count, spark_count in differences[:20]:
        print(f"{word}: MapReduce={mr_count}, Spark={spark_count}")
else:
    print("\nSUCCESS: All word frequencies match exactly!")