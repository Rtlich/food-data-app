# 02b — NOVA manquant : comment on le devine, et la preuve que ça marche

_Généré automatiquement par `src/nova_imputation.py`._

**NOVA** = degré de transformation (1 brut … 4 ultra-transformé), calculé par Open Food Facts à partir des ingrédients. Il compte pour 10 % du Score Vert.

## Combien en manque

| Catégorie | Produits | NOVA manquant | dont sans liste d'ingrédients |
|---|---:|---:|---:|
| biscuits | 15,443 | 5,188 (34 %) | 4,820 |
| breakfast_cereals | 5,751 | 1,844 (32 %) | 1,546 |
| chocolates | 10,323 | 3,061 (30 %) | 2,814 |

## Test : on cache 25 % des NOVA connus et on les devine

| Catégorie | Méthode | Produits testés | Bonne réponse | Écart moyen (niveaux) |
|---|---|---:|---:|---:|
| biscuits | Moyenne de la catégorie (arrondie) | 2,564 | **84.8 %** | 0.15 |
| biscuits | Valeur la plus fréquente de la catégorie | 2,564 | **84.8 %** | 0.15 |
| biscuits | 5 produits proches (nom + marque + catégories) | 2,564 | **85.6 %** | 0.14 |
| biscuits | Produit le plus proche par ses ingrédients* | 2,564 | **90.2 %** | 0.1 |
| biscuits | Cascade retenue (1 → 2 → 3) | 2,564 | **90.2 %** | 0.1 |
| breakfast_cereals | Moyenne de la catégorie (arrondie) | 977 | **30.0 %** | 0.84 |
| breakfast_cereals | Valeur la plus fréquente de la catégorie | 977 | **56.4 %** | 0.71 |
| breakfast_cereals | 5 produits proches (nom + marque + catégories) | 977 | **66.9 %** | 0.5 |
| breakfast_cereals | Produit le plus proche par ses ingrédients* | 977 | **80.0 %** | 0.3 |
| breakfast_cereals | Cascade retenue (1 → 2 → 3) | 977 | **80.0 %** | 0.3 |
| chocolates | Moyenne de la catégorie (arrondie) | 1,816 | **80.9 %** | 0.19 |
| chocolates | Valeur la plus fréquente de la catégorie | 1,816 | **80.9 %** | 0.19 |
| chocolates | 5 produits proches (nom + marque + catégories) | 1,816 | **85.5 %** | 0.15 |
| chocolates | Produit le plus proche par ses ingrédients* | 1,816 | **90.7 %** | 0.09 |
| chocolates | Cascade retenue (1 → 2 → 3) | 1,816 | **90.7 %** | 0.09 |

\* mesurée seulement sur les produits testés qui ont une liste d'ingrédients.

⚠️ Les produits **testés** ont presque tous une liste d'ingrédients (c'est pour ça qu'Open Food Facts a pu calculer leur NOVA), alors que les produits **à deviner** n'en ont presque jamais. La ligne « cascade » surestime donc la réussite. La précision réellement attendue se calcule en pondérant : (part avec ingrédients × réussite ingrédients) + (part sans × réussite produits proches).

| Catégorie | NOVA à deviner | avec ingrédients | Précision attendue |
|---|---:|---:|---:|
| biscuits | 5,188 | 7 % | **86 %** |
| breakfast_cereals | 1,844 | 16 % | **69 %** |
| chocolates | 3,061 | 8 % | **86 %** |

## Résultat de l'estimation

| Source du NOVA | Produits |
|---|---:|
| officiel | 21,424 |
| estimé : produits proches | 9,180 |
| estimé : ingrédients | 913 |

Dans l'appli, un NOVA estimé est affiché avec la mention « estimé ».

> Contains data from Open Food Facts, available under the Open Database License.
