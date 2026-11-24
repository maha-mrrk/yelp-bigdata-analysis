
#!/usr/bin/env python3

import sys
import json
import re
from collections import Counter

def tokenize(text):
    """Normalize review text and extract words."""
    text = text.lower()
    return re.findall(r"[a-z]+", text)

for line in sys.stdin:
    try:
        review = json.loads(line)
        text = review.get("text", "")

        if not isinstance(text, str):
            continue

        words = tokenize(text)

        for word in words:
            print(f"{word}\t1")

    except (json.JSONDecodeError, TypeError):
        continue
