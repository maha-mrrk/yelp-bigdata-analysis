# Dictionnaire des donnees et regle d'etiquetage

Source : Yelp Open Dataset (usage academique). Echantillon de **100 000 avis** nettoyes par Student 1 (Parquet, Snappy, 3 fichiers).

| Champ | Type | Signification |
|---|---|---|
| review_id | string | Identifiant unique de l'avis |
| user_id | string | Identifiant de l'auteur |
| business_id | string | Identifiant de l'etablissement |
| stars | double | Note entiere de 1 a 5 |
| useful / funny / cool | long | Nombre de votes recus (utile / drole / cool) |
| text | string | Texte de l'avis (anglais) |
| date | string | Date-heure `AAAA-MM-JJ hh:mm:ss`, de 2005-03-01 a 2018-10-04 |

Colonnes ajoutees par Student 2 : `annee`, `mois`, `nb_mots`, `sentiment`, `label`, `weight`.

## Regle d'etiquetage
| Etoiles | Sentiment | label |
|---|---|---|
| 1-2 | negatif | 0 |
| 3 | neutre | 1 |
| 4-5 | positif | 2 |

Repartition (`ml/results/class_distribution.csv`) : negatif 18 909 (18,9 %), neutre 11 362 (11,4 %), positif 69 729 (69,7 %).
Un modele qui predit toujours "positif" aurait donc ~69,7 % d'exactitude : c'est la reference a battre.

## Regle de texte
Minuscules, mots = suites de lettres `[a-z]+` (meme regle que le Word Count de Student 1), mots vides anglais retires, mots d'1 lettre ignores.

## Controle qualite
`sql/results/quality_control.csv` : 100 000 lignes avant et apres chaque regle (doublons, texte vide, note manquante, note hors 1-5, date invalide, identifiants manquants) -> **0 ligne supprimee**, ce qui confirme le nettoyage de Student 1 (100 000 acceptes, 0 rejete).
