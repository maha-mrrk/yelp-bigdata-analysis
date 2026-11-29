# Modèles de sentiment, thèmes LDA et limites

## Comparaison MLlib (`ml/results/sentiment_models_comparison.csv`, test = 19 770 avis, seed 42)
| Modèle | Exactitude | F1 pondéré | F1 macro |
|---|---|---|---|
| LogisticRegression regParam=0,01 | 0,791 | 0,806 | 0,675 |
| LogisticRegression regParam=0,1 | 0,806 | 0,821 | 0,699 |
| **LogisticRegression regParam=0,3** (retenu) | **0,810** | 0,825 | **0,705** |
| NaiveBayes | 0,743 | 0,770 | 0,647 |

- Objectif indicatif > 80 % atteint par la régression logistique (regParam ≥ 0,1). Référence « toujours positif » = 69,7 %.
- Déséquilibre traité par pondération (`weightCol`, poids = N / (3 × effectif de la classe)).
- La meilleure valeur de regParam est au bord de la grille testée (0,01 / 0,1 / 0,3) : l'optimum n'est pas confirmé. Ajouter 1.0 dans `train_models.py` permettrait de vérifier le plateau.
- **Matrice de confusion (LR, `confusion_matrix_lr.csv`)** : la classe neutre est la plus difficile (rappel 54,7 %, 1 221 / 2 231, précision 35,6 %) ; le rappel est de 78,7 % pour le négatif (2 985 / 3 795) et de 85,9 % pour le positif (11 812 / 13 744). 1 561 avis positifs sont prédits neutres, alors que les confusions extrêmes sont rares (161 négatifs prédits positifs, 371 positifs prédits négatifs).
- Les temps d'entraînement et les débits dépendent de la machine (CPU local[2]) : ils sont à citer depuis `sentiment_models_comparison.csv`.

## Thèmes LDA (`lda_topics.csv`, `lda_k_selection.csv`, `lda_topic_examples_k8.csv`)
LDA sur 20 000 avis positifs (échantillon seed 42) et sur les 18 909 avis négatifs. La log-perplexité est la plus basse pour k=5 (7,337 pour les négatifs, 7,350 pour les positifs) et augmente avec k. Choisir k après lecture des thèmes, en justifiant par l'interprétabilité si k=8 est retenu, et nommer chaque thème à la main avec un avis exemple.

**Noms de thèmes à vérifier dans TON `lda_topics.csv`** (propositions issues d'une autre exécution, l'ordre et le contenu peuvent différer) :
- Négatifs : hôtel/accueil, desserts et barbecue, restauration générale, salles de sport/tourisme, cinéma/fast-food, plats/cuisine (qualité), service lent, attente et réclamations.
- Positifs : ongles/beauté, restaurant (service), sandwichs/poulet, avis en espagnol/français (limite de langue), garage/auto, café/glaces/gâteaux, ambiance et personnel, plats généraux.

Certains thèmes sont très génériques (mots *food*, *place*, *good*) : c'est une limite de la LDA sur un corpus multi-secteurs.

## Limites
1. **Étiquettes bruitées** : les étoiles ne reflètent pas toujours le texte (mesure : `ml/results/annotation_agreement.csv`, à produire avec `compute_kappa.py`).
2. **Classe neutre ambiguë** : les avis à 3 étoiles mélangent éloges et critiques (rappel 54,7 %). Analyse des 20 erreurs : à rédiger avec les comptages de `misclassified_20_samples.csv` (colonne `cause_proposee`, à valider à la main dans `cause_validee_a_la_main`) : avis à 3 étoiles, négation, texte court, ironie.
3. **Langue** : quelques avis en espagnol ou en français perturbent les thèmes.
4. **Échantillon** : 100 000 avis (et non 500 000 ou 1 million) ; les expériences E6/E7 testent 10k, 50k et 100k. Conclusion sur la limite mémoire de pandas : à rédiger après tes mesures.
5. **Déséquilibre** : seulement 11 362 avis neutres disponibles, donc l'export DistilBERT est limité à 8 000 / 1 500 / 1 842 avis par classe (au lieu de 50 000 / 10 000).
6. **LDA** : échantillon de 20 000 avis positifs ; mesures réalisées sur une seule machine.