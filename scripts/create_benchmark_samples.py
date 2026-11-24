
import json
from pathlib import Path
from contextlib import ExitStack

PROJECT_DIR = Path(__file__).resolve().parents[1]

SOURCE_FILE = PROJECT_DIR / "dataset" / "sample" / "reviews_100k.json"
OUTPUT_DIR = PROJECT_DIR / "dataset" / "sample" / "benchmarks"

SIZES = [10_000, 50_000, 100_000]


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    outputs = {
        size: OUTPUT_DIR / f"reviews_{size // 1000}k.json"
        for size in SIZES
    }

    with ExitStack() as stack:
        source = stack.enter_context(
            SOURCE_FILE.open("r", encoding="utf-8")
        )

        writers = {
            size: stack.enter_context(
                path.open("w", encoding="utf-8")
            )
            for size, path in outputs.items()
        }

        total = 0

        for line in source:
            json.loads(line)  # Validate each JSON record
            total += 1

            for size, writer in writers.items():
                if total <= size:
                    writer.write(line)

    if total != 100_000:
        raise ValueError(
            f"Expected 100000 reviews, but found {total}"
        )

    print("\n=== BENCHMARK DATASETS ===")

    for size, path in outputs.items():
        print(
            f"{size:>6} reviews | "
            f"{path.stat().st_size / (1024**2):.2f} MB | "
            f"{path}"
        )

    print("\nSUCCESS: All benchmark datasets created.")


if __name__ == "__main__":
    main()
