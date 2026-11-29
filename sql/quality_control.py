"""
Tableau de controle qualite (nombre de lignes avant/apres chaque regle).
Lit   : Parquet nettoye (--input)
Ecrit : sql/results/quality_control.csv
Lance : python sql/quality_control.py
Les donnees de Student 1 sont deja nettoyees : on RE-VERIFIE ici chaque regle
et on documente que 0 ligne ne doit etre supprimee.
"""
import argparse
import os

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--input", default="handoff/reviews_100k")
ap.add_argument("--output", default="sql/results/quality_control.csv")
a = ap.parse_args()

df = pd.read_parquet(a.input)
rows, cur = [], df
rows.append(("Donnees recues (Parquet de Student 1)", len(cur), 0))


def rule(name, mask_keep):
    global cur
    before = len(cur)
    cur = cur[mask_keep(cur)]
    rows.append((name, len(cur), before - len(cur)))


rule("Suppression des doublons review_id", lambda d: ~d.review_id.duplicated())
rule("Suppression des lignes sans texte (null ou vide)",
     lambda d: d.text.notna() & (d.text.str.strip() != ""))
rule("Suppression des lignes sans note", lambda d: d.stars.notna())
rule("Notes entieres comprises entre 1 et 5",
     lambda d: d.stars.between(1, 5) & (d.stars == d.stars.round()))
rule("Dates valides", lambda d: pd.to_datetime(d.date, errors="coerce").notna())
rule("Identifiants business_id / user_id presents",
     lambda d: d.business_id.notna() & d.user_id.notna())

out = pd.DataFrame(rows, columns=["etape", "lignes_apres", "lignes_supprimees"])
os.makedirs(os.path.dirname(a.output), exist_ok=True)
out.to_csv(a.output, index=False)
print(out.to_string(index=False))
