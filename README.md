# 🌱 Score Vert — échanger son paquet pour un produit plus vert

Projet Python M1 · Food Data App Challenge · Open Food Facts

**Léa, 22 ans, étudiante**, veut remplacer ses biscuits, céréales et chocolats habituels par des produits
**du même type, aussi bons pour sa santé, plus verts et sans huile de palme**, sans passer 10 minutes en rayon.

## L'appli

| Page | Ce qu'elle fait |
|---|---|
| 🔐 Connexion | Comptes avec mot de passe haché (PBKDF2-SHA256) · compte de démo `lea` / `scorevert2026` |
| 🏠 Accueil | Chiffres clés, comment ça marche, champions du Score Vert |
| 🔄 Échanger | Recherche floue du produit → Score Vert détaillé → 3 alternatives (+ filtres sans palme, bio, vegan) |
| 📷 Scanner | Photo du code-barres (OpenCV) ou code saisi → Score Vert ; API Open Food Facts si le produit est absent · calculateur manuel |
| 💬 Assistant | Questions en français sur les produits ; réponses **calculées à partir des données**, reformulées par Claude si une clé est fournie (garde-fou : aucun chiffre inventé) |
| 🛒 Mon panier vert | Échanges enregistrés, points gagnés, avant / après |
| 🧹 Données & preuve | Nettoyage, logique, preuve chiffrée |

### Le Score Vert (0-100), notre logique
**60 % éco-score** (A+ 100 … F 0) + **20 % huile de palme** (sans 100 · inconnu 50 · à vérifier 25 · avec 0)
+ **10 % bio** + **10 % NOVA** (1 → 100 … 4 → 0, inconnu → 50).
Alternatives : même sous-catégorie (ou type proche), **Nutri-Score égal ou meilleur**, Score Vert plus élevé.

### La preuve (`python src/evaluation.py`, 300 produits tirés au hasard)
| Mesure | Résultat |
|---|---:|
| Produits avec au moins une alternative | 100 % |
| Gain moyen de la 1re alternative | +38 points |
| Alternatives au Nutri-Score égal ou meilleur | 100 % |
| Alternatives du même type exact | 93 % |
| Alternatives sans huile de palme | 95 % |

## Données et nettoyage
1. `notebooks/Food_Data_Nettoyage.ipynb` : nettoyage, palme, cohérences, encodage → `food_data_app.csv` (39 colonnes retenues).
2. `python src/prepare_app_data.py` : retire les noms illisibles (8) et les fiches jumelles (905), ajoute les colonnes
   de l'appli → `data/clean/products_app.parquet` (**31 519 produits**).
3. `notebooks/01_visualisation_donnees.ipynb` : boîtes à moustaches, valeurs manquantes, avant / après.

## Lancer en local
```bash
pip install -r requirements.txt
python src/prepare_app_data.py     # après avoir exporté food_data_app.csv dans data/clean/
python src/evaluation.py           # (optionnel) recalcule la preuve
streamlit run app.py
```
Pour l'assistant reformulé par Claude (optionnel) : `ANTHROPIC_API_KEY` dans `.streamlit/secrets.toml`
(ou dans les secrets de Streamlit Cloud). Sans clé, l'assistant répond quand même avec les chiffres calculés.

## Organisation
```
app.py                  point d'entrée : connexion + menu
pages/                  une page = un fichier (0_connexion … 6_donnees)
assets/style.css        design (hero animé, cartes, anneaux de score)
src/green_score.py      calcul du Score Vert
src/recommender.py      recherche des 3 alternatives
src/scanner.py          lecture du code-barres + API Open Food Facts
src/chatbot.py          assistant (compréhension, calcul, reformulation Claude)
src/auth.py             comptes et panier (SQLite)
src/prepare_app_data.py base de l'appli à partir du notebook
src/evaluation.py       preuve chiffrée
```

## Source
Contains data from Open Food Facts, available under the Open Database License.
