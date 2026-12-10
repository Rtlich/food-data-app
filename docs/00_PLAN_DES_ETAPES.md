# 00 — Plan des étapes du projet « Score Vert »

> Persona : **Léa, 22 ans**, étudiante en M1. Au supermarché, elle veut remplacer son paquet
> habituel de biscuits ou de céréales par un produit **aussi bon pour sa santé, plus vert et sans
> huile de palme**, en quelques secondes.

---

## Vue d'ensemble : 6 étapes

| # | Étape | Quand | Fichiers produits | Statut |
|---|---|---|---|---|
| 1 | **Comprendre et nettoyer les données** | Jour 1 matin | `src/explore.py`, `src/cleaning.py`, `src/nova_imputation.py`, `src/check_clean.py`, `docs/01_*.md`, `docs/02*.md`, `data/clean/*` | ✅ fait |
| 2 | Construire la logique : Score Vert + recherche d'alternatives | Jour 1 après-midi | `src/green_score.py`, `src/recommender.py` | ⏳ |
| 3 | Prouver que ça marche (20 cas vérifiés à la main + test sur tout le jeu) | Jour 1 après-midi | `src/evaluation.py`, `docs/03_preuve.md` | ⏳ |
| 4 | Construire l'appli interactive (Streamlit + design sur mesure) | Jour 2 matin | `app.py`, `pages/*.py`, `assets/style.css` | ⏳ |
| 5 | Déployer + GitHub + README | Jour 2 matin | `README.md`, `requirements.txt`, captures | ⏳ |
| 6 | Slides, charte IA, répétition | Jour 2 après-midi | `docs/slides.pdf`, `docs/charte_ia.md` | ⏳ |

---

## Organisation du dépôt : à quoi sert chaque fichier

```
food-data-app/
├── app.py                      ← (étape 4) page d'accueil de l'appli Streamlit
├── pages/                      ← (étape 4) une page = un fichier, Streamlit crée le menu tout seul
│   ├── 1_🔄_Echanger.py         recherche du produit habituel → 3 alternatives plus vertes
│   ├── 2_🛒_Mon_panier.py       Léa ajoute ses échanges, voit le gain total de Score Vert
│   ├── 3_📊_Explorer.py         graphiques interactifs (éco-score, palme, bio par catégorie)
│   └── 4_🧹_Donnees.py          entonnoir de nettoyage + preuve (pour le jury)
├── notebooks/
│   └── 01_visualisation_donnees.ipynb  ✅ graphiques brut (manquants, boîtes à moustaches Q1/Q3) puis propre
├── assets/
│   └── style.css               ← (étape 4) design : couleurs, cartes, animations
├── src/
│   ├── config.py               ✅ réglages communs : chemins, catégories, colonnes gardées
│   ├── explore.py              ✅ ÉTAPE 1a : mesure les données brutes, ne modifie rien
│   ├── cleaning.py             ✅ ÉTAPE 1b : applique les règles, écrit les données propres + journal
│   ├── nova_imputation.py      ✅ ÉTAPE 1c : estime le NOVA manquant (30-34 %) et mesure la précision
│   ├── check_clean.py          ✅ ÉTAPE 1d : relit le fichier propre, 17 contrôles (preuve du nettoyage)
│   ├── green_score.py          ← (étape 2) calcule le Score Vert 0-100 de chaque produit
│   ├── recommender.py          ← (étape 2) trouve les 3 meilleures alternatives d'un produit
│   └── evaluation.py           ← (étape 3) chiffres de preuve
├── data/
│   ├── raw/                    les 3 CSV d'origine, jamais modifiés (non envoyés sur GitHub : trop lourds)
│   └── clean/
│       ├── products_clean.parquet   ✅ données propres lues par l'appli (rapide, léger)
│       ├── products_clean.csv       ✅ même chose, ouvrable dans Excel
│       ├── cleaning_log.csv         ✅ journal règle par règle (alimente la page « Données »)
│       ├── quality_checks.csv       ✅ résultat des 17 contrôles (alimente la page « Données »)
│       └── exploration_stats.json   ✅ chiffres d'exploration (alimente la page « Données »)
├── docs/
│   ├── 00_PLAN_DES_ETAPES.md   ✅ ce fichier
│   ├── 01_exploration.md       ✅ rapport généré : remplissage, répartitions, problèmes
│   ├── 02_regles_nettoyage.md  ✅ rapport généré : chaque règle, combien de lignes, pourquoi
│   ├── 02b_nova.md             ✅ rapport généré : NOVA estimé, test des méthodes, précision
│   └── 02c_controles.md        ✅ rapport généré : 17 contrôles du fichier propre (tous à 0 défaut)
├── requirements.txt            ✅ bibliothèques Python (Streamlit Cloud les installe)
├── .gitignore                  ✅ ce qu'on n'envoie pas sur GitHub
└── README.md                   ✅ présentation du projet (à compléter à l'étape 5)
```

---

## Étape 1 — Comprendre et nettoyer ✅

### Comment la relancer

```bash
cd food-data-app
pip install -r requirements.txt
python src/explore.py      # 1a : comprendre → docs/01_exploration.md
python src/cleaning.py     # 1b+1c+1d : nettoyer, estimer NOVA, contrôler → data/clean/ + docs/02*.md
```

### 1a — Comprendre (`src/explore.py`)
On mesure sans rien toucher. Ce qu'on a appris :
- Les 3 fichiers sont complets : 50 000 biscuits, 26 665 céréales, 32 267 chocolats, 56 colonnes.
- Seuls 25 à 42 % des produits sont vendus en France : c'est le filtre qui retire le plus de lignes.
- **29 % des biscuits contiennent de l'huile de palme**, contre 5 % des céréales et 8 % des chocolats.
- Chocolats : 51 % notés E ou F en éco-score, donc peu d'alternatives vertes (catégorie en option).
- Aucun doublon de code **dans** un fichier, mais 262 codes communs biscuits/chocolats
  (biscuits au chocolat) et des « fiches jumelles » (même nom, marque et quantité, codes différents).
- Des valeurs impossibles : lipides à 10 000 000 g pour 100 g, sel à 2 905 g, 1,5 million de kcal.

### 1b — Nettoyer (`src/cleaning.py`) : les règles

| Règle | Ce qu'on fait | Biscuits | Céréales | Chocolats |
|---|---|---:|---:|---:|
| R0 | Lecture, `code` en texte | 50 000 | 26 665 | 32 267 |
| R1-R3 | Code vide / en double / obsolète | −0 | −0 | −0 |
| R4 | Nom de produit vide | −1 258 | −681 | −892 |
| R4b | Nom sans 2 lettres (« . », « 1 », code-barres) | −70 | −18 | −45 |
| R5 | Pas vendu en France | −31 582 | −19 340 | −18 045 |
| R6 | Éco-score inexploitable | −11 | −5 | −1 665 |
| R7 | Nutri-Score inexploitable | −1 229 | −644 | −921 |
| R8 | Code déjà dans une catégorie prioritaire | −0 | −20 | −82 |
| R9 | Fiche jumelle, on garde la plus scannée | −271 | −132 | −188 |
| **=** | **Produits propres (31 833)** | **15 579** | **5 825** | **10 429** |

Corrections (la ligne reste) :
- **C1-C4** valeurs impossibles → « inconnue » (kcal > 900, > 100 g pour 100 g, saturées > lipides, sucres > glucides).
- **C5** textes HTML nettoyés (`&quot;`).
- **C6** énergie incohérente avec les nutriments (338 produits) et **C9** nutriments dont la somme
  dépasse 100 g (42) → marqués `nutrition_suspect`, l'appli affichera « à vérifier ».
- **C7** énergie vide mais nutriments connus → calculée (15 produits).
- **C8** éco-score chiffré hors 0-100 (bonus A+, malus F) → ramené entre 0 et 100 (67 produits).

Estimation **N1** : NOVA manquant (10 186 produits) estimé par les produits qui se ressemblent,
précision attendue 70 à 87 % selon la catégorie (`docs/02b_nova.md`). L'original est gardé.

Contrôle **K1** : 29 produits ont une lettre Nutri-Score qui ne suit pas les seuils 2023 : on garde
la lettre officielle (calcul d'avant 2023, c'est celle imprimée sur le paquet).

Colonnes ajoutées **A1-A6** : `palm_oil`, `is_organic`, `is_fairtrade`, `is_vegan`, `is_vegetarian`,
`brand_main` (écriture unifiée : 2 547 marques corrigées), `quantity_g` (« 10 x 27 g » → 270),
`sub_category` (le type de produit le plus précis ayant ≥ 15 produits, ex. `en:chocolate-chip-cookies` :
trouvé pour 83 % des produits), `popularity`.

### 1d — Contrôler (`src/check_clean.py`)
Le fichier propre est relu de zéro et 17 promesses sont vérifiées : **17/17 à 0 défaut**
(`docs/02c_controles.md`). Ce contrôle a trouvé 3 vrais bugs pendant le développement
(éco-scores négatifs, une énergie recalculée à 1 107 kcal, des sous-catégories trop petites) :
c'est une bonne histoire à raconter au jury.

**Décisions à savoir défendre devant le jury :**
- *Pourquoi ne pas supprimer les produits aux nutriments impossibles ?* Le Score Vert n'utilise pas
  les nutriments, seulement l'affichage. Supprimer ferait perdre de bonnes alternatives. On met la
  valeur à « inconnue », car une case vide veut dire « on ne sait pas », pas « zéro ».
- *Pourquoi garder les codes de plus de 14 chiffres ?* Ce sont des codes magasin valides dans
  Open Food Facts : la première version de la règle aurait jeté 122 biscuits français exploitables.
- *Pourquoi dédoublonner les jumelles seulement si la marque est connue ?* Sinon deux « Cookies »
  sans marque de deux magasins différents seraient fusionnés à tort.
- *Pourquoi le tag d'analyse plutôt que `ingredients_from_palm_oil_n` pour la palme ?* Le compteur
  est vide dans 39 % des produits propres ; on ne l'utilise que quand le tag manque.
- *Pourquoi ne pas corriger l'énergie quand elle ne colle pas aux nutriments ?* On ne sait pas laquelle
  des deux valeurs est fausse : on marque le produit au lieu d'inventer.
- *Pourquoi ne pas compter les fibres dans la somme C9 ?* Les étiquettes américaines les incluent déjà
  dans les glucides : avec les fibres, 357 produits auraient été marqués à tort, au lieu de 42.
- *Pourquoi estimer NOVA au lieu de le laisser vide ?* Il manque pour 32 % des produits ; on a testé
  4 méthodes en cachant des NOVA connus, la moyenne se trompe 7 fois sur 10 sur les céréales.

---

## Étape 2 — La logique (à venir)

**Score Vert (0-100)** = 60 % éco-score (A+ = 100, A = 85, B = 70, C = 50, D = 30, E = 15, F = 0)
+ 20 % sans huile de palme + 10 % bio + 10 % NOVA (1 = 100 … 4 = 0).

NOVA : on utilise `nova_filled` (officiel ou estimé). À décider : que vaut un produit à palme
« inconnu » (34 %) ? Proposition : la moitié des points, pour ne ni récompenser ni punir l'absence d'info.

**Échange** : pour un produit choisi, garder les produits de la même `sub_category`
(déjà calculée au nettoyage, ex. `en:chocolate-chip-cookies`), avec un Nutri-Score égal ou meilleur, puis trier par Score Vert
et proposer les 3 premiers, avec le gain en points.

## Étape 3 — La preuve (à venir)
- 20 produits très scannés, vérifiés à la main : l'alternative est-elle du même type ? plus verte ? pas pire en Nutri-Score ?
- Sur tout le jeu : % de produits pour lesquels on trouve au moins une alternative, gain moyen.

## Étape 4 — L'appli (à venir)
Streamlit avec un thème sur mesure (`assets/style.css`) : cartes produits animées, jauge de Score
Vert, comparaison avant/après, compteur de panier, entonnoir de nettoyage interactif (Plotly).

---
Contains data from Open Food Facts, available under the Open Database License.
