<p align="center"><img src="assets/logo.svg" width="420" alt="EcoBite"></p>

# EcoBite — Chaque bouchée compte.

Projet Python M1 · Food Data App Challenge · Open Food Facts

**Léa, 22 ans, étudiante**, veut remplacer ses biscuits, céréales et chocolats habituels par des produits
**du même type, aussi bons pour sa santé, plus verts et sans huile de palme**, sans passer 10 minutes en rayon.

## L'appli

| Page | Ce qu'elle fait |
|---|---|
| 🔐 Connexion | Comptes avec mot de passe haché (PBKDF2-SHA256) · compte de démo `lea` / `Lea2002` |
| 🏠 Accueil | Chiffres clés, comment ça marche, champions du Score Vert (avec photos) |
| 🛍️ Catalogue | Les produits **en photo** avec leur Score Vert calculé · filtres rayon, sans palme, bio, Nutri-Score, score minimum |
| 🔄 Échanger | Recherche floue du produit → Score Vert détaillé → 3 alternatives (+ filtres sans palme, bio, vegan) |
| 📷 Scanner | Photo du **QR code** ou du code-barres (OpenCV), ou code saisi → Score Vert ; API Open Food Facts si le produit est absent · calculateur manuel |
| 💬 Assistant | Questions en français sur les produits ; réponses **calculées à partir des données**, reformulées par une IA **gratuite** (Groq / Gemini) si une clé est fournie (garde-fou : aucun chiffre inventé) |
| 🔐 Mon compte & mes données | Droits RGPD : voir, télécharger (JSON), corriger, supprimer ses données |
| 🔒 Confidentialité | Politique de confidentialité (RGPD), accessible avant et après connexion |
| 🛒 Mon panier vert | Échanges enregistrés, points gagnés, **objectif +30 points**, avant / après |

### Le concept d'échange et les points
Tu gardes tes habitudes : EcoBite te propose un produit **du même type**, au **Nutri-Score égal ou meilleur**,
mais **plus vert**. La différence de Score Vert = les **points gagnés** :
+1 à +9 petit pas · +10 à +29 bon échange · **+30 et plus : tu passes à un produit au score excellent**.
Dans « Mon panier vert », l'objectif est d'atteindre **+30 points**.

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
1. **`notebooks/Food_Data_Nettoyage.ipynb` = le nettoyage** : valeurs impossibles, palme, cohérences, encodage
   → `food_data_app.csv`, dont on garde les **39 colonnes** de `colonnes_app` (environnement, description,
   nutrition, encodage, contrôle qualité). (`src/cleaning.py` est un ancien pipeline, non utilisé.)
2. `python src/prepare_app_data.py` : retire les noms illisibles (8) et les fiches jumelles (905), ajoute les colonnes
   de l'appli → `data/clean/products_app.parquet` (**31 519 produits**).
3. `notebooks/01_visualisation_donnees.ipynb` : boîtes à moustaches, valeurs manquantes, avant / après.

## Lancer en local
```bash
pip install -r requirements.txt
python src/prepare_app_data.py     # après avoir exporté food_data_app.csv dans data/clean/
python src/evaluation.py           # (optionnel) recalcule la preuve
python src/fetch_images.py 400     # (optionnel) pré-charge les photos des 400 produits les plus populaires
streamlit run app.py
```

### Chatbot avec une clé gratuite (optionnel)
Sans clé, l'assistant répond déjà avec les chiffres calculés. Avec une clé gratuite, une IA reformule en
phrases naturelles (elle ne peut ajouter aucun chiffre : la réponse est rejetée sinon).
- **Groq** (Llama) : créer une clé sur https://console.groq.com/keys (`gsk_…`)
- **Gemini** (Google) : créer une clé sur https://aistudio.google.com/apikey (`AIza…`)

La clé est réglée par l'équipe, pour tout le monde, dans `.streamlit/secrets.toml` (ou les secrets de
Streamlit Cloud) ; elle n'est jamais demandée aux utilisateurs, qui activent seulement « Réponses plus
naturelles » dans l'assistant :
```toml
GROQ_API_KEY = "gsk_..."
# GEMINI_API_KEY = "AIza..."
```

## Données personnelles (RGPD)
Minimisation (pas d'e-mail, prénom facultatif), consentement daté à l'inscription, droits exercés dans l'appli
(accès, export JSON, rectification, effacement), suppression automatique après 12 mois sans connexion,
photos et questions jamais enregistrées, IA externe seulement avec accord, police hébergée localement,
aucun cookie de suivi. Détails et registre des traitements : [docs/RGPD.md](docs/RGPD.md).

## Déployer (gratuit, accessible à tout le monde)
1. Le code est sur GitHub (dépôt **public** pour l'offre gratuite).
2. Sur https://share.streamlit.io : se connecter avec GitHub → **Create app** → choisir le dépôt,
   la branche `master` et le fichier `app.py` → URL au choix (ex. `ecobite`) → **Deploy**.
3. (Optionnel) **Settings → Secrets** : coller `GROQ_API_KEY = "gsk_..."` pour le chatbot reformulé.
4. L'adresse `https://<nom>.streamlit.app` est utilisable par tout le monde, sur ordinateur et téléphone.

À savoir : les comptes créés sont stockés dans un fichier SQLite ; sur Streamlit Cloud il est remis à
zéro quand l'appli redémarre (le compte de démo `lea` est recréé automatiquement).

## Organisation
```
app.py                  point d'entrée : connexion + menu
pages/                  une page = un fichier (0_connexion, 1_accueil, 1b_catalogue … 5_panier)
assets/style.css        design (hero animé, cartes, anneaux de score)
assets/logo*.svg        logo EcoBite (complet, blanc, icône) · favicon.png
assets/ecobite_intro.mp4 vidéo de présentation (68 s)
src/green_score.py      calcul du Score Vert
src/recommender.py      recherche des 3 alternatives
src/scanner.py          lecture du QR code / code-barres + API Open Food Facts (produit, photo)
src/fetch_images.py     pré-chargement poli des photos (1 requête/s)
src/chatbot.py          assistant (compréhension, calcul, reformulation Groq / Gemini / Claude)
src/auth.py             comptes et panier (SQLite)
src/prepare_app_data.py base de l'appli à partir du notebook
src/evaluation.py       preuve chiffrée
```

## Source
Photos des produits : Open Food Facts (contributeurs), licence CC BY-SA.
Contains data from Open Food Facts, available under the Open Database License.
