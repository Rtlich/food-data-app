"""
config.py — Tous les réglages du projet au même endroit.

Rôle : chemins des fichiers, catégories retenues, colonnes gardées, échelles
de notes. Les autres scripts importent ce fichier au lieu de répéter ces valeurs.
"""
from pathlib import Path
import sys

# Les rapports contiennent des accents : on force l'UTF-8 pour la console Windows.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# --- Chemins -----------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"          # CSV d'origine (non modifiés)
CLEAN_DIR = ROOT / "data" / "clean"      # résultats du nettoyage
DOCS_DIR = ROOT / "docs"                 # rapports générés

CLEAN_FILE = CLEAN_DIR / "products_clean.parquet"
CLEAN_CSV = CLEAN_DIR / "products_clean.csv"
LOG_FILE = CLEAN_DIR / "cleaning_log.csv"
CHECKS_FILE = CLEAN_DIR / "quality_checks.csv"
# Base de l'appli : sortie du notebook de nettoyage, préparée par src/prepare_app_data.py
APP_FILE = CLEAN_DIR / "products_app.parquet"
APP_LOG = CLEAN_DIR / "app_prep_log.csv"
EVAL_FILE = CLEAN_DIR / "evaluation.csv"

# --- Catégories (ordre = priorité si un produit est dans 2 fichiers) ---------
CATEGORIES = {
    "biscuits": "Biscuits",
    "breakfast_cereals": "Céréales du petit-déjeuner",
    "chocolates": "Chocolats",
}

# --- Colonnes gardées après nettoyage ----------------------------------------
KEEP_COLUMNS = [
    "code", "product_name", "brands", "quantity",
    "nutriscore_grade", "nutriscore_score", "nova_group",
    "environmental_score_grade", "environmental_score_score",
    "ingredients_analysis_tags", "ingredients_from_palm_oil_n",
    "labels_tags", "categories_tags", "countries_tags",
    "allergens_tags", "additives_tags",          # pour le chatbot (« contient du gluten ? »)
    "additives_n", "scans_n", "completeness",
    "energy-kcal_100g", "fat_100g", "saturated-fat_100g",
    "carbohydrates_100g", "sugars_100g", "fiber_100g",
    "proteins_100g", "salt_100g",
    "ingredients_text",
]

# Nutriments exprimés en grammes pour 100 g : une valeur > 100 est impossible.
GRAMS_100G = [
    "fat_100g", "saturated-fat_100g", "carbohydrates_100g", "sugars_100g",
    "fiber_100g", "proteins_100g", "salt_100g",
]
KCAL_MAX = 900  # 100 g de graisse pure = 900 kcal : au-delà, c'est impossible

# Cohérence énergie / nutriments (facteurs officiels UE, règlement 1169/2011) :
# kcal ≈ 9 × lipides + 4 × glucides + 4 × protéines + 2 × fibres.
# Écart toléré : 25 % ou 60 kcal (arrondis des étiquettes, polyols, alcool...).
KCAL_TOLERANCE_PCT = 0.25
KCAL_TOLERANCE_ABS = 60

# Sous-catégorie : il faut assez de produits dans un groupe pour proposer des alternatives.
MIN_SUBCATEGORY_SIZE = 15

# --- Échelles de notes ---------------------------------------------------------
ECO_GRADES = ["a-plus", "a", "b", "c", "d", "e", "f"]
NUTRI_GRADES = ["a", "b", "c", "d", "e"]

SOURCE_MENTION = (
    "Contains data from Open Food Facts, available under the Open Database License."
)
