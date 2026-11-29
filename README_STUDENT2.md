# Partie Student 2 : donnees, analyse SQL, ML, IA

Ordre d'execution (depuis la racine du depot, donnees dans `handoff/reviews_100k/`) :

| # | Commande | Produit |
|---|---|---|
| 1 | `python -m pip install -r requirements.txt` | dependances |
| 2 | `python sql/quality_control.py` | `sql/results/quality_control.csv` |
| 3 | `python sql/run_queries.py` | 10 CSV (requetes 1 a 8) dans `sql/results/` |
| 4 | `python ml/train_models.py` | comparaison LR/NB, matrices de confusion, 20 erreurs, LDA dans `ml/results/` |
|   | (si lent : `--stage models` puis `--stage lda --sentiments positif` puis `... negatif`) | |
| 5 | `python experiments/run_e4_e5.py` | `experiments/results_student2_*.csv` (E4, E5) ; `results_student2_for_merge.csv` : lignes a ajouter a `results.csv` de Maha |
| 6 | `python annotation/prepare_ia.py` | `handoff/yelp_colab_balanced.parquet` (a mettre sur Drive) |
| 7 | Annotation + `python annotation/compute_kappa.py` | `annotation/avis_200.csv` fusionne + `ml/results/annotation_agreement.csv` |
| 8 | `notebooks/finetune_distilbert.ipynb` sur Colab (GPU T4) | `distilbert_*.csv` -> a copier dans `ml/results/` |
| 9 | `python ml/build_final_table.py` | `ml/results/final_comparison_table.csv` |
| 10 | `python viz/generate_visualizations.py` | figures `reports/figures/s2_*.png` |
| 11 | `python -m streamlit run dashboard/app.py` | tableau de bord (lit les CSV et figures déjà calculés) |

Docs : `docs/donnees.md`, `docs/interpretations_sql.md`, `docs/modeles_et_limites.md`, `docs/figures_commentaires.md`.
Experiences : les noms `E6_Pandas_vs_Spark` (plan : E4) et `E7_File_Formats` (plan : E5) evitent la confusion avec les E4/E5 (MapReduce/Spark Average Rating) du guide de passation de Student 1.
