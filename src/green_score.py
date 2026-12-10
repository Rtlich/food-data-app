"""
green_score.py — ÉTAPE 2a : le SCORE VERT (0-100), notre indicateur maison.

Il n'existe dans aucune colonne : il combine 4 informations environnementales.

    Score Vert = 60 % éco-score  +  20 % huile de palme  +  10 % bio  +  10 % NOVA

| Critère      | Points (sur 100)                                                    |
|--------------|---------------------------------------------------------------------|
| Éco-score    | A+ 100 · A 85 · B 70 · C 50 · D 30 · E 15 · F 0                     |
| Huile palme  | sans 100 · inconnu 50 · peut-être 25 · avec 0                       |
| Bio          | oui 100 · non 0                                                     |
| NOVA         | 1 → 100 · 2 → 67 · 3 → 33 · 4 → 0  (NOVA officiel, ou estimé)       |

Décision « palme inconnue = 50 » : ne ni récompenser ni punir l'absence d'information
(34 % des produits). « Peut-être » = 25 : un risque, mais pas une certitude.

Le même calcul sert à tout le jeu de données (vectorisé) et à un seul produit venu de
l'API Open Food Facts ou d'une photo (fonction `score_one`).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

WEIGHTS = {"eco": 0.60, "palm": 0.20, "bio": 0.10, "nova": 0.10}
ECO_POINTS = {"a-plus": 100, "a": 85, "b": 70, "c": 50, "d": 30, "e": 15, "f": 0}
PALM_POINTS = {"non": 100, "inconnu": 50, "peut-être": 25, "oui": 0}
NOVA_POINTS = {1: 100, 2: 67, 3: 33, 4: 0}

CRITERIA_LABELS = {"eco": "Éco-score", "palm": "Sans huile de palme", "bio": "Bio", "nova": "Peu transformé (NOVA)"}


def add_green_score(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les points de chaque critère (pts_*) et le Score Vert (green_score) à tout le jeu."""
    df = df.copy()
    df["pts_eco"] = df["environmental_score_grade"].map(ECO_POINTS).astype(float)
    df["pts_palm"] = df["palm_oil"].map(PALM_POINTS).fillna(50).astype(float)
    df["pts_bio"] = np.where(df["is_organic"], 100.0, 0.0)
    df["pts_nova"] = df["nova_filled"].map(NOVA_POINTS).fillna(50).astype(float)
    df["green_score"] = sum(WEIGHTS[k] * df[f"pts_{k}"] for k in WEIGHTS).round(1)
    return df


def score_one(eco_grade: str | None, palm: str = "inconnu", organic: bool = False,
              nova: int | None = None) -> dict:
    """Score Vert d'un seul produit + détail des points. Une info absente vaut 50 (neutre),
    sauf l'éco-score : sans lui, pas de Score Vert (renvoie score None)."""
    if eco_grade not in ECO_POINTS:
        return {"score": None, "details": {}, "reason": "éco-score inconnu"}
    pts = {"eco": ECO_POINTS[eco_grade], "palm": PALM_POINTS.get(palm, 50),
           "bio": 100 if organic else 0, "nova": NOVA_POINTS.get(nova, 50)}
    return {"score": round(sum(WEIGHTS[k] * pts[k] for k in WEIGHTS), 1),
            "details": {k: {"points": pts[k], "poids": WEIGHTS[k],
                            "contribution": round(WEIGHTS[k] * pts[k], 1)} for k in WEIGHTS}}


def breakdown(row: pd.Series) -> pd.DataFrame:
    """Tableau « d'où viennent les points » pour un produit du jeu de données."""
    return pd.DataFrame([{"Critère": CRITERIA_LABELS[k], "Points": row[f"pts_{k}"],
                          "Poids": f"{int(WEIGHTS[k] * 100)} %",
                          "Contribution": round(WEIGHTS[k] * row[f"pts_{k}"], 1),
                          "Maximum": WEIGHTS[k] * 100} for k in WEIGHTS])


def score_label(score: float | None) -> tuple[str, str]:
    """Libellé et couleur d'affichage d'un Score Vert."""
    if score is None or pd.isna(score):
        return "Inconnu", "#9aa5a0"
    if score >= 75:
        return "Excellent", "#1e8a4c"
    if score >= 55:
        return "Bon", "#5aa832"
    if score >= 35:
        return "Moyen", "#e0a100"
    return "Faible", "#d9534f"
