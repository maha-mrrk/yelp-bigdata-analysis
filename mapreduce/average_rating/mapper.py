#!/usr/bin/env python3

import sys
import json

for line in sys.stdin:
    try:
        review = json.loads(line)

        business_id = review.get("business_id")
        stars = review.get("stars")

        if not business_id or stars is None:
            continue

        stars = float(stars)

        if not 1 <= stars <= 5:
            continue

        print(f"{business_id}\t{stars}")

    except (json.JSONDecodeError, TypeError, ValueError):
        continue