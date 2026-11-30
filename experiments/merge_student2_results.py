"""
Ajoute les mesures de Student 2 (experiments/results_student2_for_merge.csv) a experiments/results.csv.
Ne touche pas aux lignes existantes ; saute les experiences deja presentes (relance sans risque).
Lance : python experiments/merge_student2_results.py   (depuis la racine du depot)
"""
import csv
import os
import sys

SRC = "experiments/results_student2_for_merge.csv"
DST = "experiments/results.csv"
COLS = ["experience", "volume", "configuration", "run", "secondes", "date"]

with open(SRC, newline="", encoding="utf-8-sig") as f:
    new_rows = list(csv.DictReader(f))

existing = set()
if os.path.exists(DST):
    with open(DST, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLS:
            sys.exit(f"Colonnes inattendues dans {DST}: {reader.fieldnames} (attendu {COLS})")
        existing = {r["experience"] for r in reader}
    with open(DST, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(size - 2, 0))
        needs_newline = size > 0 and not f.read().endswith((b"\n", b"\r"))
else:
    needs_newline = False

to_add = [r for r in new_rows if r["experience"] not in existing]
with open(DST, "a", newline="", encoding="utf-8") as f:
    if needs_newline:
        f.write("\r\n")
    w = csv.writer(f)
    if not os.path.exists(DST) or os.path.getsize(DST) == 0:
        w.writerow(COLS)
    for r in to_add:
        w.writerow([r[c] for c in COLS])
skipped = {r["experience"] for r in new_rows} & existing
print(f"{len(to_add)} lignes ajoutees a {DST}" + (f" ; deja presentes (ignorees) : {sorted(skipped)}" if skipped else ""))
