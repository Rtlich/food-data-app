<p align="center"><img src="assets/logo.svg" width="420" alt="EcoBite"></p>

# EcoBite — Every bite counts.
**Live app:** https://ecobite.streamlit.app/


M1 Python project · Food Data App Challenge · Open Food Facts

**Léa, 22, a student**, wants to replace her usual biscuits, breakfast cereals and chocolates with products
that are **the same kind of product, just as good for her health, greener and free of palm oil**, without
spending ten minutes in the supermarket aisle.

EcoBite finds them for her. The app interface is in French.

## The app

| Page (French title) | What it does |
|---|---|
| 🔐 Login (*Connexion*) | Accounts with hashed passwords (PBKDF2-SHA256) · shared demo account `lea` / `Lea2002` |
| 🏠 Home (*Accueil*) | Key figures, intro video, how it works, Green Score champions (with photos) |
| 🛍️ Catalogue | Products **with photos** and their computed Green Score · filters: aisle, palm-oil free, organic, Nutri-Score, minimum score |
| 🔄 Swap (*Échanger mon produit*) | Fuzzy product search → detailed Green Score → 3 greener alternatives (filters: palm-oil free, organic, vegan) |
| 📷 Scanner | Photo of a **QR code** or barcode (OpenCV), or typed code → Green Score; Open Food Facts API if the product is not in our data · manual calculator |
| 💬 Assistant | Questions about products in French; answers **computed from the data**, optionally rephrased by an AI (safeguard: no invented numbers) |
| 🛒 My green basket (*Mon panier vert*) | Saved swaps, points earned, **+30 points goal**, before / after chart |
| 🔐 My account & my data (*Mon compte & mes données*) | GDPR rights: view, download (JSON), correct and delete your data |
| 🔒 Privacy (*Confidentialité*) | Privacy policy (GDPR), available before and after login |

### The swap concept and points
Léa keeps her habits: EcoBite suggests a product of **the same kind**, with an **equal or better Nutri-Score**,
but **greener**. The difference in Green Score is the number of **points earned**:
+1 to +9 small step · +10 to +29 good swap · **+30 or more: you move to a product with an excellent score**.
In "My green basket", the goal is to reach **+30 points**.

### The Green Score (0-100)
**60 % eco-score** (A+ 100 … F 0) + **20 % palm oil** (none 100 · unknown 50 · to check 25 · contains 0)
+ **10 % organic** + **10 % NOVA** (1 → 100 … 4 → 0, unknown → 50).
Missing information gets half the points: a product is neither rewarded nor penalised for missing data.

| Green Score | 75 and above | 55 to 74 | 35 to 54 | below 35 |
|---|---|---|---|---|
| Level | Excellent | Good | Average | Poor |

Example: *Prince goût chocolat* (LU), eco-score E, contains palm oil, not organic, NOVA 4 →
0.6 × 15 + 0.2 × 0 + 0.1 × 0 + 0.1 × 0 = **9 / 100**. Its first alternative, *Twibio figue*
(Le Moulin du Pivert), scores **90 / 100**: a gain of **+81 points**.

**Nutri-Score** is not computed by the app: it comes from Open Food Facts (official 2023 algorithm) and is used
as a filter, so an alternative is never worse for health than the original product.

### The evidence (`python src/evaluation.py`, 300 randomly drawn products)
| Measure | Result |
|---|---:|
| Products with at least one alternative | 100 % |
| Average gain of the first alternative | +38 points |
| Alternatives with an equal or better Nutri-Score | 100 % |
| Alternatives of exactly the same type | 93 % |
| Palm-oil-free alternatives | 95 % |

## Data and cleaning
1. **`notebooks/Food_Data_Nettoyage.ipynb` is the cleaning step**: impossible values, palm oil, consistency
   checks, encoding → `food_data_app.csv`, of which the **39 columns** listed in `colonnes_app` are kept
   (environmental, descriptive, nutritional, encoded and quality-control variables).
   (`src/cleaning.py` is an older pipeline, no longer used by the app.)
2. `python src/prepare_app_data.py` removes unreadable names (8) and duplicate product sheets (905), then adds
   the columns the app needs → `data/clean/products_app.parquet` (**31,519 products**).
3. `notebooks/01_visualisation_donnees.ipynb`: box plots, missing values, before / after cleaning.

## Run locally
```bash
pip install -r requirements.txt
python src/prepare_app_data.py     # after exporting food_data_app.csv to data/clean/
python src/evaluation.py           # (optional) recompute the evidence
python src/fetch_images.py 400     # (optional) pre-fetch photos of the 400 most popular products
streamlit run app.py
```

### AI rephrasing for the assistant (optional)
Without a key, the assistant already answers with the computed figures. With a free key, an AI rephrases the
answers into natural sentences; an answer containing a number that is not in the data is rejected.
- **Groq** (Llama): create a key at https://console.groq.com/keys (`gsk_…`)
- **Gemini** (Google): create a key at https://aistudio.google.com/apikey (`AIza…`)

The team sets the key once, for everyone, in `.streamlit/secrets.toml` (or in the Streamlit Cloud secrets).
Users never see or enter a key; they only switch on "Réponses plus naturelles" in the assistant.
```toml
GROQ_API_KEY = "gsk_..."
# GEMINI_API_KEY = "AIza..."
```

## Personal data (GDPR)
Data minimisation (no email address, optional first name), dated consent at sign-up, rights exercised directly
in the app (access, JSON export, correction, deletion), automatic deletion after 12 months without login,
photos and questions never stored, external AI only with explicit consent, self-hosted font, no tracking cookies.
Details and record of processing activities: [docs/RGPD.md](docs/RGPD.md).
Contact: r_tlich@stu-psbedu.paris or sabrine.bendimerad1@gmail.com.

## Deploy (free, open to everyone)
1. The code is on GitHub (the repository must be **public** for the free plan).
2. On https://share.streamlit.io: sign in with GitHub → **Create app** → pick the repository, the `master`
   branch and the `app.py` file → choose a URL → **Deploy**.
3. (Optional) **Settings → Secrets**: add `GROQ_API_KEY = "gsk_..."` for AI rephrasing.
4. The `(https://ecobite.streamlit.app)` address works for everyone, on computers and phones.

Note: accounts are stored in a SQLite file. On Streamlit Cloud this file is reset when the app restarts
(the demo account `lea` is recreated automatically).

## Project structure
```
app.py                   entry point: login + navigation
pages/                   one page per file (0_connexion, 1_accueil, 1b_catalogue … 7_confidentialite)
assets/style.css         design (animated header, cards, score rings)
assets/logo*.svg         EcoBite logo (full, white, icon) · favicon.png
assets/ecobite_intro.mp4 intro video (68 s)
static/fonts/            self-hosted font (SIL Open Font License)
src/green_score.py       Green Score computation
src/recommender.py       search for the 3 alternatives
src/scanner.py           QR code / barcode reading + Open Food Facts API (product, photo)
src/fetch_images.py      polite photo pre-fetching (1 request per second)
src/chatbot.py           assistant (understanding, computation, optional AI rephrasing)
src/auth.py              accounts, basket and GDPR rights (SQLite)
src/prepare_app_data.py  app dataset built from the notebook export
src/evaluation.py        evidence figures
docs/RGPD.md             GDPR record of processing and checklist
```

## Source
Product photos: Open Food Facts contributors, CC BY-SA licence.
Contains data from Open Food Facts, available under the Open Database License.
