"""
Tableau de bord Streamlit - analyse de 100 000 avis Yelp (Student 2).

Lit UNIQUEMENT les fichiers deja calcules (sql/results, ml/results, experiments, reports/figures) :
aucun calcul lourd, aucune donnee brute necessaire.

Lancer depuis la racine du depot :
    python -m pip install streamlit
    python -m streamlit run dashboard/app.py
"""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
SQL, ML = ROOT / "sql" / "results", ROOT / "ml" / "results"
EXP, FIG = ROOT / "experiments", ROOT / "reports" / "figures"
LABELS = {0: "Négatif (0)", 1: "Neutre (1)", 2: "Positif (2)"}
VOLUMES = ["10k", "50k", "100k"]

st.set_page_config(page_title="Yelp - analyse des avis", page_icon="⭐", layout="wide")


@st.cache_data
def load(path: str):
    p = Path(path)
    return pd.read_csv(p) if p.exists() else None


def missing(name: str):
    st.warning(f"Fichier manquant : `{name}`. Lance d'abord le script du projet qui le produit.")


def show_image(name: str, caption: str):
    p = FIG / name
    if p.exists():
        st.image(str(p), caption=caption)
    else:
        missing(f"reports/figures/{name}")


st.title("⭐ Analyse de 100 000 avis Yelp")
st.caption("Données nettoyées (Parquet) · SQL, Spark MLlib, LDA, expériences · "
           "tableau de bord construit à partir des fichiers de résultats déjà calculés.")

tab1, tab2, tab3, tab4 = st.tabs(["📊 Vue d'ensemble", "📈 Évolution", "🧩 Thèmes", "⚙️ Performances"])

# ------------------------------------------------------------------ 1. Vue d'ensemble
with tab1:
    q2 = load(str(SQL / "q2_distribution_notes.csv"))
    if q2 is None:
        missing("sql/results/q2_distribution_notes.csv")
    else:
        total = int(q2.nb_avis.sum())
        moyenne = (q2.stars * q2.nb_avis).sum() / total
        pct_pos = q2[q2.stars >= 4].nb_avis.sum() / total * 100
        pct_neg = q2[q2.stars <= 2].nb_avis.sum() / total * 100
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Avis analysés", f"{total:,}".replace(",", " "))
        c2.metric("Note moyenne", f"{moyenne:.2f} / 5")
        c3.metric("Avis positifs (4-5★)", f"{pct_pos:.1f} %")
        c4.metric("Avis négatifs (1-2★)", f"{pct_neg:.1f} %")

        left, right = st.columns(2)
        with left:
            st.subheader("Distribution des notes")
            st.altair_chart(
                alt.Chart(q2).mark_bar().encode(
                    x=alt.X("stars:O", title="Note (étoiles)"),
                    y=alt.Y("nb_avis:Q", title="Nombre d'avis"),
                    tooltip=["stars", "nb_avis", "pourcentage"]),
            )
            st.caption("Plus de 69 % des avis sont positifs : les classes sont fortement déséquilibrées.")
        with right:
            q4 = load(str(SQL / "q4_longueur_moyenne_par_note.csv"))
            st.subheader("Longueur moyenne selon la note")
            if q4 is None:
                missing("sql/results/q4_longueur_moyenne_par_note.csv")
            else:
                st.altair_chart(
                    alt.Chart(q4).mark_bar(color="#e07b39").encode(
                        x=alt.X("stars:O", title="Note (étoiles)"),
                        y=alt.Y("longueur_moyenne_mots:Q", title="Longueur moyenne (mots)"),
                        tooltip=["stars", "longueur_moyenne_mots"]),
                )
                st.caption("Les clients mécontents écrivent des avis plus longs que les clients satisfaits.")

    st.subheader("Établissements (au moins 50 avis)")
    best, worst = load(str(SQL / "q6a_top10_meilleures_entreprises.csv")), load(str(SQL / "q6b_top10_moins_bonnes_entreprises.csv"))
    b1, b2 = st.columns(2)
    with b1:
        st.markdown("**10 meilleurs (note moyenne)**")
        st.dataframe(best, hide_index=True) if best is not None else missing("q6a_top10_meilleures_entreprises.csv")
    with b2:
        st.markdown("**10 moins bons (note moyenne)**")
        st.dataframe(worst, hide_index=True) if worst is not None else missing("q6b_top10_moins_bonnes_entreprises.csv")

    with st.expander("Contrôle qualité des données (lignes avant / après chaque règle)"):
        qc = load(str(SQL / "quality_control.csv"))
        st.dataframe(qc, hide_index=True) if qc is not None else missing("sql/results/quality_control.csv")

# ------------------------------------------------------------------ 2. Évolution
with tab2:
    q3 = load(str(SQL / "q3_note_moyenne_par_annee.csv"))
    if q3 is None:
        missing("sql/results/q3_note_moyenne_par_annee.csv")
    else:
        q3 = q3.dropna()
        q3["annee"] = q3.annee.astype(int)
        y0, y1 = st.slider("Période", int(q3.annee.min()), int(q3.annee.max()),
                           (int(q3.annee.min()), int(q3.annee.max())))
        sel = q3[(q3.annee >= y0) & (q3.annee <= y1)]
        l, r = st.columns(2)
        with l:
            st.subheader("Nombre d'avis par année")
            st.altair_chart(alt.Chart(sel).mark_bar().encode(
                x=alt.X("annee:O", title="Année"), y=alt.Y("nb_avis:Q", title="Nombre d'avis"),
                tooltip=["annee", "nb_avis"]))
        with r:
            st.subheader("Note moyenne par année")
            st.altair_chart(alt.Chart(sel).mark_line(point=True, color="#c0392b").encode(
                x=alt.X("annee:O", title="Année"),
                y=alt.Y("note_moyenne:Q", title="Note moyenne (étoiles)", scale=alt.Scale(domain=[3, 4.5])),
                tooltip=["annee", "note_moyenne", "nb_avis"]))
        st.caption("2018 est incomplet (les données s'arrêtent en octobre) et les premières années reposent "
                   "sur très peu d'avis : leur moyenne est peu fiable.")

    q7 = load(str(SQL / "q7_sentiment_par_mois.csv"))
    st.subheader("Part des avis positifs, neutres et négatifs par mois")
    if q7 is None:
        missing("sql/results/q7_sentiment_par_mois.csv")
    else:
        seuil = st.slider("Nombre minimum d'avis par mois (pour éviter les mois trop petits)", 0, 500, 100, step=50)
        m = q7[q7.nb_avis >= seuil].copy()
        m["mois_date"] = pd.to_datetime(dict(year=m.annee, month=m.mois, day=1))
        long = m.melt(id_vars="mois_date", value_vars=["pct_positif", "pct_neutre", "pct_negatif"],
                      var_name="sentiment", value_name="part")
        long["sentiment"] = long.sentiment.map({"pct_positif": "Positif", "pct_neutre": "Neutre", "pct_negatif": "Négatif"})
        st.altair_chart(alt.Chart(long).mark_line().encode(
            x=alt.X("mois_date:T", title="Mois"), y=alt.Y("part:Q", title="Part des avis (%)"),
            color=alt.Color("sentiment:N", scale=alt.Scale(
                domain=["Positif", "Neutre", "Négatif"], range=["#2e8b57", "#888888", "#c0392b"])),
            tooltip=["mois_date", "sentiment", "part"]))

# ------------------------------------------------------------------ 3. Thèmes
with tab3:
    topics = load(str(ML / "lda_topics.csv"))
    examples = load(str(ML / "lda_topic_examples.csv"))
    names = load(str(ML / "lda_theme_names_k10.csv"))
    if topics is None:
        missing("ml/results/lda_topics.csv")
    else:
        c1, c2 = st.columns(2)
        sentiment = c1.radio("Type d'avis", ["positif", "negatif"], horizontal=True,
                             format_func=lambda s: "Avis positifs" if s == "positif" else "Avis négatifs")
        ks = sorted(topics.k.unique())
        k = c2.selectbox("Nombre de thèmes (k)", ks, index=ks.index(10) if 10 in ks else len(ks) - 1)
        sub = topics[(topics.sentiment == sentiment) & (topics.k == k)].sort_values("topic_id")
        if names is not None:
            sub = sub.merge(names[["sentiment", "k", "topic_id", "nom"]], on=["sentiment", "k", "topic_id"], how="left")
        if examples is not None:
            sub = sub.merge(examples[["sentiment", "k", "topic_id", "text"]],
                            on=["sentiment", "k", "topic_id"], how="left")
        for r in sub.itertuples():
            nom = getattr(r, "nom", None)
            titre = f"Thème {r.topic_id}" + (f" · {nom}" if isinstance(nom, str) and nom else "")
            with st.expander(titre):
                st.markdown(f"**Mots les plus probables :** {r.top_10_words}")
                txt = getattr(r, "text", None)
                if isinstance(txt, str):
                    st.markdown("**Avis exemple :**")
                    st.info(" ".join(txt.split())[:350] + ("…" if len(" ".join(txt.split())) > 350 else ""))
        st.caption("La LDA regroupe surtout par secteur d'activité (restauration, coiffure, hôtels…) ; "
                   "les thèmes très génériques ou mixtes sont signalés comme tels.")

    sel = load(str(ML / "lda_k_selection.csv"))
    if sel is not None:
        st.subheader("Choix de k : log-perplexité (plus bas = meilleur ajustement)")
        st.altair_chart(alt.Chart(sel).mark_line(point=True).encode(
            x=alt.X("k:O", title="k"), y=alt.Y("log_perplexity:Q", title="Log-perplexité", scale=alt.Scale(zero=False)),
            color="sentiment:N", tooltip=["sentiment", "k", "log_perplexity"]))
    st.subheader("Nuages de mots")
    w1, w2 = st.columns(2)
    with w1:
        show_image("s2_wordcloud_positifs.png", "Avis positifs (4-5 étoiles)")
    with w2:
        show_image("s2_wordcloud_negatifs.png", "Avis négatifs (1-2 étoiles)")

# ------------------------------------------------------------------ 4. Performances
with tab4:
    st.subheader("Modèles de sentiment (0 = négatif, 1 = neutre, 2 = positif)")
    comp = load(str(ML / "final_comparison_table.csv"))
    if comp is None:
        comp = load(str(ML / "sentiment_models_comparison.csv"))
    dist = load(str(ML / "class_distribution.csv"))
    if comp is None:
        missing("ml/results/sentiment_models_comparison.csv")
    else:
        cols = [c for c in ["model", "accuracy", "f1", "f1_macro", "train_time_s", "infer_time_s",
                            "throughput_reviews_per_s", "resource"] if c in comp.columns]
        st.dataframe(comp[cols], hide_index=True)
        long = comp.melt(id_vars="model", value_vars=[c for c in ["accuracy", "f1", "f1_macro"] if c in comp.columns],
                         var_name="métrique", value_name="score")
        st.altair_chart(alt.Chart(long).mark_bar().encode(
            x=alt.X("model:N", title=None, axis=alt.Axis(labelAngle=-20, labelLimit=220)),
            y=alt.Y("score:Q", scale=alt.Scale(domain=[0, 1])), color="métrique:N", xOffset="métrique:N",
            tooltip=["model", "métrique", "score"]))
        if dist is not None:
            st.caption(f"Référence : un modèle qui prédit toujours « positif » aurait {dist.pourcentage.max():.1f} % "
                       "d'exactitude. Le F1 macro (moyenne par classe) est plus exigeant que l'exactitude.")

    st.subheader("Matrice de confusion")
    modele = st.radio("Modèle", ["lr", "nb"], horizontal=True,
                      format_func=lambda s: "Régression logistique" if s == "lr" else "Naive Bayes")
    cm = load(str(ML / f"confusion_matrix_{modele}.csv"))
    if cm is None:
        missing(f"ml/results/confusion_matrix_{modele}.csv")
    else:
        piv = cm.pivot(index="label", columns="prediction", values="count").fillna(0).astype(int)
        piv.index = [LABELS[int(i)] for i in piv.index]
        piv.columns = [LABELS[int(i)] for i in piv.columns]
        piv.index.name, piv.columns.name = "Réel ↓ / Prédit →", None
        pct = st.checkbox("Afficher en % de chaque classe réelle (= rappel sur la diagonale)")
        shown = (piv.div(piv.sum(axis=1), axis=0) * 100).round(1) if pct else piv
        st.dataframe(shown.style.background_gradient(cmap="Blues", axis=None))
        st.caption("La classe neutre (3 étoiles) est la plus difficile à reconnaître, "
                   "souvent confondue avec le positif.")

    st.subheader("Qualité des étiquettes (annotation manuelle de 200 avis)")
    ag = load(str(ML / "annotation_agreement.csv"))
    if ag is None:
        missing("ml/results/annotation_agreement.csv")
    else:
        v = dict(zip(ag.indicateur, ag.valeur))
        a1, a2, a3 = st.columns(3)
        a1.metric("Accord entre annotatrices (50 avis)", f"{v.get('accord_inter_annotateurs_50_communs', float('nan')) * 100:.0f} %")
        a2.metric("Kappa de Cohen", f"{v.get('kappa_cohen_50_communs', float('nan')):.2f}")
        a3.metric("Humains vs étoiles (200 avis)", f"{v.get('accord_humains_vs_etoiles_200', float('nan')) * 100:.1f} %")
        st.caption("Les étoiles sont des étiquettes légèrement bruitées, surtout pour la classe neutre.")

    st.subheader("Expérience pandas contre Spark")
    exp = load(str(EXP / "results_student2_e4_e5.csv"))
    if exp is None:
        missing("experiments/results_student2_e4_e5.csv")
    else:
        e6 = exp[exp.experience.str.startswith("E6")].drop_duplicates(["volume", "configuration"])
        if e6.empty:
            st.info("Aucune mesure pandas / Spark dans le fichier.")
        else:
            t1, t2 = st.columns(2)
            with t1:
                st.markdown("**Temps médian (s)**")
                st.altair_chart(alt.Chart(e6).mark_bar().encode(
                    x=alt.X("volume:O", sort=VOLUMES, title="Nombre d'avis"),
                    y=alt.Y("mediane_s:Q", title="Temps médian (s)"), color="configuration:N",
                    xOffset="configuration:N", tooltip=["volume", "configuration", "mediane_s"]))
            with t2:
                st.markdown("**Pic de mémoire (Mo)**")
                st.altair_chart(alt.Chart(e6).mark_bar().encode(
                    x=alt.X("volume:O", sort=VOLUMES, title="Nombre d'avis"),
                    y=alt.Y("pic_memoire_mo:Q", title="Pic de mémoire (Mo)"), color="configuration:N",
                    xOffset="configuration:N", tooltip=["volume", "configuration", "pic_memoire_mo"]))
            st.caption("À petit volume, pandas est plus rapide (Spark paie un coût de démarrage) ; "
                       "au-delà, Spark prend l'avantage.")
        e7 = exp[exp.experience.str.startswith("E7")].drop_duplicates("configuration")
        if not e7.empty:
            st.markdown("**Formats de fichiers (JSON / CSV / Parquet)**")
            f1, f2 = st.columns(2)
            f1.altair_chart(alt.Chart(e7).mark_bar().encode(
                x=alt.X("configuration:N", title="Format"), y=alt.Y("mediane_s:Q", title="Temps médian (s)"),
                color="configuration:N"))
            f2.altair_chart(alt.Chart(e7).mark_bar().encode(
                x=alt.X("configuration:N", title="Format"), y=alt.Y("taille_disque_mo:Q", title="Taille (Mo)"),
                color="configuration:N"))
