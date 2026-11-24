#!/usr/bin/env python3

import sys

current_business = None
total_stars = 0.0
review_count = 0

def emit_result(business_id, total, count):
    if count > 0:
        average = total / count
        print(f"{business_id}\t{count}\t{average:.6f}")

for line in sys.stdin:
    try:
        business_id, stars = line.strip().split("\t")
        stars = float(stars)

        if current_business is None:
            current_business = business_id

        if business_id != current_business:
            emit_result(current_business, total_stars, review_count)

            current_business = business_id
            total_stars = 0.0
            review_count = 0

        total_stars += stars
        review_count += 1

    except (ValueError, IndexError):
        continue

if current_business is not None:
    emit_result(current_business, total_stars, review_count)