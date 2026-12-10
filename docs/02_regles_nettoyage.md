# 02 — Règles de nettoyage (chiffrées)

_Généré automatiquement par `src/cleaning.py`. Ne pas modifier à la main._

## Entonnoir : lignes restantes après chaque règle de suppression

| Règle | Description | biscuits | breakfast_cereals | chocolates | Pourquoi |
|---|---|---:|---:|---:|---|
| R0 | Lecture du CSV brut (code lu en texte) | 50,000 | 26,665 | 32,267 | Garder les zéros au début des codes-barres |
| R1 | Code-barres vide ou non numérique | −0 → **50,000** | −0 → **26,665** | −0 → **32,267** | Le code est l'identifiant unique du produit |
| R2 | Code-barres en double dans le fichier | −0 → **50,000** | −0 → **26,665** | −0 → **32,267** | Un même produit ne doit apparaître qu'une fois |
| R3 | Produit marqué obsolete = true | −0 → **50,000** | −0 → **26,665** | −0 → **32,267** | Produit retiré de la vente : inutile de le proposer |
| R4 | Nom de produit vide | −1,258 → **48,742** | −681 → **25,984** | −892 → **31,375** | Impossible d'afficher ou de rechercher le produit |
| R4b | Nom sans au moins 2 lettres (ex. « . », « 1 », code-barres recopié) | −70 → **48,672** | −18 → **25,966** | −45 → **31,330** | Un nom illisible ne permet pas à Léa de reconnaître son produit |
| R5 | Produit non vendu en France (countries_tags sans en:france) | −31,582 → **17,090** | −19,340 → **6,626** | −18,045 → **13,285** | Notre persona fait ses courses en France |
| R6 | Éco-score absent, unknown ou not-applicable | −11 → **17,079** | −5 → **6,621** | −1,665 → **11,620** | L'éco-score est le cœur du Score Vert : sans lui, pas de comparaison |
| R7 | Nutri-Score absent, unknown ou not-applicable | −1,229 → **15,850** | −644 → **5,977** | −921 → **10,699** | Il garantit que l'alternative proposée n'est pas pire pour la santé |
| R8 | Code déjà présent dans une catégorie prioritaire (fusion des fichiers) | −0 → **15,850** | −20 → **5,957** | −82 → **10,617** | Éviter qu'un produit soit proposé deux fois |
| R9 | Fiche jumelle (même nom + marque + quantité, sans tenir compte des majuscules, accents, unités) : on garde la plus scannée | −407 → **15,443** | −206 → **5,751** | −294 → **10,323** | Doublons saisis par des bénévoles différents |

## Corrections (la ligne reste : valeur mise à « inconnue », recalculée ou marquée à vérifier)

| Règle | Description | biscuits | breakfast_cereals | chocolates |
|---|---|---:|---:|---:|
| C1 | Énergie > 900 kcal/100 g ou négative -> inconnue | 11 | 4 | 3 |
| C2 | fat_100g > 100 g ou négatif -> inconnu | 1 | 0 | 0 |
| C2 | saturated-fat_100g > 100 g ou négatif -> inconnu | 0 | 0 | 0 |
| C2 | carbohydrates_100g > 100 g ou négatif -> inconnu | 5 | 1 | 1 |
| C2 | sugars_100g > 100 g ou négatif -> inconnu | 1 | 0 | 0 |
| C2 | fiber_100g > 100 g ou négatif -> inconnu | 0 | 0 | 2 |
| C2 | proteins_100g > 100 g ou négatif -> inconnu | 0 | 0 | 0 |
| C2 | salt_100g > 100 g ou négatif -> inconnu | 0 | 0 | 1 |
| C3 | Graisses saturées > lipides totaux -> saturées inconnues | 4 | 2 | 3 |
| C4 | Sucres > glucides -> sucres inconnus | 3 | 3 | 3 |
| C10 | Produit sec avec < 150 kcal, > 5 g de sel ou tous nutriments à 0 -> marqué nutrition_suspect | 110 | 64 | 34 |
| C9 | Lipides + glucides + protéines + sel > 105 g pour 100 g -> marqué nutrition_suspect | 24 | 6 | 12 |
| C6 | Énergie ≠ 9×lipides + 4×glucides + 4×protéines + 2×fibres (écart > 25 % et > 60 kcal) -> marqué nutrition_suspect | 150 | 60 | 125 |
| C7 | Énergie vide mais lipides, glucides et protéines connus -> calculée | 10 | 5 | 2 |
| C8 | Éco-score chiffré > 100 ou < 0 -> ramené entre 0 et 100 | 17 | 39 | 11 |
| C5 | Texte nettoyé (entités HTML comme &quot;, espaces en trop) | 1,515 | 749 | 1,010 |

## Valeurs estimées (la valeur d'origine est conservée à côté)

| Règle | Description | biscuits | breakfast_cereals | chocolates | Décision |
|---|---|---:|---:|---:|---|
| N1 | NOVA vide -> estimé (produit le plus proche par ingrédients, sinon 5 produits proches) | 5,188 | 1,844 | 3,061 | NOVA compte pour 10 % du Score Vert ; nova_group d'origine conservé, nova_source dit « officiel » ou « estimé » (précision mesurée : docs/02b_nova.md) |

## Contrôles (rien n'est modifié, on vérifie et on explique)

| Règle | Description | biscuits | breakfast_cereals | chocolates | Décision |
|---|---|---:|---:|---:|---|
| K1 | Lettre Nutri-Score différente de celle attendue d'après le score (seuils 2023) | 2 | 19 | 8 | Anciens calculs (avant 2023) : on garde la lettre officielle, c'est celle du paquet |

## Colonnes ajoutées

| Règle | Description | Lignes concernées |
|---|---|---:|
| A1 | Colonne palm_oil (oui / non / peut-être / inconnu) ; compteur ingredients_from_palm_oil_n utilisé si le tag manque | 20 |
| A2 | Colonnes is_organic, is_fairtrade, is_vegan, is_vegetarian | 6,588 |
| A3 | Colonne brand_main : 1re marque, écriture unifiée (casse, accents, ponctuation) | 2,513 |
| A4 | Colonne quantity_g : quantité convertie en grammes | 21,197 |
| A5 | Colonne sub_category : tag de catégorie le plus précis partagé par ≥ 15 produits | 26,117 |
| A6 | Colonne popularity = scans_n, vide -> 0 | 6,303 |

## Résultat final

| Catégorie | Produits | Avec palme | Bio | Éco-score A+/A/B |
|---|---:|---:|---:|---:|
| biscuits | 15,443 | 3,665 (24 %) | 2,158 | 3,652 (24 %) |
| breakfast_cereals | 5,751 | 405 (7 %) | 2,205 | 2,715 (47 %) |
| chocolates | 10,323 | 857 (8 %) | 2,225 | 185 (2 %) |
| **Total** | **31,517** | | | |

> Contains data from Open Food Facts, available under the Open Database License.
