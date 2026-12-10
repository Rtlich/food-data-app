"""
prepare_app_data.py — prépare la base de l'APPLI à partir du notebook de nettoyage.

Entrée  : data/clean/food_data_app.csv  (exporté par notebooks/Food_Data_Nettoyage.ipynb)
Sortie  : data/clean/products_app.parquet (lu par l'appli Streamlit, versionné sur GitHub)
          data/clean/app_prep_log.csv     (ce qui a été retiré ici, et pourquoi)

1. On garde les 39 colonnes retenues dans le notebook (COLONNES_APP), sans les modifier.
2. Deux nettoyages que le notebook ne fait pas encore (chiffrés dans le journal) :
     P1 — nom sans au moins 2 lettres (« . », « 1 », code-barres recopié) -> retiré
     P2 — fiche jumelle : même nom + marque + quantité (sans majuscules, accents,
          ponctuation ; quantité en grammes), codes différents -> on garde la plus complète
3. On AJOUTE les colonnes dont l'appli a besoin, toutes calculées à partir des colonnes
   du notebook (jamais de valeur inventée) :
     category, category_label, brand_main, palm_oil, is_organic, is_vegan, is_vegetarian,
     quantity_g, sub_category, nova_filled, nova_source, nutrition_suspect, popularity

Choix respectés du notebook : NOVA n'est pas estimé (vide = « inconnu », 50 points neutres
dans le Score Vert) ; les scores numériques ne sont pas bornés dans les données.

Lancer :  python src/prepare_app_data.py  [chemin/vers/food_data_app.csv]
"""
import sys

import numpy as np
import pandas as pd

from cleaning import most_specific_category, parse_grams, strip_accents
from config import CLEAN_DIR, SOURCE_MENTION

SOURCE = CLEAN_DIR / "food_data_app.csv"
OUT = CLEAN_DIR / "products_app.parquet"
LOG = CLEAN_DIR / "app_prep_log.csv"

COLONNES_APP = [
    # A. Dimension environnementale
    "environmental_score_grade", "environmental_score_score", "ingredients_from_palm_oil_n",
    "huile_palme", "labels_tags", "bio", "ingredients_analysis_tags", "palme_source", "palme_a_verifier",
    # B. Dimension descriptive
    "code", "product_name", "brands", "categorie", "categories_tags", "countries_tags",
    "quantity", "ingredients_text", "ingredients_n",
    # C. Dimension nutritionnelle
    "nutriscore_grade", "nutriscore_score", "nova_group", "fat_100g", "saturated-fat_100g",
    "sugars_100g", "proteins_100g", "fiber_100g", "carbohydrates_100g", "energy-kcal_100g", "energy-kj_100g",
    # D. Variables transformées et encodées
    "eco_encoded", "nutri_encoded", "quantite_num", "unite", "vendu_france",
    # E. Contrôle qualité
    "anomalie_gras", "anomalie_sucres", "anomalie_ingredients", "obsolete", "completeness",
]
CATEGORIE_TO_KEY = {"Biscuits": "biscuits", "Céréales": "breakfast_cereals", "Chocolats": "chocolates"}


def flat(s: pd.Series) -> pd.Series:
    return (s.fillna("").astype(str).map(strip_accents).str.lower()
             .str.replace(r"[^a-z0-9]", "", regex=True))


def main(source=SOURCE):
    raw = pd.read_csv(source, dtype={"code": str}, low_memory=False)
    missing = [c for c in COLONNES_APP if c not in raw.columns]
    if missing:
        raise SystemExit(f"Colonnes absentes du fichier du notebook : {missing}")
    df = raw[COLONNES_APP].copy()
    log = []

    def note(rule, desc, why, mask):
        for cat, g in df.groupby("categorie"):
            log.append({"regle": rule, "categorie": cat, "description": desc, "pourquoi": why,
                        "lignes_avant": len(g), "lignes_retirees": int(mask[g.index].sum())})

    # P1 — noms illisibles
    bad_name = ~df["product_name"].astype(str).str.contains(r"[^\W\d_].*[^\W\d_]")
    note("P1", "Nom sans au moins 2 lettres", "Léa ne peut pas reconnaître le produit", bad_name)
    df = df.loc[~bad_name].copy()

    # P2 — fiches jumelles (le notebook dédoublonne les codes, pas les fiches)
    brand = flat(df["brands"].fillna("").str.split(",").str[0])
    qty = df["quantity"].map(parse_grams).map(lambda g: f"{g:g}g", na_action="ignore").fillna(flat(df["quantity"]))
    key = flat(df["product_name"]) + "|" + brand + "|" + qty
    df = df.assign(_key=key, _brand=brand).sort_values("completeness", ascending=False)
    twin = df["_brand"].ne("") & df["_key"].duplicated(keep="first")
    note("P2", "Fiche jumelle (même nom + marque + quantité, codes différents) : on garde la plus complète",
         "Sinon le même produit serait proposé plusieurs fois", twin)
    df = df.loc[~twin].drop(columns=["_key", "_brand"])

    # --- Colonnes ajoutées pour l'appli (dérivées des colonnes du notebook)
    tags = df["ingredients_analysis_tags"].fillna("").str.lower()
    df["category"] = df["categorie"].map(CATEGORIE_TO_KEY)
    df["category_label"] = df["categorie"]
    df["brand_main"] = df["brands"].fillna("").str.split(",").str[0].str.strip().replace("", "Sans marque")
    palm = pd.Series("inconnu", index=df.index)
    palm[df["palme_a_verifier"].astype(bool) | tags.str.contains("en:may-contain-palm-oil")] = "peut-être"
    palm[df["huile_palme"].eq(0)] = "non"
    palm[df["huile_palme"].eq(1)] = "oui"
    df["palm_oil"] = palm
    df["is_organic"] = df["bio"].eq(1)
    df["is_vegan"] = tags.str.contains(r"en:vegan(?:,|$)")
    df["is_vegetarian"] = tags.str.contains(r"en:vegetarian(?:,|$)")
    df["quantity_g"] = df["quantite_num"].where(df["unite"].eq("g"))
    df["sub_category"] = most_specific_category(df)
    df["nova_filled"] = df["nova_group"]                     # pas d'estimation (choix du notebook)
    df["nova_source"] = np.where(df["nova_group"].notna(), "officiel", "inconnu")
    df["nutrition_suspect"] = (df["anomalie_gras"].astype(bool) | df["anomalie_sucres"].astype(bool)
                               | (df["energy-kcal_100g"] < 150))
    df["popularity"] = (df["completeness"].fillna(0) * 100).round().astype(int)   # pas de scans dans la base

    df = df.sort_values(["category", "completeness"], ascending=[True, False]).reset_index(drop=True)
    df.to_parquet(OUT, index=False)
    pd.DataFrame(log).to_csv(LOG, index=False, encoding="utf-8-sig")

    print(f"[app] {len(raw):,} produits du notebook -> {len(df):,} produits pour l'appli")
    print(pd.DataFrame(log).pivot_table(index="regle", columns="categorie", values="lignes_retirees").to_string())
    print(df["palm_oil"].value_counts().to_string())
    print(f"[app] -> {OUT.name}, {LOG.name}  ·  {SOURCE_MENTION}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else SOURCE)
