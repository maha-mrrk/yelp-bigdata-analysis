# Interpretation des 8 requetes SQL (2 phrases chacune)
Chiffres issus de `sql/results/*.csv` (verifie-les apres ta propre execution).

1. **Avis par annee/mois (q1)** : le volume passe de 68 avis en 2005 a 17 152 en 2017, avec un pic mensuel en juillet 2015 (1 775 avis), ce qui reflete la montee en puissance de Yelp. 2018 (12 540 avis) est incomplet : les donnees s'arretent au 4 octobre 2018.
2. **Distribution des notes (q2)** : les avis sont tres polarises vers le positif, 44,4 % de 5 etoiles et 25,3 % de 4 etoiles (69,7 % de positifs). Les avis a 3 etoiles ne representent que 11,4 % et les negatifs (1-2) 18,9 %, d'ou un fort desequilibre de classes.
3. **Note moyenne par annee (q3)** : la note moyenne reste entre 3,74 et 3,98, avec un creux en 2009-2010 (~3,74) puis une hausse reguliere jusqu'a 3,97 en 2018. Les annees 2005-2007 reposent sur moins de 300 avis : leur moyenne est peu fiable.
4. **Longueur selon la note (q4)** : les avis negatifs sont les plus longs (126-128 mots pour 1-2 etoiles) et les avis a 5 etoiles les plus courts (84 mots). Les clients mecontents detaillent leurs griefs, les satisfaits ecrivent des avis brefs.
5. **Top 10 des etablissements (q5)** : l'etablissement le plus commente cumule 950 avis, pres du double du deuxieme (460). Les 10 premiers representent ~4,4 % du corpus (4 357 avis), donc la concentration reste faible.
6. **Meilleurs / moins bons (q6)** : parmi les etablissements a 50 avis ou plus, le meilleur atteint 4,97 (59 avis) et le moins bon 2,31 (51 avis). L'ecart de plus de 2,6 points montre une grande dispersion de la qualite percue.
7. **Sentiment par mois (q7)** : sur les mois ayant au moins 100 avis, la part de positifs oscille entre 62 % et 75 % (moyenne 69 %), celle de negatifs autour de 18 %. La repartition est stable dans le temps, sans rupture marquee.
8. **Avis utiles selon la note (q8)** : les avis a 1 etoile recoivent en moyenne 1,44 vote "utile" contre 0,77 pour ceux a 5 etoiles, et l'avis le plus utile (320 votes) est un avis a 1 etoile. Les lecteurs valorisent davantage les critiques detaillees que les eloges.
