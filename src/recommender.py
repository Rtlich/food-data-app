"""
recommender.py — ÉTAPE 2b : proposer 3 alternatives plus vertes à un produit.

Règles (dans l'ordre) :
  1. même type de produit : même `sub_category` (ex. en:chocolate-chip-cookies) ;
     s'il y a moins de 3 candidats, on élargit à la catégorie entière (signalé à l'écran) ;
  2. pas pire pour la santé : Nutri-Score égal ou meilleur ;
  3. plus vert : Score Vert strictement supérieur ;
  4. pas le même produit dans un autre format (nom + marque identiques) ;
  5. tri : meilleur Score Vert, puis le plus connu (scans), puis meilleur Nutri-Score ;
  6. options de l'utilisateur : sans huile de palme, bio, vegan.
"""
from __future__ import annotations

import pandas as pd

NUTRI_RANK = {"a": 1, "b": 2, "c": 3, "d": 4, "e": 5}


def _flat(s: pd.Series) -> pd.Series:
    return s.fillna("").str.lower().str.replace(r"[^a-z0-9àâäéèêëîïôöùûüç]", "", regex=True)


def alternatives(df: pd.DataFrame, code: str, n: int = 3, **options) -> tuple[pd.DataFrame, str]:
    """Alternatives d'un produit du jeu de données, repéré par son code-barres."""
    return alternatives_for(df, df.loc[df["code"] == code].iloc[0], n=n, **options)


def alternatives_for(df: pd.DataFrame, p: pd.Series, n: int = 3, palm_free: bool = False,
                     organic: bool = False, vegan: bool = False) -> tuple[pd.DataFrame, str]:
    """Alternatives d'un produit `p` (du jeu de données, ou venu de l'API / d'une photo).
    `p` doit avoir : code, product_name, brand_main, category, sub_category,
    nutriscore_grade, green_score. Renvoie (alternatives avec la colonne `gain`, portée)."""
    code = p["code"]
    rank = df["nutriscore_grade"].map(NUTRI_RANK)
    same_name = (_flat(df["product_name"]) == _flat(pd.Series([p["product_name"]])).iloc[0]) & (
        df["brand_main"] == p["brand_main"])

    base = ((df["category"] == p["category"]) & (df["code"] != code) & ~same_name
            & (rank <= NUTRI_RANK.get(p["nutriscore_grade"], 5))
            & (df["green_score"] > p["green_score"]))
    if palm_free:
        base &= df["palm_oil"].eq("non")
    if organic:
        base &= df["is_organic"]
    if vegan:
        base &= df["is_vegan"]

    base &= df["product_name"].str.contains(r"[A-Za-zÀ-ÿ]{3}", na=False)   # nom lisible par Léa

    # Du plus précis au plus large : même sous-catégorie, puis le tag le plus proche
    # que le produit partage avec d'autres (ex. Cruesli -> mueslis), puis la catégorie.
    scope = "même type de produit"
    cand = df[base & (df["sub_category"] == p["sub_category"])]
    if len(cand) < n:
        in_cat = df["category"] == p["category"]
        tags = [t for t in str(p.get("categories_tags") or "").split(",")
                if t.startswith("en:") and t != p["sub_category"]]
        sizes = {t: (in_cat & df["categories_tags"].str.contains(t + r"(?:,|$)", regex=True, na=False)).sum()
                 for t in tags}
        for tag in sorted((t for t in sizes if sizes[t] <= 0.5 * in_cat.sum()), key=sizes.get):
            wider = df[base & df["categories_tags"].str.contains(tag + r"(?:,|$)", regex=True, na=False)]
            if len(wider) >= n:
                cand, scope = wider, f"type proche ({tag.replace('en:', '')})"
                break
        else:
            cand, scope = df[base], "même catégorie (pas assez de produits du même type)"

    cand = (cand.assign(_rank=rank[cand.index])
                .sort_values(["green_score", "popularity", "_rank"], ascending=[False, False, True])
                .drop_duplicates(subset=["product_name", "brand_main"])
                .head(n).drop(columns="_rank"))
    cand = cand.assign(gain=(cand["green_score"] - p["green_score"]).round(1))
    return cand, scope


def best_in(df: pd.DataFrame, category: str | None = None, sub_category: str | None = None,
            nutri_max: str | None = None, n: int = 5) -> pd.DataFrame:
    """Les produits au meilleur Score Vert d'un rayon (sert à l'accueil et au chatbot)."""
    m = pd.Series(True, index=df.index)
    if category:
        m &= df["category"] == category
    if sub_category:
        m &= df["sub_category"] == sub_category
    if nutri_max:
        m &= df["nutriscore_grade"].map(NUTRI_RANK) <= NUTRI_RANK[nutri_max]
    return (df[m].sort_values(["green_score", "popularity"], ascending=False)
                 .drop_duplicates(subset=["product_name", "brand_main"]).head(n))
