"""
nova_imputation.py — ÉTAPE 1c : deviner le NOVA manquant (32 % des produits propres).

NOVA = degré de transformation d'un aliment, de 1 à 4 :
  1 = brut ou peu transformé (flocons d'avoine), 2 = ingrédient culinaire (beurre, sucre),
  3 = transformé (pain, fromage), 4 = ultra-transformé (additifs, arômes, émulsifiants...).
Open Food Facts le calcule à partir de la liste d'ingrédients : sans liste, pas de NOVA.

Méthode « des produits qui se ressemblent », en cascade :
  1. le produit a une liste d'ingrédients -> NOVA du produit le plus proche par ses ingrédients
  2. sinon -> vote des 5 produits les plus proches par nom + marque + catégories
  3. sinon -> valeur la plus fréquente de la catégorie (pas la moyenne : NOVA est un niveau,
     3,6 n'existe pas, et la moyenne se trompe beaucoup sur les céréales)
On compare à l'intérieur d'une même catégorie (biscuits avec biscuits).

Preuve : sur les produits dont on CONNAÎT le NOVA, on en cache 25 %, on les devine,
et on compte les bonnes réponses. Le rapport est écrit dans docs/02b_nova.md.

Le NOVA d'origine n'est jamais écrasé : on ajoute
  nova_filled  (NOVA d'origine, ou estimé si manquant)
  nova_source  ("officiel", "estimé : ingrédients", "estimé : produits proches", "estimé : catégorie")
"""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.neighbors import NearestNeighbors

from config import DOCS_DIR, SOURCE_MENTION

K_VOTE = 5          # nombre de voisins qui votent (méthode 2)
TEST_SIZE = 0.25    # part des produits connus cachés pour la preuve
SEED = 42


def descriptor(df: pd.DataFrame) -> pd.Series:
    """Texte qui décrit un produit : nom + marque + catégories (ex. « chocolate-chip-cookies »)."""
    return (df["product_name"].fillna("") + " "
            + df["brands"].fillna("").str.replace(" ", "_") + " "
            + df["categories_tags"].fillna("").str.replace(",", " ").str.replace(":", "_")
            ).str.lower()


def _neighbours(train_text, query_text, k, **tfidf):
    """Transforme les textes en vecteurs de mots (TF-IDF) et cherche les k plus proches."""
    vec = TfidfVectorizer(sublinear_tf=True, min_df=2, **tfidf).fit(train_text)
    nn = NearestNeighbors(n_neighbors=k, metric="cosine").fit(vec.transform(train_text))
    return nn.kneighbors(vec.transform(query_text), return_distance=False)


def predict(train: pd.DataFrame, query: pd.DataFrame):
    """Devine le NOVA des lignes de `query` à partir des lignes connues de `train`."""
    y = train["nova_group"].to_numpy()
    pred = pd.Series(train["nova_group"].mode()[0], index=query.index)          # méthode 3
    source = pd.Series("estimé : catégorie", index=query.index)

    if len(query):                                                               # méthode 2
        idx = _neighbours(descriptor(train), descriptor(query), K_VOTE, ngram_range=(1, 2))
        pred[:] = [pd.Series(y[i]).mode()[0] for i in idx]
        source[:] = "estimé : produits proches"

    has_ing_q = query["ingredients_text"].notna()                               # méthode 1
    has_ing_t = train["ingredients_text"].notna()
    if has_ing_q.any() and has_ing_t.sum() > 10:
        idx = _neighbours(train.loc[has_ing_t, "ingredients_text"],
                          query.loc[has_ing_q, "ingredients_text"], 1)
        pred[has_ing_q] = train.loc[has_ing_t, "nova_group"].to_numpy()[idx[:, 0]]
        source[has_ing_q] = "estimé : ingrédients"
    return pred, source


def evaluate(df: pd.DataFrame) -> pd.DataFrame:
    """Cache 25 % des NOVA connus, les devine avec chaque méthode, compte les réussites."""
    rows = []
    for cat, g in df[df["nova_group"].notna()].groupby("category"):
        train, test = train_test_split(g, test_size=TEST_SIZE, random_state=SEED)
        y = test["nova_group"].to_numpy()
        yt = train["nova_group"].to_numpy()

        mean_pred = np.round(np.full(len(test), train["nova_group"].mean()))
        mode_pred = np.full(len(test), train["nova_group"].mode()[0])
        idx = _neighbours(descriptor(train), descriptor(test), K_VOTE, ngram_range=(1, 2))
        knn_pred = np.array([pd.Series(yt[i]).mode()[0] for i in idx])
        casc_pred, _ = predict(train, test)

        # méthode 1 seule, mesurée sur les produits qui ont des ingrédients
        ing = test["ingredients_text"].notna().to_numpy()
        tr_ing = train[train["ingredients_text"].notna()]
        idx_i = _neighbours(tr_ing["ingredients_text"], test.loc[ing, "ingredients_text"], 1)
        ing_pred = tr_ing["nova_group"].to_numpy()[idx_i[:, 0]]

        for method, p, truth in [
            ("Moyenne de la catégorie (arrondie)", mean_pred, y),
            ("Valeur la plus fréquente de la catégorie", mode_pred, y),
            ("5 produits proches (nom + marque + catégories)", knn_pred, y),
            ("Produit le plus proche par ses ingrédients*", ing_pred, y[ing]),
            ("Cascade retenue (1 → 2 → 3)", casc_pred.to_numpy(), y),
        ]:
            rows.append({"categorie": cat, "methode": method, "produits_testes": len(truth),
                         "exact_pct": round(100 * (p == truth).mean(), 1),
                         "ecart_moyen_niveaux": round(float(np.abs(p - truth).mean()), 2)})
    return pd.DataFrame(rows)


def impute(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute nova_filled et nova_source à tout le jeu propre."""
    df = df.copy()
    df["nova_filled"] = df["nova_group"]
    df["nova_source"] = np.where(df["nova_group"].notna(), "officiel", None)
    for cat, g in df.groupby("category"):
        known, missing = g[g["nova_group"].notna()], g[g["nova_group"].isna()]
        if missing.empty:
            continue
        pred, source = predict(known, missing)
        df.loc[missing.index, "nova_filled"] = pred
        df.loc[missing.index, "nova_source"] = source
    df["nova_filled"] = df["nova_filled"].astype(int)
    return df


def write_report(ev: pd.DataFrame, df: pd.DataFrame) -> None:
    L = ["# 02b — NOVA manquant : comment on le devine, et la preuve que ça marche", "",
         "_Généré automatiquement par `src/nova_imputation.py`._", "",
         "**NOVA** = degré de transformation (1 brut … 4 ultra-transformé), calculé par Open Food Facts "
         "à partir des ingrédients. Il compte pour 10 % du Score Vert.", "",
         "## Combien en manque", "",
         "| Catégorie | Produits | NOVA manquant | dont sans liste d'ingrédients |", "|---|---:|---:|---:|"]
    for cat, g in df.groupby("category"):
        m = g["nova_group"].isna()
        L.append(f"| {cat} | {len(g):,} | {m.sum():,} ({100 * m.mean():.0f} %) | "
                 f"{(m & g['ingredients_text'].isna()).sum():,} |")

    L += ["", f"## Test : on cache {int(TEST_SIZE * 100)} % des NOVA connus et on les devine", "",
          "| Catégorie | Méthode | Produits testés | Bonne réponse | Écart moyen (niveaux) |",
          "|---|---|---:|---:|---:|"]
    for _, r in ev.iterrows():
        L.append(f"| {r['categorie']} | {r['methode']} | {r['produits_testes']:,} | "
                 f"**{r['exact_pct']} %** | {r['ecart_moyen_niveaux']} |")
    L += ["", "\\* mesurée seulement sur les produits testés qui ont une liste d'ingrédients.", "",
          "⚠️ Les produits **testés** ont presque tous une liste d'ingrédients (c'est pour ça qu'Open Food "
          "Facts a pu calculer leur NOVA), alors que les produits **à deviner** n'en ont presque jamais. "
          "La ligne « cascade » surestime donc la réussite. La précision réellement attendue se calcule "
          "en pondérant : (part avec ingrédients × réussite ingrédients) + (part sans × réussite produits proches).", "",
          "| Catégorie | NOVA à deviner | avec ingrédients | Précision attendue |", "|---|---:|---:|---:|"]
    for cat, g in df.groupby("category"):
        miss = g[g["nova_group"].isna()]
        share_ing = miss["ingredients_text"].notna().mean()
        e = ev[ev["categorie"] == cat].set_index("methode")["exact_pct"]
        expected = (share_ing * e["Produit le plus proche par ses ingrédients*"]
                    + (1 - share_ing) * e["5 produits proches (nom + marque + catégories)"])
        L.append(f"| {cat} | {len(miss):,} | {100 * share_ing:.0f} % | **{expected:.0f} %** |")
    L += ["", "## Résultat de l'estimation", "",
          "| Source du NOVA | Produits |", "|---|---:|"]
    for s, n in df["nova_source"].value_counts().items():
        L.append(f"| {s} | {n:,} |")
    L += ["", "Dans l'appli, un NOVA estimé est affiché avec la mention « estimé ».", "",
          f"> {SOURCE_MENTION}", ""]
    (DOCS_DIR / "02b_nova.md").write_text("\n".join(L), encoding="utf-8")


def run(df: pd.DataFrame) -> pd.DataFrame:
    ev = evaluate(df)
    out = impute(df)
    write_report(ev, out)
    print("[nova] évaluation :")
    print(ev[ev["methode"].str.startswith(("Moyenne", "Cascade"))].to_string(index=False))
    return out
