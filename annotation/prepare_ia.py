"""
Prepare la couche IA.
Lit   : Parquet des avis nettoyes (--input)
Ecrit : annotation/avis_200.csv            (200 avis a annoter, SANS les etoiles)
        handoff/yelp_colab_balanced.parquet (export equilibre pour Colab, colonne `split`)
Lance : python annotation/prepare_ia.py
Note  : le dataset ne contient que ~11 400 avis a 3 etoiles, donc l'export "65 000 equilibres"
        du plan est impossible. On equilibre sur la plus petite classe :
        8000 train / 1500 val / reste test PAR CLASSE (les 200 avis annotes sont exclus).
"""
import argparse
import os

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--input", default="handoff/reviews_100k")
ap.add_argument("--annotation", default="annotation/avis_200.csv")
ap.add_argument("--colab", default="handoff/yelp_colab_balanced.parquet")
ap.add_argument("--n-train", type=int, default=8000)
ap.add_argument("--n-val", type=int, default=1500)
a = ap.parse_args()

df = pd.read_parquet(a.input)
df["label"] = df["stars"].apply(lambda s: 0 if s <= 2 else (1 if s == 3 else 2))

# 1. 200 avis a annoter (meme tirage que la 1re version : seed=42)
sample = df[["review_id", "text"]].sample(200, random_state=42)
if os.path.exists(a.annotation):
    print("avis_200.csv existe deja : conserve (pour ne pas ecraser les annotations).")
else:
    sample.assign(label_e1="", label_e2="").to_csv(a.annotation, index=False)

# 2. Export equilibre pour Colab, sans les 200 avis annotes (pas de fuite vers le test)
pool = df[~df.review_id.isin(sample.review_id)]
n_min = pool["label"].value_counts().min()
parts = []
for lab, g in pool.groupby("label"):
    g = g.sample(n=n_min, random_state=42)
    split = (["train"] * a.n_train + ["val"] * a.n_val + ["test"] * (n_min - a.n_train - a.n_val))
    parts.append(g.assign(split=split))
bal = pd.concat(parts).sample(frac=1.0, random_state=42)
bal[["review_id", "text", "stars", "label", "split"]].to_parquet(a.colab, index=False)
print(f"{n_min} avis par classe -> {len(bal)} avis au total")
print(bal.groupby(["split", "label"]).size().unstack())
print("Ecrit :", a.colab)
