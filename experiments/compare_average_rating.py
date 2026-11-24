from pathlib import Path
from decimal import Decimal

BASE_DIR = Path(__file__).parent

def load_results(filename):
    results = {}

    with (BASE_DIR / filename).open("r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split("\t")

            if len(parts) != 3:
                continue

            business_id = parts[0]
            review_count = int(parts[1])
            avg_stars = Decimal(parts[2]).quantize(Decimal("0.000001"))

            results[business_id] = (review_count, avg_stars)

    return results


mr = load_results("average_rating_mapreduce.tsv")
spark = load_results("average_rating_spark.tsv")

all_businesses = set(mr) | set(spark)

missing_mr = set(spark) - set(mr)
missing_spark = set(mr) - set(spark)

differences = []

for business_id in all_businesses:
    mr_result = mr.get(business_id)
    spark_result = spark.get(business_id)

    if mr_result != spark_result:
        differences.append((business_id, mr_result, spark_result))

print("=== AVERAGE RATING COMPARISON ===")
print(f"MapReduce businesses : {len(mr)}")
print(f"Spark businesses     : {len(spark)}")
print(f"Businesses compared  : {len(all_businesses)}")
print(f"Missing in MapReduce : {len(missing_mr)}")
print(f"Missing in Spark     : {len(missing_spark)}")
print(f"Mismatches           : {len(differences)}")

if differences:
    print("\nFirst 20 differences:")
    for business_id, mr_result, spark_result in differences[:20]:
        print(f"{business_id}: MR={mr_result}, Spark={spark_result}")
else:
    print("\nSUCCESS: All business counts and average ratings match!")