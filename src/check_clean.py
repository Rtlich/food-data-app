"""
check_clean.py — ÉTAPE 1d : CONTRÔLER le fichier propre (la preuve que le nettoyage a marché).

On relit data/clean/products_clean.parquet SANS faire confiance à cleaning.py, et on vérifie
chaque promesse du nettoyage : codes uniques, que des produits vendus en France, notes valides,
aucune valeur impossible... Chaque contrôle donne le nombre de lignes en défaut (attendu : 0).

On mesure aussi le remplissage final de chaque colonne utile à l'appli.

Sorties : docs/02c_controles.md  et  data/clean/quality_checks.csv (pour la page « Données »)
Lancer :  python src/check_clean.py   (aussi lancé automatiquement à la fin de cleaning.py)
"""
import pandas as pd

from config import (CATEGORIES, CHECKS_FILE, CLEAN_FILE, DOCS_DIR, ECO_GRADES,
                    GRAMS_100G, KCAL_MAX, MIN_SUBCATEGORY_SIZE, NUTRI_GRADES, SOURCE_MENTION)


def checks(df: pd.DataFrame) -> list[tuple[str, pd.Series]]:
    """Chaque contrôle = (phrase, masque des lignes EN DÉFAUT)."""
    from cleaning import parse_grams, strip_accents
    flat = lambda s: (s.fillna("").astype(str).map(strip_accents).str.lower()   # noqa: E731
                        .str.replace(r"[^a-z0-9]", "", regex=True))
    brand = flat(df["brands"].fillna("").str.split(",").str[0])
    qty = df["quantity"].map(parse_grams).map(lambda g: f"{g:g}g", na_action="ignore").fillna(flat(df["quantity"]))
    name_key = flat(df["product_name"]) + "|" + brand + "|" + qty
    has_brand = brand.ne("")
    sub_size = df.groupby(["category", "sub_category"])["code"].transform("size")
    out = [
        ("Code-barres numérique", ~df["code"].str.fullmatch(r"\d+")),
        ("Code-barres unique", df["code"].duplicated(keep=False)),
        ("Nom lisible (au moins 2 lettres)", ~df["product_name"].fillna("").str.contains(r"[^\W\d_].*[^\W\d_]")),
        ("Vendu en France", ~df["countries_tags"].fillna("").str.contains("en:france")),
        ("Éco-score A+ à F", ~df["environmental_score_grade"].isin(ECO_GRADES)),
        ("Éco-score chiffré entre 0 et 100", ~df["environmental_score_score"].between(0, 100)),
        ("Nutri-Score A à E", ~df["nutriscore_grade"].isin(NUTRI_GRADES)),
        ("NOVA (rempli ou estimé) entre 1 et 4", ~df["nova_filled"].between(1, 4)),
        ("Origine du NOVA renseignée", df["nova_source"].isna()),
        ("Huile de palme : oui / non / peut-être / inconnu",
         ~df["palm_oil"].isin(["oui", "non", "peut-être", "inconnu"])),
        (f"Énergie entre 0 et {KCAL_MAX} kcal (ou inconnue)",
         df["energy-kcal_100g"].notna() & ~df["energy-kcal_100g"].between(0, KCAL_MAX)),
        ("Nutriments entre 0 et 100 g pour 100 g (ou inconnus)",
         pd.concat([df[c].notna() & ~df[c].between(0, 100) for c in GRAMS_100G], axis=1).any(axis=1)),
        ("Saturées ≤ lipides", df["saturated-fat_100g"] > df["fat_100g"] + 0.01),
        ("Sucres ≤ glucides", df["sugars_100g"] > df["carbohydrates_100g"] + 0.01),
        ("Pas de fiche jumelle (nom + marque + quantité, à plat)", has_brand & name_key.duplicated(keep=False)),
        (f"Sous-catégorie avec ≥ {MIN_SUBCATEGORY_SIZE} produits (ou catégorie générique)",
         (sub_size < MIN_SUBCATEGORY_SIZE) & df["sub_category"].ne("en:" + df["category"])),
        ("Pas de texte HTML (&quot; &amp;) dans les noms",
         df["product_name"].str.contains(r"&(?:quot|amp|lt|gt|#\d+);", regex=True)),
    ]
    return out


FILL_COLUMNS = {
    "Nom": "product_name", "Marque": "brands", "Quantité (texte)": "quantity",
    "Quantité en grammes": "quantity_g", "Éco-score": "environmental_score_grade",
    "Nutri-Score": "nutriscore_grade", "NOVA officiel": "nova_group", "NOVA rempli ou estimé": "nova_filled",
    "Liste d'ingrédients": "ingredients_text", "Énergie (kcal)": "energy-kcal_100g",
    "Sucres": "sugars_100g", "Sel": "salt_100g",
}


def main():
    df = pd.read_parquet(CLEAN_FILE)
    rows = []
    for label, bad in checks(df):
        for cat in CATEGORIES:
            part = df["category"] == cat
            rows.append({"controle": label, "categorie": cat, "produits": int(part.sum()),
                         "en_defaut": int((bad & part).sum())})
    res = pd.DataFrame(rows)
    res.to_csv(CHECKS_FILE, index=False, encoding="utf-8-sig")

    cats = list(CATEGORIES)
    total_bad = res.groupby("controle", sort=False)["en_defaut"].sum()
    L = ["# 02c — Contrôle du fichier propre", "",
         "_Généré automatiquement par `src/check_clean.py`. Le fichier propre est relu de zéro :_",
         "_chaque ligne compte les produits qui ne respectent PAS la règle (attendu : 0)._", "",
         f"**{len(df):,} produits contrôlés · {(total_bad == 0).sum()} contrôles sur {len(total_bad)} "
         f"sans aucun défaut.**", "",
         "| Contrôle | " + " | ".join(cats) + " | Résultat |", "|---|" + "---:|" * len(cats) + ":---:|"]
    for label, sub in res.groupby("controle", sort=False):
        s = sub.set_index("categorie")["en_defaut"]
        L.append(f"| {label} | " + " | ".join(f"{s[c]:,}" for c in cats)
                 + f" | {'✅' if s.sum() == 0 else '❌'} |")

    L += ["", "## Remplissage final des colonnes utiles", "",
          "| Colonne | " + " | ".join(cats) + " |", "|---|" + "---:|" * len(cats)]
    for label, col in FILL_COLUMNS.items():
        L.append(f"| {label} | " + " | ".join(
            f"{100 * df.loc[df['category'] == c, col].notna().mean():.0f} %" for c in cats) + " |")

    L += ["", "## Ce que contient chaque produit propre", "",
          "| Information | " + " | ".join(cats) + " |", "|---|" + "---:|" * len(cats)]
    for label, mask in [
        ("Avec huile de palme", df["palm_oil"].eq("oui")),
        ("Sans huile de palme", df["palm_oil"].eq("non")),
        ("Bio", df["is_organic"]),
        ("Commerce équitable", df["is_fairtrade"]),
        ("Éco-score A+ / A / B", df["environmental_score_grade"].isin(["a-plus", "a", "b"])),
        ("NOVA estimé (pas officiel)", df["nova_source"].ne("officiel")),
        ("Valeurs nutritionnelles à vérifier", df["nutrition_suspect"]),
        ("Sous-catégorie précise trouvée", df["sub_category"].ne("en:" + df["category"])),
    ]:
        L.append(f"| {label} | " + " | ".join(
            f"{(mask & (df['category'] == c)).sum():,} ({100 * mask[df['category'] == c].mean():.0f} %)"
            for c in cats) + " |")
    L += ["", f"> {SOURCE_MENTION}", ""]
    (DOCS_DIR / "02c_controles.md").write_text("\n".join(L), encoding="utf-8")

    print(f"[check] {(total_bad == 0).sum()}/{len(total_bad)} contrôles OK")
    for label, n in total_bad[total_bad > 0].items():
        print(f"[check] ❌ {label} : {n} lignes en défaut")
    print("[check] -> docs/02c_controles.md, data/clean/quality_checks.csv")
    return total_bad


if __name__ == "__main__":
    main()
