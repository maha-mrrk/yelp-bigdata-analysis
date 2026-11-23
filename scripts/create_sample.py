import json
from pathlib import Path

PROJECT_DIR = Path(r"D:\BigDataProject")

INPUT_FILE = PROJECT_DIR / "dataset" / "raw" / "yelp_academic_dataset_review.json"
OUTPUT_FILE = PROJECT_DIR / "dataset" / "sample" / "reviews_100k.json"

SAMPLE_SIZE = 100_000

valid_count = 0
invalid_count = 0

with INPUT_FILE.open("r", encoding="utf-8") as source, \
     OUTPUT_FILE.open("w", encoding="utf-8") as output:

    for line_number, line in enumerate(source, start=1):
        try:
            review = json.loads(line)
            output.write(json.dumps(review, ensure_ascii=False) + "\n")
            valid_count += 1

        except json.JSONDecodeError:
            invalid_count += 1

        if valid_count >= SAMPLE_SIZE:
            break

print(f"Valid reviews: {valid_count}")
print(f"Invalid lines: {invalid_count}")
print(f"Output: {OUTPUT_FILE}")
print(f"Output size: {OUTPUT_FILE.stat().st_size / (1024**2):.2f} MB")