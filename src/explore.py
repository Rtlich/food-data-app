"""
explore.py — ÉTAPE 1a : COMPRENDRE les données brutes (on ne modifie rien).

Ce script lit les 3 CSV bruts et mesure, pour chaque catégorie :
  1. la taille du fichier et le remplissage des colonnes utiles ;
  2. la répartition des notes (éco-score, Nutri-Score, NOVA) ;
  3. l'huile de palme, le bio, le commerce équitable ;
  4. les problèmes : doublons, noms vides, valeurs impossibles.

Sortie : docs/01_exploration.md  (rapport lisible, chiffres à reprendre dans les slides)
         data/clean/exploration_stats.json (mêmes chiffres, pour la page « Données » de l'appli)

Lancer :  python src/explore.py
"""
import json

import pandas as pd

from config import (CATEGORIES, CLEAN_DIR, DOCS_DIR, ECO_GRADES, GRAMS_100G,
                    KCAL_MAX, NUTRI_GRADES, RAW_DIR, SOURCE_MENTION)


def load_raw(name: str) -> pd.DataFrame:
    """Charge un CSV brut. `code` est lu en texte pour garder les zéros du début."""
    return pd.read_csv(RAW_DIR / f"{name}.csv", dtype={"code": str}, low_memory=False)


def pct(part, total) -> float:
    return round(100 * part / total, 1) if total else 0.0


def explore(name: str, df: pd.DataFrame) -> dict:
    n = len(df)
    tags = lambda col: df[col].fillna("")  # noqa: E731  (liste d'étiquettes en texte)
    analysis = tags("ingredients_analysis_tags")
    labels = tags("labels_tags")

    eco = df["environmental_score_grade"].fillna("(vide)")
    nutri = df["nutriscore_grade"].fillna("(vide)")

    stats = {
        "categorie": name,
        "lignes": n,
        "colonnes": df.shape[1],
        # --- remplissage des colonnes utiles (%)
        "remplissage": {
            "eco_score_valide": pct(eco.isin(ECO_GRADES).sum(), n),
            "nutriscore_a_e": pct(nutri.isin(NUTRI_GRADES).sum(), n),
            "nova": pct(df["nova_group"].notna().sum(), n),
            "labels": pct(labels.ne("").sum(), n),
            "analyse_ingredients": pct(analysis.ne("").sum(), n),
            "palme_n (compteur)": pct(df["ingredients_from_palm_oil_n"].notna().sum(), n),
            "pays": pct(tags("countries_tags").ne("").sum(), n),
        },
        # --- répartitions
        "eco_score": eco.value_counts().to_dict(),
        "nutriscore": nutri.value_counts().to_dict(),
        "nova": df["nova_group"].fillna(0).astype(int).astype(str)
                  .replace("0", "(vide)").value_counts().to_dict(),
        # --- environnement
        "france": int(tags("countries_tags").str.contains("en:france").sum()),
        "palme_oui": int(analysis.str.contains(r"en:palm-oil(?:,|$)").sum()),
        "palme_non": int(analysis.str.contains("en:palm-oil-free").sum()),
        "palme_peut_etre": int(analysis.str.contains("en:may-contain-palm-oil").sum()),
        "palme_inconnu": int(analysis.str.contains("palm-oil-content-unknown").sum()
                             + analysis.eq("").sum()),
        "bio": int(labels.str.contains("en:organic").sum()),
        "commerce_equitable": int(labels.str.contains("fair-trade|fairtrade").sum()),
        # --- problèmes de qualité
        "problemes": {
            "code_en_double": int(df["code"].duplicated().sum()),
            "obsolete_true": int((df["obsolete"].astype(str).str.lower() == "true").sum()),
            "nom_vide": int(df["product_name"].fillna("").str.strip().eq("").sum()),
            "meme_nom_marque_quantite": int(
                df.dropna(subset=["product_name"])
                  .duplicated(subset=["product_name", "brands", "quantity"]).sum()),
            "kcal_impossible (>900)": int((df["energy-kcal_100g"] > KCAL_MAX).sum()),
            "grammes_impossibles (>100 ou <0)": int(
                sum(((df[c] > 100) | (df[c] < 0)).sum() for c in GRAMS_100G)),
            "satures_sup_lipides": int(
                (df["saturated-fat_100g"] > df["fat_100g"] + 0.01).sum()),
            "sucres_sup_glucides": int(
                (df["sugars_100g"] > df["carbohydrates_100g"] + 0.01).sum()),
            "erreurs_signalees_par_OFF": int(tags("data_quality_errors_tags").ne("").sum()),
        },
        "valeurs_max_brutes": {c: float(df[c].max()) for c in GRAMS_100G + ["energy-kcal_100g"]},
    }
    return stats


def to_markdown(all_stats: list[dict], overlaps: dict) -> str:
    L = ["# 01 — Exploration des données brutes", "",
         "_Rapport généré automatiquement par `src/explore.py`. Ne pas modifier à la main._", "",
         "## Vue d'ensemble", "",
         "| Catégorie | Lignes | Éco-score valide | Nutri-Score a-e | NOVA | Labels | Vendus en France |",
         "|---|---:|---:|---:|---:|---:|---:|"]
    for s in all_stats:
        r = s["remplissage"]
        L.append(f"| {s['categorie']} | {s['lignes']:,} | {r['eco_score_valide']} % | "
                 f"{r['nutriscore_a_e']} % | {r['nova']} % | {r['labels']} % | "
                 f"{s['france']:,} ({pct(s['france'], s['lignes'])} %) |")

    L += ["", "## Huile de palme, bio, commerce équitable", "",
          "Source : `ingredients_analysis_tags` (plus fiable que `ingredients_from_palm_oil_n`, souvent vide).", "",
          "| Catégorie | Avec palme | Sans palme | Peut-être | Inconnu | Bio | Équitable |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for s in all_stats:
        n = s["lignes"]
        L.append(f"| {s['categorie']} | {s['palme_oui']:,} ({pct(s['palme_oui'], n)} %) | "
                 f"{s['palme_non']:,} | {s['palme_peut_etre']:,} | {s['palme_inconnu']:,} | "
                 f"{s['bio']:,} | {s['commerce_equitable']:,} |")

    L += ["", "## Répartition des éco-scores (toutes origines)", ""]
    order = ECO_GRADES + ["unknown", "not-applicable", "(vide)"]
    L += ["| Catégorie | " + " | ".join(order) + " |", "|---|" + "---:|" * len(order)]
    for s in all_stats:
        L.append(f"| {s['categorie']} | " + " | ".join(f"{s['eco_score'].get(g, 0):,}" for g in order) + " |")

    L += ["", "## Problèmes de qualité détectés", "",
          "| Problème | " + " | ".join(s["categorie"] for s in all_stats) + " |",
          "|---|" + "---:|" * len(all_stats)]
    for key in all_stats[0]["problemes"]:
        L.append(f"| {key} | " + " | ".join(f"{s['problemes'][key]:,}" for s in all_stats) + " |")

    L += ["", "### Valeurs maximales brutes (preuve des valeurs impossibles)", "",
          "| Colonne | " + " | ".join(s["categorie"] for s in all_stats) + " |",
          "|---|" + "---:|" * len(all_stats)]
    for c in all_stats[0]["valeurs_max_brutes"]:
        L.append(f"| {c} | " + " | ".join(f"{s['valeurs_max_brutes'][c]:,.1f}" for s in all_stats) + " |")

    L += ["", "## Produits présents dans plusieurs fichiers", ""]
    L += [f"- {k} : **{v}** codes communs" for k, v in overlaps.items()]

    L += ["", "## Ce qu'on en retient pour le nettoyage", "",
          "1. Pas de code en double **dans** un fichier, mais des codes communs **entre** fichiers "
          "(ex. biscuits au chocolat) : à dédoublonner à la fusion.",
          "2. Beaucoup de fiches « jumelles » (même nom + marque + quantité, codes différents) : "
          "on garde la plus scannée.",
          "3. Des noms vides : produit impossible à afficher, on retire.",
          "4. `unknown` / `not-applicable` / vide dans les notes : inutilisables pour comparer.",
          "5. Des nutriments impossibles (ex. lipides > 100 g pour 100 g) : on ne supprime pas le produit, "
          "on remplace la valeur par « inconnue » (NaN), car ces colonnes ne servent qu'à l'affichage.",
          "6. Les chocolats ont 51 % d'éco-scores E/F : peu d'alternatives vertes, catégorie en option.",
          "", f"> {SOURCE_MENTION}", ""]
    return "\n".join(L)


def main():
    all_stats, codes = [], {}
    for name in CATEGORIES:
        df = load_raw(name)
        print(f"[explore] {name}: {len(df):,} lignes")
        all_stats.append(explore(name, df))
        codes[name] = set(df["code"])

    names = list(CATEGORIES)
    overlaps = {f"{a} ∩ {b}": len(codes[a] & codes[b])
                for i, a in enumerate(names) for b in names[i + 1:]}

    DOCS_DIR.mkdir(exist_ok=True)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / "01_exploration.md").write_text(to_markdown(all_stats, overlaps), encoding="utf-8")
    (CLEAN_DIR / "exploration_stats.json").write_text(
        json.dumps({"categories": all_stats, "chevauchements": overlaps},
                   ensure_ascii=False, indent=2, default=int), encoding="utf-8")
    print("[explore] -> docs/01_exploration.md et data/clean/exploration_stats.json")


if __name__ == "__main__":
    main()
