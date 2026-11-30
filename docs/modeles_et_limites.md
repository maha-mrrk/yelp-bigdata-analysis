# Modèles de sentiment, thèmes LDA, annotation et limites

Tous les chiffres proviennent des fichiers de `ml/results/` et `experiments/` (seed 42, échantillon de 100 000 avis Yelp).

## 1. Comparaison MLlib (`ml/results/sentiment_models_comparison.csv`)
Jeu de test : 19 770 avis (20 % des données). Classes : négatif 18,9 %, neutre 11,4 %, positif 69,7 %. Référence « toujours positif » : 69,7 % d'exactitude.

| Modèle | Exactitude | F1 pondéré | F1 macro |
|---|---|---|---|
| LogisticRegression, regParam = 0,01 | 0,791 | 0,806 | 0,675 |
| LogisticRegression, regParam = 0,1 | 0,806 | 0,821 | 0,699 |
| **LogisticRegression, regParam = 0,3** (retenu) | **0,810** | 0,825 | **0,705** |
| NaiveBayes (smoothing = 1,0) | 0,743 | 0,770 | 0,647 |

- L'objectif indicatif de 80 % est atteint par la régression logistique (regParam ≥ 0,1), soit environ 11 points au-dessus de la référence « toujours positif ».
- Le déséquilibre est traité par pondération (`weightCol`, poids = N / (3 × effectif de la classe)).
- La meilleure valeur de regParam se trouve au bord de la grille testée : l'optimum n'est pas confirmé.
- Naive Bayes est beaucoup plus rapide à entraîner (1,6 s contre 23 s) mais moins précis.

### Matrice de confusion (régression logistique, `confusion_matrix_lr.csv`)
| Réel \ Prédit | Négatif | Neutre | Positif | Rappel |
|---|---|---|---|---|
| Négatif | 2 985 | 649 | 161 | 78,7 % |
| Neutre | 455 | 1 221 | 555 | 54,7 % |
| Positif | 371 | 1 561 | 11 812 | 85,9 % |

La classe neutre est la plus difficile (rappel 54,7 %, précision 35,6 %). 1 561 avis positifs sont prédits neutres. Les confusions extrêmes (négatif ↔ positif) restent rares (161 et 371 avis).

### Analyse de 20 avis mal classés (`misclassified_20_samples.csv`)
Sur 20 avis mal classés tirés au hasard, 15 (75 %) impliquent la classe neutre (avis à 3 étoiles ou confusion avec le neutre) et 5 contiennent une négation que le modèle en sac de mots ne sait pas interpréter. Classement établi par règles (`cause_proposee`), à valider à la main dans `cause_validee_a_la_main`.

## 2. Thèmes LDA (`lda_topics.csv`, `lda_k_selection.csv`, `lda_topic_examples.csv`)
LDA sur 20 000 avis positifs (échantillon) et sur les 18 909 avis négatifs, k testé = 5, 8 et 10. La log-perplexité est la plus basse pour k = 5 (négatifs 7,337 ; positifs 7,350) mais ses thèmes sont très génériques. **k = 10 est retenu** car ses thèmes sont les plus distincts et les plus faciles à interpréter.

| Thème | Négatifs (k = 10) | Positifs (k = 10) |
|---|---|---|
| 0 | Vidange auto et pharmacie (mixte) | Restaurants thaïlandais |
| 1 | Restaurant thaï et location de voitures (mixte) | Fraîcheur et accueil |
| 2 | Bars et restaurants | Glaces et desserts |
| 3 | Location de voitures et service client | Marché fermier / Schlafly (nom d'établissement) |
| 4 | Glaces et massage (mixte) | Service et personnel |
| 5 | Cabinets dentaires et médicaux | Pâtisseries et donuts |
| 6 | Hôtels et chambres | Cuisine mexicaine et petit-déjeuner |
| 7 | Récits de déception (« didn't », « said »), générique | Cafés et pho |
| 8 | Bagels et açaï | Pizzeria conviviale |
| 9 | Restauration générale (générique) | Restauration générale (générique) |

À faire : vérifier ces noms avec les dix mots de chaque thème dans `lda_topics.csv` et illustrer chacun par l'avis exemple de `lda_topic_examples.csv` (lignes k = 10).
La LDA regroupe surtout par secteur d'activité plutôt que par aspect du sentiment, car le corpus mélange des commerces variés. Les thèmes marqués « mixte » ou « générique » sont présentés comme tels.

## 3. Annotation manuelle (`ml/results/annotation_agreement.csv`)
200 avis tirés au hasard (seed 42) ont été annotés sans regarder les étoiles : 50 avis communs aux deux étudiantes, puis 75 chacune.

| Indicateur | Valeur |
|---|---|
| Accord entre annotatrices (50 avis communs) | 94 % (47 / 50) |
| Kappa de Cohen (50 avis communs) | 0,896 |
| Accord annotations humaines / étiquettes déduites des étoiles (200 avis) | 91,5 % (183 / 200) |

Le désaccord avec les étoiles vient surtout de la classe neutre : sur 27 avis jugés neutres à la lecture, 10 portent 4 ou 5 étoiles. Les étiquettes déduites des étoiles sont donc légèrement bruitées, surtout pour le neutre, ce qui limite l'exactitude atteignable. Réserves : le Kappa repose sur 50 avis seulement, et l'échantillon suit la répartition réelle (majorité de positifs), ce qui flatte l'accord global.

## 4. Expérience E6 : pandas contre Spark (`experiments/results_student2_e4_e5.csv`)
Traitement : comptage de mots et note moyenne par établissement. Protocole : 1 lancement de chauffe écarté, 3 lancements, médiane.

| Volume | pandas | Spark local[2] |
|---|---|---|
| 10 000 avis | 1,17 s | 1,69 s |
| 50 000 avis | 4,83 s | 2,18 s |
| 100 000 avis | 10,36 s | 3,51 s |

- À 10k, pandas est plus rapide : Spark paie un coût fixe de démarrage.
- Entre 10k et 50k, Spark devient plus rapide ; à 100k il est environ 3 fois plus rapide. Le temps de pandas double quand le volume double, celui de Spark augmente peu.
- Le pic mémoire est de 762 à 1 705 Mo pour pandas et de 1 457 à 1 683 Mo pour Spark. La mesure inclut le processus Python et la JVM : elle indique des tendances, pas des valeurs absolues.
- pandas n'a pas échoué à 100 000 avis (pas de `MemoryError`) : seule une dégradation du temps est observée.

## 5. Expérience E7 : formats de fichiers (`experiments/results_student2_e4_e5.csv`)
Traitement : lecture des 100 000 avis puis calcul de la note moyenne par année, après écriture du même jeu en JSON, CSV et Parquet avec Spark. Protocole : 1 lancement de chauffe écarté, 3 lancements, médiane. Machine : celle de Maha (Docker, 3 CPU, environ 3,83 Gio de mémoire, voir `docs/machine.md`).

| Format | Taille sur disque | Temps médian (lecture + agrégation) | Par rapport à Parquet |
|---|---|---|---|
| JSON | 71,57 Mo | 2,27 s | 1,8 fois plus gros, 3,3 fois plus lent |
| CSV | 62,51 Mo | 5,98 s | 1,6 fois plus gros, 8,6 fois plus lent |
| **Parquet** | **39,90 Mo** | **0,69 s** | référence |

- Parquet est le plus compact (44 % de moins que JSON, 36 % de moins que CSV) et le plus rapide à lire. Ces gains s'expliquent par son stockage en colonnes, compressé, qui permet de ne lire que les colonnes utiles (`date` et `stars`) : c'est ce qui justifie le choix de Parquet pour tout le projet.
- CSV est plus petit que JSON (13 % de moins) mais 2,6 fois plus lent à lire. La lecture CSV a utilisé l'inférence de schéma (un passage supplémentaire sur les données) et l'option `multiLine` (indispensable car les avis contiennent des retours à la ligne, mais qui empêche de découper le fichier en parties lues en parallèle) : ces deux options expliquent probablement le surcoût, sans que nous l'ayons isolé par une mesure séparée.
- Pour chaque format, les 100 000 lignes ont été relues en entier (vérification effectuée par le script).

## 6. Limites
1. **Étiquettes bruitées** : les étoiles ne reflètent pas toujours le texte (section 3).
2. **Classe neutre ambiguë** : rappel de 54,7 %, 75 % des erreurs examinées la concernent.
3. **Négation et ironie** : le modèle en sac de mots (TF-IDF) ignore l'ordre des mots.
4. **Langue** : quelques avis en espagnol ou en français perturbent les thèmes.
5. **Échantillon** : 100 000 avis (et non 500 000 ou 1 million) ; E6 teste 10k, 50k et 100k, E7 les 100k.
6. **Deux machines** : E6 a été mesurée sur le PC de Kholoud et E7 sur la machine de Maha (Docker). Chaque expérience compare ses options sur une même machine, mais les temps de E6 et de E7 ne sont pas comparables entre eux.
7. **Déséquilibre** : seulement 11 362 avis neutres, donc l'export prévu pour DistilBERT serait limité à 8 000 / 1 500 / 1 842 avis par classe (au lieu de 50 000 / 10 000). Le fine-tuning de DistilBERT n'a pas été réalisé : la couche IA est limitée à la baseline Spark MLlib.
8. **LDA** : échantillon de 20 000 avis positifs ; le choix de k repose sur la lisibilité plus que sur la perplexité.
9. **Mesures** : une seule machine par expérience, protocole à 3 lancements ; la lecture CSV de E7 inclut l'inférence de schéma et l'option `multiLine`.
