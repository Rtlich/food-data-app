# 01 — Exploration des données brutes

_Rapport généré automatiquement par `src/explore.py`. Ne pas modifier à la main._

## Vue d'ensemble

| Catégorie | Lignes | Éco-score valide | Nutri-Score a-e | NOVA | Labels | Vendus en France |
|---|---:|---:|---:|---:|---:|---:|
| biscuits | 50,000 | 83.3 % | 86.4 % | 63.6 % | 42.3 % | 17,306 (34.6 %) |
| breakfast_cereals | 26,665 | 95.0 % | 83.2 % | 56.9 % | 59.3 % | 6,748 (25.3 %) |
| chocolates | 32,267 | 74.8 % | 84.5 % | 58.1 % | 56.0 % | 13,444 (41.7 %) |

## Huile de palme, bio, commerce équitable

Source : `ingredients_analysis_tags` (plus fiable que `ingredients_from_palm_oil_n`, souvent vide).

| Catégorie | Avec palme | Sans palme | Peut-être | Inconnu | Bio | Équitable |
|---|---:|---:|---:|---:|---:|---:|
| biscuits | 14,603 (29.2 %) | 12,624 | 2,905 | 19,250 | 3,877 | 763 |
| breakfast_cereals | 1,309 (4.9 %) | 11,690 | 1,074 | 11,795 | 5,919 | 399 |
| chocolates | 2,737 (8.5 %) | 13,762 | 681 | 14,525 | 4,378 | 3,739 |

## Répartition des éco-scores (toutes origines)

| Catégorie | a-plus | a | b | c | d | e | f | unknown | not-applicable | (vide) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| biscuits | 161 | 1,225 | 6,400 | 22,109 | 9,643 | 2,075 | 51 | 18 | 3 | 8,315 |
| breakfast_cereals | 460 | 2,992 | 5,352 | 6,111 | 9,581 | 829 | 10 | 13 | 0 | 1,317 |
| chocolates | 36 | 92 | 333 | 1,709 | 5,704 | 10,613 | 5,660 | 6,256 | 2 | 1,862 |

## Problèmes de qualité détectés

| Problème | biscuits | breakfast_cereals | chocolates |
|---|---:|---:|---:|
| code_en_double | 0 | 0 | 0 |
| obsolete_true | 0 | 0 | 0 |
| nom_vide | 1,258 | 681 | 892 |
| meme_nom_marque_quantite | 2,169 | 1,019 | 985 |
| kcal_impossible (>900) | 60 | 20 | 18 |
| grammes_impossibles (>100 ou <0) | 133 | 43 | 77 |
| satures_sup_lipides | 47 | 23 | 29 |
| sucres_sup_glucides | 33 | 14 | 52 |
| erreurs_signalees_par_OFF | 2,005 | 856 | 668 |

### Valeurs maximales brutes (preuve des valeurs impossibles)

| Colonne | biscuits | breakfast_cereals | chocolates |
|---|---:|---:|---:|
| fat_100g | 333.3 | 88.9 | 10,000,000.0 |
| saturated-fat_100g | 1,690.0 | 265.7 | 2,038.4 |
| carbohydrates_100g | 733.3 | 385.0 | 6,950.0 |
| sugars_100g | 680.0 | 109.4 | 757.6 |
| fiber_100g | 100.0 | 96.0 | 90.9 |
| proteins_100g | 85.0 | 89.0 | 588.0 |
| salt_100g | 2,905.0 | 1,333.3 | 637.5 |
| energy-kcal_100g | 1,493,354.0 | 3,160.0 | 99,999.0 |

## Produits présents dans plusieurs fichiers

- biscuits ∩ breakfast_cereals : **94** codes communs
- biscuits ∩ chocolates : **262** codes communs
- breakfast_cereals ∩ chocolates : **32** codes communs

## Ce qu'on en retient pour le nettoyage

1. Pas de code en double **dans** un fichier, mais des codes communs **entre** fichiers (ex. biscuits au chocolat) : à dédoublonner à la fusion.
2. Beaucoup de fiches « jumelles » (même nom + marque + quantité, codes différents) : on garde la plus scannée.
3. Des noms vides : produit impossible à afficher, on retire.
4. `unknown` / `not-applicable` / vide dans les notes : inutilisables pour comparer.
5. Des nutriments impossibles (ex. lipides > 100 g pour 100 g) : on ne supprime pas le produit, on remplace la valeur par « inconnue » (NaN), car ces colonnes ne servent qu'à l'affichage.
6. Les chocolats ont 51 % d'éco-scores E/F : peu d'alternatives vertes, catégorie en option.

> Contains data from Open Food Facts, available under the Open Database License.
