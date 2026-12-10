"""
evaluation.py — ÉTAPE 3 : la preuve que l'échange marche, en chiffres.

On tire au hasard N produits (même nombre par rayon), on demande 3 alternatives à
chacun, et on mesure :
  - couverture     : % de produits pour lesquels on trouve au moins une alternative ;
  - gain moyen     : points de Score Vert gagnés avec la 1re alternative ;
  - même type      : % d'alternatives de la même sous-catégorie (le reste = type proche) ;
  - santé          : % d'alternatives au Nutri-Score égal ou meilleur (doit faire 100 %) ;
  - palme          : % d'alternatives sans huile de palme, contre % des produits de départ.

Lancer :  python src/evaluation.py   (écrit data/clean/evaluation.csv)
"""
import pandas as pd

from config import APP_FILE, EVAL_FILE
from green_score import add_green_score
from recommender import NUTRI_RANK, alternatives


def evaluate(df: pd.DataFrame, n_per_category: int = 100, seed: int = 42) -> tuple[dict, pd.DataFrame]:
    sample = df.groupby("category").sample(n=n_per_category, random_state=seed)
    rows = []
    for p in sample.itertuples():
        alts, scope = alternatives(df, p.code, n=3)
        rows.append({"code": p.code, "categorie": p.category, "produit": p.product_name,
                     "score": p.green_score, "palme_depart": p.palm_oil == "oui",
                     "nb_alternatives": len(alts), "portee": scope,
                     "gain_1re": alts["gain"].iloc[0] if len(alts) else 0.0,
                     "meme_type": (alts["sub_category"] == p.sub_category).mean() if len(alts) else None,
                     "nutri_ok": (alts["nutriscore_grade"].map(NUTRI_RANK) <= NUTRI_RANK[p.nutriscore_grade]).mean()
                                 if len(alts) else None,
                     "alt_sans_palme": (alts["palm_oil"] == "non").mean() if len(alts) else None})
    res = pd.DataFrame(rows)
    return summarize(res), res


def summarize(res: pd.DataFrame) -> dict:
    """Les chiffres clés à partir du détail (aussi utilisé par la page « Données & preuve »)."""
    found = res[res["nb_alternatives"] > 0]
    return {
        "produits testés": len(res),
        "au moins 1 alternative (%)": round(100 * len(found) / len(res), 1),
        "gain moyen 1re alternative (points)": round(found["gain_1re"].mean(), 1),
        "alternatives du même type (%)": round(100 * found["meme_type"].mean(), 1),
        "alternatives au Nutri-Score égal ou meilleur (%)": round(100 * found["nutri_ok"].mean(), 1),
        "alternatives sans huile de palme (%)": round(100 * found["alt_sans_palme"].mean(), 1),
        "produits de départ avec huile de palme (%)": round(100 * res["palme_depart"].mean(), 1),
    }


if __name__ == "__main__":
    data = add_green_score(pd.read_parquet(APP_FILE))
    summary, detail = evaluate(data)
    detail.to_csv(EVAL_FILE, index=False, encoding="utf-8-sig")
    for k, v in summary.items():
        print(f"{k:<52} {v}")
