"""
Tableau final : LogisticRegression (meilleur) vs NaiveBayes vs DistilBERT.
Lit   : ml/results/sentiment_models_comparison.csv, ml/results/distilbert_results.csv (si present)
Ecrit : ml/results/final_comparison_table.csv
Lance : python ml/build_final_table.py
"""
import os
import pandas as pd

d = "ml/results"
comp = pd.read_csv(f"{d}/sentiment_models_comparison.csv")
lr = comp[comp.model.str.startswith("LogisticRegression")].sort_values("f1_macro", ascending=False).head(1)
nb = comp[comp.model.str.startswith("NaiveBayes")]
parts = [lr, nb]
if os.path.exists(f"{d}/distilbert_results.csv"):
    parts.append(pd.read_csv(f"{d}/distilbert_results.csv"))
else:
    print("distilbert_results.csv absent : tableau sans DistilBERT")
final = pd.concat(parts, ignore_index=True)
final.to_csv(f"{d}/final_comparison_table.csv", index=False)
print(final.to_string(index=False))
