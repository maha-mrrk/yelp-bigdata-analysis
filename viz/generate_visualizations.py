"""
Genere toutes les figures PNG dans reports/figures/ a partir des CSV deja calcules
(sql/results, ml/results, experiments/) + 2 nuages de mots.
Lance : python viz/generate_visualizations.py
Les figures dont le CSV source est absent sont ignorees (message affiche).
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from wordcloud import STOPWORDS, WordCloud

ap = argparse.ArgumentParser()
ap.add_argument("--input", default="handoff/reviews_100k")
ap.add_argument("--out", default="reports/figures")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
sns.set_theme(style="whitegrid")
PFX = "s2_"


def save(name):
    plt.tight_layout()
    plt.savefig(f"{a.out}/{PFX}{name}.png", dpi=150)
    plt.close()
    print("OK", name)


def load(path):
    if not os.path.exists(path):
        print("IGNORE (fichier absent) :", path)
        return None
    return pd.read_csv(path)


# 1. Distribution des notes
q = load("sql/results/q2_distribution_notes.csv")
if q is not None:
    plt.figure(figsize=(8, 5))
    ax = sns.barplot(data=q, x="stars", y="nb_avis", hue="stars", palette="viridis", legend=False)
    for i, r in q.iterrows():
        ax.text(i, r.nb_avis, f"{r.pourcentage:.1f} %", ha="center", va="bottom", fontsize=9)
    plt.title("Distribution des notes sur 100 000 avis Yelp")
    plt.xlabel("Note (etoiles)"); plt.ylabel("Nombre d'avis")
    save("distribution_notes")

# 2. Evolution annuelle : volume + note moyenne
q = load("sql/results/q3_note_moyenne_par_annee.csv")
if q is not None:
    q = q.dropna()
    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax1.bar(q.annee.astype(int).astype(str), q.nb_avis, color="skyblue", label="Nombre d'avis")
    ax1.set_xlabel("Annee"); ax1.set_ylabel("Nombre d'avis")
    ax2 = ax1.twinx(); ax2.grid(False)
    ax2.plot(q.annee.astype(int).astype(str), q.note_moyenne, color="darkred", marker="o", label="Note moyenne")
    ax2.set_ylabel("Note moyenne (etoiles)"); ax2.set_ylim(1, 5)
    h1, l1 = ax1.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left")
    plt.title("Evolution du nombre d'avis et de la note moyenne par annee")
    ax1.tick_params(axis="x", rotation=45)
    save("evolution_annuelle")

# 3. Evolution mensuelle : part pos / neutre / neg
q = load("sql/results/q7_sentiment_par_mois.csv")
if q is not None:
    q["periode"] = pd.to_datetime(dict(year=q.annee, month=q.mois, day=1))
    q = q[q.nb_avis >= 100].sort_values("periode")
    plt.figure(figsize=(11, 5))
    for col, lab, c in [("pct_positif", "Positifs (4-5)", "green"), ("pct_neutre", "Neutres (3)", "gray"),
                        ("pct_negatif", "Negatifs (1-2)", "red")]:
        plt.plot(q.periode, q[col], label=lab, color=c)
    plt.title("Part des avis positifs, neutres et negatifs par mois (mois avec >= 100 avis)")
    plt.xlabel("Mois"); plt.ylabel("Part des avis (%)"); plt.legend()
    save("sentiment_par_mois")

# 4. Longueur par note
q = load("sql/results/q4_longueur_moyenne_par_note.csv")
if q is not None:
    plt.figure(figsize=(8, 5))
    sns.barplot(data=q, x="stars", y="longueur_moyenne_mots", hue="stars", palette="magma", legend=False)
    plt.title("Longueur moyenne des avis selon la note")
    plt.xlabel("Note (etoiles)"); plt.ylabel("Longueur moyenne (mots)")
    save("longueur_par_note")

# 5. Meilleurs / moins bons etablissements
b, w = load("sql/results/q6a_top10_meilleures_entreprises.csv"), load("sql/results/q6b_top10_moins_bonnes_entreprises.csv")
if b is not None and w is not None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharex=True)
    for ax, d, t, c in [(axes[0], b, "10 meilleurs", "seagreen"), (axes[1], w, "10 moins bons", "firebrick")]:
        d = d.assign(id=d.business_id.str[:8] + "...  (n=" + d.nb_avis.astype(str) + ")")
        ax.barh(d.id, d.note_moyenne, color=c)
        ax.set_title(f"{t} etablissements (>= 50 avis)"); ax.set_xlabel("Note moyenne (etoiles)")
        ax.invert_yaxis(); ax.set_xlim(0, 5)
    save("top_flop_entreprises")

# 6. Matrices de confusion
for tag, title in [("lr", "Logistic Regression"), ("nb", "Naive Bayes")]:
    cm = load(f"ml/results/confusion_matrix_{tag}.csv")
    if cm is not None:
        piv = cm.pivot(index="label", columns="prediction", values="count").fillna(0)
        lab = ["Negatif (0)", "Neutre (1)", "Positif (2)"]
        plt.figure(figsize=(6.5, 5))
        sns.heatmap(piv, annot=True, fmt=".0f", cmap="Blues", xticklabels=lab, yticklabels=lab)
        plt.title(f"Matrice de confusion - {title} (jeu de test)")
        plt.xlabel("Classe predite"); plt.ylabel("Classe reelle")
        save(f"confusion_matrix_{tag}")

# 7. Comparaison des modeles (tableau final si dispo)
comp = load("ml/results/final_comparison_table.csv")
if comp is None:
    comp = load("ml/results/sentiment_models_comparison.csv")
if comp is not None:
    m = comp.melt(id_vars="model", value_vars=["accuracy", "f1", "f1_macro"], var_name="Metrique", value_name="Score")
    plt.figure(figsize=(10, 5.5))
    sns.barplot(data=m, x="model", y="Score", hue="Metrique")
    plt.title("Comparaison des modeles de sentiment (jeu de test)")
    plt.xlabel("Modele"); plt.ylabel("Score (0 a 1)"); plt.ylim(0, 1)
    plt.xticks(rotation=20, ha="right")
    save("comparaison_modeles")

# 8. LDA : choix de k
q = load("ml/results/lda_k_selection.csv")
if q is not None:
    plt.figure(figsize=(7, 4.5))
    sns.lineplot(data=q, x="k", y="log_perplexity", hue="sentiment", marker="o")
    plt.title("LDA : log-perplexite selon le nombre de themes k"); plt.xlabel("k"); plt.ylabel("Log-perplexite")
    save("lda_choix_k")

# 9. E4 / E5
exp = load("experiments/results_student2_e4_e5.csv")
if exp is not None:
    e4 = exp[exp.experience.str.startswith("E6")].drop_duplicates(["volume", "configuration"])
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    sns.barplot(data=e4, x="volume", y="mediane_s", hue="configuration", ax=axes[0])
    axes[0].set_title("E6 : pandas vs Spark, temps median"); axes[0].set_xlabel("Nombre d'avis"); axes[0].set_ylabel("Temps median (s)")
    sns.barplot(data=e4, x="volume", y="pic_memoire_mo", hue="configuration", ax=axes[1])
    axes[1].set_title("E6 : pic de memoire"); axes[1].set_xlabel("Nombre d'avis"); axes[1].set_ylabel("Pic memoire (Mo)")
    save("e6_pandas_vs_spark")

    e5 = exp[exp.experience.str.startswith("E7")].drop_duplicates("configuration")
    if e5.empty:
        print("IGNORE (E7 non lance) : figure formats de fichiers")
    else:
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
        sns.barplot(data=e5, x="configuration", y="mediane_s", hue="configuration", palette="Set2", legend=False, ax=axes[0])
        axes[0].set_title("E7 : lecture + moyenne par annee"); axes[0].set_xlabel("Format"); axes[0].set_ylabel("Temps median (s)")
        sns.barplot(data=e5, x="configuration", y="taille_disque_mo", hue="configuration", palette="Set2", legend=False, ax=axes[1])
        axes[1].set_title("E7 : taille sur disque"); axes[1].set_xlabel("Format"); axes[1].set_ylabel("Taille (Mo)")
        save("e7_formats_fichiers")

# 10. Nuages de mots
df = pd.read_parquet(a.input, columns=["text", "stars"])
extra = {"place", "got", "one", "will", "us", "also", "really", "would", "went", "even", "ordered", "go", "get"}
for name, sub, cmap in [("positifs", df[df.stars >= 4], "Greens"), ("negatifs", df[df.stars <= 2], "Reds")]:
    txt = " ".join(sub.text.sample(min(15000, len(sub)), random_state=42))
    wc = WordCloud(width=900, height=450, background_color="white", colormap=cmap, max_words=100,
                   stopwords=STOPWORDS | extra, normalize_plurals=False).generate(txt)
    plt.figure(figsize=(10, 5)); plt.imshow(wc, interpolation="bilinear"); plt.axis("off")
    plt.title(f"Nuage de mots - avis {name}")
    save(f"wordcloud_{name}")
print("Figures dans", a.out)