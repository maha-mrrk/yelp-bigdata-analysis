"""
Fusionne les annotations de Student 2 (label_e2) et Student 1 (label_e1), puis calcule :
accord sur les 50 avis communs, Kappa de Cohen, accord humains vs etiquettes deduites des etoiles.
Lit   : annotation/avis_200_kholoud.csv (label_e2) et annotation/avis_200_maha.csv (label_e1)
Ecrit : annotation/avis_200.csv (fusionne) et ml/results/annotation_agreement.csv
Lance : python annotation/compute_kappa.py
Fusion par review_id (pas par ordre de ligne) -> robuste.
"""
import argparse

import pandas as pd
from sklearn.metrics import accuracy_score, cohen_kappa_score, confusion_matrix

ap = argparse.ArgumentParser()
ap.add_argument("--e2", default="annotation/avis_200_kholoud.csv")
ap.add_argument("--e1", default="annotation/avis_200_maha.csv")
ap.add_argument("--input", default="handoff/reviews_100k")
a = ap.parse_args()

k = pd.read_csv(a.e2)[["review_id", "text", "label_e2"]]
m = pd.read_csv(a.e1)[["review_id", "label_e1"]]
df = k.merge(m, on="review_id", how="inner")
assert len(df) == 200, f"{len(df)} lignes apres fusion (attendu 200)"

df["label_humain"] = df["label_e2"].fillna(df["label_e1"])
assert df["label_humain"].notna().all(), "Des avis n'ont aucune annotation"
df["label_humain"] = df["label_humain"].astype(int)
df.to_csv("annotation/avis_200.csv", index=False)

common = df.dropna(subset=["label_e1", "label_e2"]).astype({"label_e1": int, "label_e2": int})
print(f"Avis annotes par les deux : {len(common)} (attendu 50)")
acc_h = accuracy_score(common.label_e1, common.label_e2)
kappa = cohen_kappa_score(common.label_e1, common.label_e2)

stars = pd.read_parquet(a.input, columns=["review_id", "stars"])
mg = df.merge(stars, on="review_id")
mg["label_etoiles"] = mg.stars.apply(lambda s: 0 if s <= 2 else (1 if s == 3 else 2))
acc_s = accuracy_score(mg.label_humain, mg.label_etoiles)
print(confusion_matrix(mg.label_humain, mg.label_etoiles))

res = pd.DataFrame([
    ("accord_inter_annotateurs_50_communs", round(acc_h, 4)),
    ("kappa_cohen_50_communs", round(kappa, 4)),
    ("accord_humains_vs_etoiles_200", round(acc_s, 4)),
], columns=["indicateur", "valeur"])
res.to_csv("ml/results/annotation_agreement.csv", index=False)
print(res.to_string(index=False))
