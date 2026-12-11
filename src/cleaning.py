"""
⚠️ ANCIEN PIPELINE, NON UTILISÉ PAR L'APPLI.
   Le nettoyage officiel est notebooks/Food_Data_Nettoyage.ipynb (export food_data_app.csv),
   puis src/prepare_app_data.py. Ce fichier ne sert plus qu'à fournir quelques outils
   (parse_grams, strip_accents, most_specific_category) réutilisés par prepare_app_data.py.

cleaning.py — ÉTAPE 1b : NETTOYER les données, avec des règles écrites et chiffrées.

Principe : chaque règle est une petite fonction. Le « journal » (CleaningLog) note,
pour chaque règle et chaque catégorie, combien de lignes il y avait avant, combien
ont été retirées ou corrigées, et pourquoi. C'est la preuve demandée par le jury.

Cinq types d'opérations :
  - SUPPRESSION (R1..R9, R4b) : la ligne est retirée, le produit est inutilisable pour l'appli.
  - CORRECTION  (C1..C9) : la ligne reste ; une valeur impossible devient « inconnue » (NaN),
                           est recalculée (C7), ramenée dans son échelle (C8) ou marquée à vérifier (C6, C9).
  - IMPUTATION  (N1)     : NOVA manquant estimé (voir nova_imputation.py), l'original est conservé.
  - CONTRÔLE    (K1)     : on vérifie et on compte, sans rien modifier.
  - AJOUT       (A1..A6) : colonnes simples (palme, bio, marque, grammes, sous-catégorie, popularité).
À la fin, check_clean.py relit le fichier propre et vérifie chaque promesse (17 contrôles).

Sorties :
  data/clean/products_clean.parquet  (données propres, lues par l'appli)
  data/clean/products_clean.csv      (même chose, lisible dans Excel)
  data/clean/cleaning_log.csv        (journal des règles, pour la page « Données » de l'appli)
  docs/02_regles_nettoyage.md        (tableau des règles, à reprendre dans les slides)

Lancer :  python src/cleaning.py
"""
import html
import re

import numpy as np
import pandas as pd

import check_clean
import nova_imputation
import unicodedata

from config import (CATEGORIES, CLEAN_CSV, CLEAN_DIR, CLEAN_FILE, DOCS_DIR,
                    ECO_GRADES, GRAMS_100G, KCAL_MAX, KCAL_TOLERANCE_ABS,
                    KCAL_TOLERANCE_PCT, KEEP_COLUMNS, LOG_FILE, MIN_SUBCATEGORY_SIZE,
                    NUTRI_GRADES, RAW_DIR, SOURCE_MENTION)


# =============================================================================
# Le journal : il enregistre chaque règle appliquée
# =============================================================================
class CleaningLog:
    def __init__(self):
        self.rows = []

    def add(self, rule, kind, category, description, why, before, affected):
        self.rows.append({
            "regle": rule, "type": kind, "categorie": category,
            "description": description, "pourquoi": why,
            "lignes_avant": int(before), "lignes_concernees": int(affected),
            "lignes_apres": int(before - affected) if kind == "suppression" else int(before),
        })

    def drop(self, df, mask, rule, category, description, why):
        """Retire les lignes où `mask` est vrai et note combien."""
        self.add(rule, "suppression", category, description, why, len(df), mask.sum())
        return df.loc[~mask].copy()

    def to_frame(self):
        return pd.DataFrame(self.rows)


# =============================================================================
# Petites fonctions utiles
# =============================================================================
def tag_col(df, col):
    """Colonne d'étiquettes en texte, jamais NaN."""
    return df[col].fillna("").astype(str)


def normalize_text(s: pd.Series) -> pd.Series:
    """minuscules + espaces simples, pour comparer des noms."""
    return s.fillna("").astype(str).str.lower().str.strip().str.replace(r"\s+", " ", regex=True)


def clean_display_text(s: pd.Series) -> pd.Series:
    """Décode les entités HTML (&quot; -> ") et enlève les espaces en trop."""
    return (s.fillna("").astype(str)
             .map(html.unescape)
             .str.replace(r"\s+", " ", regex=True)
             .str.strip()
             .replace("", np.nan))


# =============================================================================
# Règles de SUPPRESSION appliquées à chaque fichier
# =============================================================================
def clean_one_file(name: str, log: CleaningLog) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / f"{name}.csv", dtype={"code": str}, low_memory=False)
    log.add("R0", "lecture", name, "Lecture du CSV brut (code lu en texte)",
            "Garder les zéros au début des codes-barres", len(df), 0)

    df["code"] = df["code"].fillna("").str.strip()
    # Les codes de plus de 14 chiffres (codes magasin, poids variable) sont gardés :
    # ils sont valides dans Open Food Facts (vérifié : 122 biscuits FR exploitables).
    df = log.drop(df, ~df["code"].str.fullmatch(r"\d+"), "R1", name,
                  "Code-barres vide ou non numérique",
                  "Le code est l'identifiant unique du produit")

    df = log.drop(df, df["code"].duplicated(keep="first"), "R2", name,
                  "Code-barres en double dans le fichier",
                  "Un même produit ne doit apparaître qu'une fois")

    df = log.drop(df, df["obsolete"].astype(str).str.lower().eq("true"), "R3", name,
                  "Produit marqué obsolete = true",
                  "Produit retiré de la vente : inutile de le proposer")

    df = log.drop(df, df["product_name"].fillna("").str.strip().eq(""), "R4", name,
                  "Nom de produit vide",
                  "Impossible d'afficher ou de rechercher le produit")

    # R4b — nom sans au moins 2 lettres : « . », « 1 », ou un code-barres recopié dans le nom
    df = log.drop(df, ~df["product_name"].astype(str).str.contains(r"[^\W\d_].*[^\W\d_]"), "R4b", name,
                  "Nom sans au moins 2 lettres (ex. « . », « 1 », code-barres recopié)",
                  "Un nom illisible ne permet pas à Léa de reconnaître son produit")

    df = log.drop(df, ~tag_col(df, "countries_tags").str.contains("en:france"), "R5", name,
                  "Produit non vendu en France (countries_tags sans en:france)",
                  "Notre persona fait ses courses en France")

    df = log.drop(df, ~df["environmental_score_grade"].isin(ECO_GRADES), "R6", name,
                  "Éco-score absent, unknown ou not-applicable",
                  "L'éco-score est le cœur du Score Vert : sans lui, pas de comparaison")

    df = log.drop(df, ~df["nutriscore_grade"].isin(NUTRI_GRADES), "R7", name,
                  "Nutri-Score absent, unknown ou not-applicable",
                  "Il garantit que l'alternative proposée n'est pas pire pour la santé")

    df["category"] = name
    return df


# =============================================================================
# Règles de SUPPRESSION après fusion des fichiers
# =============================================================================
def dedupe_merged(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    # R8 — même code dans 2 fichiers (ex. biscuit au chocolat) : on garde la 1re catégorie
    # (ordre de priorité de config.CATEGORIES : biscuits > céréales > chocolats)
    order = {c: i for i, c in enumerate(CATEGORIES)}
    df = df.sort_values("category", key=lambda s: s.map(order), kind="stable")
    dup = df["code"].duplicated(keep="first")
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("R8", "suppression", cat,
                "Code déjà présent dans une catégorie prioritaire (fusion des fichiers)",
                "Éviter qu'un produit soit proposé deux fois", part.sum(), (dup & part).sum())
    df = df.loc[~dup]

    # R9 — fiches jumelles : même nom + même marque + même quantité, codes différents.
    # On garde la plus scannée (puis la plus complète). Seulement si la marque est connue,
    # sinon deux « Cookies » de magasins différents seraient fusionnés à tort.
    # Comparaison « à plat » : sans majuscules, accents ni ponctuation, et quantité en grammes
    # (« American Style Cookies » = « American style cookies », « 100 g » = « 0.1 kg »).
    # Avec une comparaison texte brute, 658 jumelles passaient entre les mailles.
    flat = lambda s: (s.fillna("").astype(str).map(html.unescape).map(strip_accents).str.lower()   # noqa: E731
                        .str.replace(r"[^a-z0-9]", "", regex=True))
    brand = flat(df["brands"].fillna("").str.split(",").str[0])
    grams = df["quantity"].map(parse_grams)
    qty = grams.map(lambda g: f"{g:g}g", na_action="ignore").fillna(flat(df["quantity"]))
    key = flat(df["product_name"]) + "|" + brand + "|" + qty
    df = df.assign(_key=key, _has_brand=brand.ne(""))
    df = df.sort_values(["scans_n", "completeness"], ascending=False, na_position="last")
    twin = df["_has_brand"] & df["_key"].duplicated(keep="first")
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("R9", "suppression", cat,
                "Fiche jumelle (même nom + marque + quantité, sans tenir compte des majuscules, accents, unités) : on garde la plus scannée",
                "Doublons saisis par des bénévoles différents", part.sum(), (twin & part).sum())
    return df.loc[~twin].drop(columns=["_key", "_has_brand"])


# =============================================================================
# Règles de CORRECTION : valeurs impossibles -> NaN (« on ne sait pas »)
# =============================================================================
def fix_values(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    def correct(mask, col, rule, description, why):
        for cat in CATEGORIES:
            part = df["category"] == cat
            log.add(rule, "correction", cat, description, why, part.sum(), (mask & part).sum())
        df.loc[mask, col] = np.nan

    kcal = df["energy-kcal_100g"]
    correct((kcal > KCAL_MAX) | (kcal < 0), "energy-kcal_100g", "C1",
            f"Énergie > {KCAL_MAX} kcal/100 g ou négative -> inconnue",
            "100 g de graisse pure = 900 kcal : au-delà, erreur de saisie ou d'unité")

    for col in GRAMS_100G:
        v = df[col]
        correct((v > 100) | (v < 0), col, "C2",
                f"{col} > 100 g ou négatif -> inconnu",
                "On ne peut pas avoir plus de 100 g d'un nutriment dans 100 g")

    correct(df["saturated-fat_100g"] > df["fat_100g"] + 0.01, "saturated-fat_100g", "C3",
            "Graisses saturées > lipides totaux -> saturées inconnues",
            "Les saturées font partie des lipides : impossible d'en avoir plus")

    correct(df["sugars_100g"] > df["carbohydrates_100g"] + 0.01, "sugars_100g", "C4",
            "Sucres > glucides -> sucres inconnus",
            "Les sucres font partie des glucides : impossible d'en avoir plus")

    # C6 — énergie incohérente avec les nutriments. On ne sait pas QUELLE valeur est fausse
    # (l'énergie ou un nutriment) : on ne modifie rien, on marque le produit « à vérifier ».
    kcal_calc = (9 * df["fat_100g"] + 4 * df["carbohydrates_100g"]
                 + 4 * df["proteins_100g"] + 2 * df["fiber_100g"].fillna(0))
    kcal = df["energy-kcal_100g"]
    gap = (kcal - kcal_calc).abs()
    suspect = (kcal.notna() & kcal_calc.notna()
               & (gap > np.maximum(KCAL_TOLERANCE_PCT * kcal_calc, KCAL_TOLERANCE_ABS)))
    # C9 — la somme des nutriments dépasse 100 g pour 100 g (5 g de marge pour les arrondis).
    # Les fibres ne sont PAS ajoutées : sur les étiquettes américaines elles sont déjà comptées
    # dans les glucides (avec les fibres, 357 produits seraient marqués à tort au lieu de 42).
    macro_sum = df[["fat_100g", "carbohydrates_100g", "proteins_100g", "salt_100g"]].sum(axis=1)
    too_much = macro_sum > 105
    # C10 — valeurs possibles en théorie mais pas pour CES produits (biscuits, céréales et
    # chocolats sont des produits secs) : moins de 150 kcal, plus de 5 g de sel, ou tous les
    # nutriments à 0. Souvent une valeur « par portion » ou « préparé avec du lait ».
    implausible = ((df["energy-kcal_100g"] < 150)
                   | (df["salt_100g"] > 5)
                   | (df[["fat_100g", "carbohydrates_100g", "proteins_100g"]].fillna(0).sum(axis=1).eq(0)
                      & df[["fat_100g", "carbohydrates_100g", "proteins_100g"]].notna().all(axis=1)))
    df["nutrition_suspect"] = suspect | too_much | implausible
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("C10", "correction", cat,
                "Produit sec avec < 150 kcal, > 5 g de sel ou tous nutriments à 0 -> marqué nutrition_suspect",
                "Possible en théorie, pas pour un biscuit / des céréales / du chocolat : souvent une valeur "
                "par portion. On garde le produit (le Score Vert n'utilise pas les nutriments)",
                part.sum(), (implausible & ~suspect & ~too_much & part).sum())
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("C9", "correction", cat,
                "Lipides + glucides + protéines + sel > 105 g pour 100 g -> marqué nutrition_suspect",
                "Physiquement impossible : au moins un nutriment est faux (énergie non recalculée)",
                part.sum(), (too_much & part).sum())
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("C6", "correction", cat,
                f"Énergie ≠ 9×lipides + 4×glucides + 4×protéines + 2×fibres (écart > "
                f"{int(KCAL_TOLERANCE_PCT * 100)} % et > {KCAL_TOLERANCE_ABS} kcal) -> marqué nutrition_suspect",
                "On ne sait pas quelle valeur est fausse : on garde tout et l'appli affiche « à vérifier »",
                part.sum(), (suspect & part).sum())

    # C7 — énergie vide mais nutriments connus : on la calcule avec les mêmes facteurs
    fill = kcal.isna() & kcal_calc.notna() & ~too_much & (kcal_calc <= KCAL_MAX)
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("C7", "correction", cat,
                "Énergie vide mais lipides, glucides et protéines connus -> calculée",
                "Formule officielle UE : le calcul est fiable quand les 3 nutriments sont là",
                part.sum(), (fill & part).sum())
    df.loc[fill, "energy-kcal_100g"] = kcal_calc[fill].round(0)

    # C8 — éco-score chiffré hors de 0-100 : les bonus (A+) dépassent 100, les malus (F) passent
    # sous 0. On ramène dans 0-100 pour les jauges de l'appli ; la lettre ne change pas.
    eco = df["environmental_score_score"]
    out_range = (eco > 100) | (eco < 0)
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("C8", "correction", cat, "Éco-score chiffré > 100 ou < 0 -> ramené entre 0 et 100",
                "Bonus (A+) et malus (F) sortent de l'échelle, mais une jauge va de 0 à 100 ; la lettre ne change pas",
                part.sum(), (out_range & part).sum())
    df["environmental_score_score"] = eco.clip(0, 100)

    # K1 — contrôle (rien n'est modifié) : la lettre Nutri-Score suit-elle le score ?
    # Seuils 2023 pour les aliments solides : A ≤ 0, B ≤ 2, C ≤ 10, D ≤ 18, E au-delà.
    ns = df["nutriscore_score"]
    expected = pd.cut(ns, [-np.inf, 0, 2, 10, 18, np.inf], labels=list("abcde")).astype(object)
    mismatch = ns.notna() & expected.ne(df["nutriscore_grade"])
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("K1", "controle", cat,
                "Lettre Nutri-Score différente de celle attendue d'après le score (seuils 2023)",
                "Anciens calculs (avant 2023) : on garde la lettre officielle, c'est celle du paquet",
                part.sum(), (mismatch & part).sum())

    # C5 — textes : entités HTML (&quot;), espaces multiples
    before = df["ingredients_text"].fillna("")
    df["product_name"] = clean_display_text(df["product_name"])
    df["brands"] = clean_display_text(df["brands"])
    df["ingredients_text"] = clean_display_text(df["ingredients_text"])
    changed = before.ne(df["ingredients_text"].fillna(""))
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("C5", "correction", cat,
                "Texte nettoyé (entités HTML comme &quot;, espaces en trop)",
                "Affichage propre dans l'appli", part.sum(), (changed & part).sum())
    return df


# =============================================================================
# AJOUTS : colonnes simples, calculées à partir des étiquettes
# =============================================================================
def add_columns(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    analysis = tag_col(df, "ingredients_analysis_tags")
    labels = tag_col(df, "labels_tags")

    # A1 — huile de palme : d'abord le tag d'analyse, puis le compteur si le tag manque
    palm = pd.Series("inconnu", index=df.index)
    palm[analysis.str.contains("en:may-contain-palm-oil")] = "peut-être"
    palm[analysis.str.contains("en:palm-oil-free")] = "non"
    palm[analysis.str.contains(r"en:palm-oil(?:,|$)")] = "oui"
    counter = df["ingredients_from_palm_oil_n"]
    fallback_yes = palm.eq("inconnu") & (counter > 0)
    palm[fallback_yes] = "oui"
    df["palm_oil"] = palm
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("A1", "ajout", cat,
                "Colonne palm_oil (oui / non / peut-être / inconnu) ; "
                "compteur ingredients_from_palm_oil_n utilisé si le tag manque",
                "Le tag d'analyse est plus fiable que le compteur, souvent vide",
                part.sum(), (fallback_yes & part).sum())

    # A2 — labels et régimes
    df["is_organic"] = labels.str.contains("en:organic")
    df["is_fairtrade"] = labels.str.contains("fair-trade|fairtrade")
    df["is_vegan"] = analysis.str.contains(r"en:vegan(?:,|$)")
    df["is_vegetarian"] = analysis.str.contains(r"en:vegetarian(?:,|$)")
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("A2", "ajout", cat, "Colonnes is_organic, is_fairtrade, is_vegan, is_vegetarian",
                "Filtres et Score Vert (bio)", part.sum(), (df["is_organic"] & part).sum())

    # A3 — marque principale (la première de la liste), une seule écriture par marque :
    # « LU », « Lu », « lu » -> l'écriture la plus fréquente ; « Nestlé » = « Nestle ».
    raw_brand = df["brands"].fillna("").str.split(",").str[0].str.strip()
    brand_key = raw_brand.map(strip_accents).str.lower().str.replace(r"[^a-z0-9]", "", regex=True)
    best = (pd.DataFrame({"k": brand_key, "b": raw_brand}).query("k != ''")
              .groupby("k")["b"].agg(lambda s: s.value_counts().index[0]))
    df["brand_main"] = brand_key.map(best).fillna("Sans marque")
    unified = df["brand_main"].ne(raw_brand) & raw_brand.ne("")
    df["category_label"] = df["category"].map(CATEGORIES)
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("A3", "ajout", cat,
                "Colonne brand_main : 1re marque, écriture unifiée (casse, accents, ponctuation)",
                "Une marque = un seul nom dans les filtres de l'appli", part.sum(), (unified & part).sum())

    # A4 — quantité en grammes (« 10 x 27 g » -> 270, « 1 kg » -> 1000, « 12 oz » -> 340)
    df["quantity_g"] = df["quantity"].map(parse_grams)
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("A4", "ajout", cat, "Colonne quantity_g : quantité convertie en grammes",
                "Comparer des paquets de même taille ; texte libre et unités variées à l'origine",
                part.sum(), (df["quantity_g"].notna() & part).sum())

    # A5 — sous-catégorie : le tag le plus précis qui regroupe encore assez de produits
    df["sub_category"] = most_specific_category(df)
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("A5", "ajout", cat,
                f"Colonne sub_category : tag de catégorie le plus précis partagé par ≥ {MIN_SUBCATEGORY_SIZE} produits",
                "Proposer à Léa une alternative du même type (cookie contre cookie, muesli contre muesli)",
                part.sum(), (df["sub_category"].ne("en:" + cat) & part).sum())

    # A6 — popularité : scans_n vide = aucun scan enregistré, donc 0 (sert seulement au tri)
    df["popularity"] = df["scans_n"].fillna(0).astype(int)
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("A6", "ajout", cat, "Colonne popularity = scans_n, vide -> 0",
                "Montrer d'abord les produits connus dans la recherche ; scans_n d'origine conservé",
                part.sum(), (df["scans_n"].isna() & part).sum())
    return df


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


_UNITS = {"g": 1, "gr": 1, "gramm": 1, "gramos": 1, "gramas": 1, "grammes": 1, "gram": 1,
          "grams": 1, "kg": 1000, "oz": 28.35, "lb": 453.6, "lbs": 453.6}
_QTY = re.compile(r"(?:(\d+)\s*[x×*]\s*)?(\d+(?:[.,]\d+)?)\s*([a-z]+)")


def parse_grams(text) -> float:
    """Lit la 1re quantité avec une unité de masse connue. Rien de sûr -> NaN."""
    if not isinstance(text, str):
        return np.nan
    for count, value, unit in _QTY.findall(text.lower()):
        if unit in _UNITS:
            grams = float(value.replace(",", ".")) * _UNITS[unit] * (int(count) if count else 1)
            return round(grams, 1) if 5 <= grams <= 10_000 else np.nan
    return np.nan


def most_specific_category(df: pd.DataFrame) -> pd.Series:
    """Pour chaque produit : parmi ses tags « en:... », celui qui compte le MOINS de produits
    tout en en comptant au moins MIN_SUBCATEGORY_SIZE dans sa catégorie (= le plus précis
    pour lequel il existe des alternatives). Sinon : la catégorie elle-même (produit générique)."""
    tags = (df["categories_tags"].fillna("").str.lower().str.split(",")
              .map(lambda t: [x.strip() for x in t if re.fullmatch(r"en:[a-z0-9-]+", x.strip())]))
    out = pd.Series("en:" + df["category"], index=df.index)
    for cat in CATEGORIES:
        part = df["category"] == cat
        counts = tags[part].explode().value_counts()
        # Les tags présents dans plus de la moitié de la catégorie (en:snacks, en:biscuits...)
        # ne disent rien de plus que la catégorie elle-même : on les ignore.
        ok = counts[(counts >= MIN_SUBCATEGORY_SIZE) & (counts <= 0.5 * part.sum())]
        # Un tag peut compter 20 produits mais n'en garder que 3 si les autres ont un tag plus
        # précis : on retire ces petits groupes et on recommence jusqu'à ce que tout soit stable.
        while True:
            chosen = pd.Series([min((t for t in ts if t in ok.index), key=lambda t: ok[t], default="en:" + cat)
                                for ts in tags[part]], index=tags[part].index)
            sizes = chosen.value_counts()
            small = [t for t in sizes.index[sizes < MIN_SUBCATEGORY_SIZE] if t in ok.index]
            if not small:
                break
            ok = ok.drop(small)
        out[part] = chosen
    return out


# =============================================================================
# Rapport Markdown
# =============================================================================
def write_report(log_df: pd.DataFrame, final: pd.DataFrame) -> None:
    cats = list(CATEGORIES)
    L = ["# 02 — Règles de nettoyage (chiffrées)", "",
         "_Généré automatiquement par `src/cleaning.py`. Ne pas modifier à la main._", "",
         "## Entonnoir : lignes restantes après chaque règle de suppression", "",
         "| Règle | Description | " + " | ".join(cats) + " | Pourquoi |",
         "|---|---|" + "---:|" * len(cats) + "---|"]

    for rule in log_df.loc[log_df["type"].isin(["lecture", "suppression"]), "regle"].unique():
        sub = log_df[log_df["regle"] == rule].set_index("categorie")
        first = sub.iloc[0]
        cells = []
        for c in cats:
            if c not in sub.index:
                cells.append("—")
                continue
            r = sub.loc[c]
            cells.append(f"{r['lignes_avant']:,}" if rule == "R0"
                         else f"−{r['lignes_concernees']:,} → **{r['lignes_apres']:,}**")
        L.append(f"| {rule} | {first['description']} | " + " | ".join(cells) + f" | {first['pourquoi']} |")

    L += ["", "## Corrections (la ligne reste : valeur mise à « inconnue », recalculée ou marquée à vérifier)", "",
          "| Règle | Description | " + " | ".join(cats) + " |", "|---|---|" + "---:|" * len(cats)]
    corr = log_df[log_df["type"] == "correction"]
    for (rule, desc), sub in corr.groupby(["regle", "description"], sort=False):
        sub = sub.set_index("categorie")
        L.append(f"| {rule} | {desc} | " + " | ".join(
            f"{sub.loc[c, 'lignes_concernees']:,}" for c in cats) + " |")

    for kind, title in [("imputation", "Valeurs estimées (la valeur d'origine est conservée à côté)"),
                        ("controle", "Contrôles (rien n'est modifié, on vérifie et on explique)")]:
        part = log_df[log_df["type"] == kind]
        if part.empty:
            continue
        L += ["", f"## {title}", "",
              "| Règle | Description | " + " | ".join(cats) + " | Décision |", "|---|---|" + "---:|" * len(cats) + "---|"]
        for (rule, desc), sub in part.groupby(["regle", "description"], sort=False):
            sub = sub.set_index("categorie")
            L.append(f"| {rule} | {desc} | " + " | ".join(
                f"{sub.loc[c, 'lignes_concernees']:,}" for c in cats) + f" | {sub.iloc[0]['pourquoi']} |")

    L += ["", "## Colonnes ajoutées", "",
          "| Règle | Description | Lignes concernées |", "|---|---|---:|"]
    for (rule, desc), sub in log_df[log_df["type"] == "ajout"].groupby(["regle", "description"], sort=False):
        L.append(f"| {rule} | {desc} | {sub['lignes_concernees'].sum():,} |")

    L += ["", "## Résultat final", "",
          "| Catégorie | Produits | Avec palme | Bio | Éco-score A+/A/B |", "|---|---:|---:|---:|---:|"]
    for c in cats:
        d = final[final["category"] == c]
        green = d["environmental_score_grade"].isin(["a-plus", "a", "b"]).sum()
        L.append(f"| {c} | {len(d):,} | {(d['palm_oil'] == 'oui').sum():,} "
                 f"({100 * (d['palm_oil'] == 'oui').mean():.0f} %) | {d['is_organic'].sum():,} | "
                 f"{green:,} ({100 * green / max(len(d), 1):.0f} %) |")
    L.append(f"| **Total** | **{len(final):,}** | | | |")
    L += ["", f"> {SOURCE_MENTION}", ""]
    (DOCS_DIR / "02_regles_nettoyage.md").write_text("\n".join(L), encoding="utf-8")


# =============================================================================
def main():
    log = CleaningLog()
    parts = [clean_one_file(name, log) for name in CATEGORIES]
    df = pd.concat(parts, ignore_index=True)
    df = dedupe_merged(df, log)
    df = df[KEEP_COLUMNS + ["category"]].copy()
    df = fix_values(df, log)
    df = add_columns(df, log)
    df = nova_imputation.run(df)   # étape 1c : NOVA manquant estimé (voir docs/02b_nova.md)
    for cat in CATEGORIES:
        part = df["category"] == cat
        log.add("N1", "imputation", cat,
                "NOVA vide -> estimé (produit le plus proche par ingrédients, sinon 5 produits proches)",
                "NOVA compte pour 10 % du Score Vert ; nova_group d'origine conservé, "
                "nova_source dit « officiel » ou « estimé » (précision mesurée : docs/02b_nova.md)",
                part.sum(), (df["nova_source"].ne("officiel") & part).sum())
    df = df.sort_values(["category", "scans_n"], ascending=[True, False]).reset_index(drop=True)

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(exist_ok=True)
    df.to_parquet(CLEAN_FILE, index=False)
    df.to_csv(CLEAN_CSV, index=False, encoding="utf-8-sig")
    log_df = log.to_frame()
    log_df.to_csv(LOG_FILE, index=False, encoding="utf-8-sig")
    write_report(log_df, df)

    print(f"[cleaning] {len(df):,} produits propres")
    print(df.groupby("category").size().to_string())
    print("[cleaning] -> data/clean/products_clean.parquet, cleaning_log.csv, docs/02_regles_nettoyage.md")
    check_clean.main()   # étape 1d : on relit le fichier propre et on vérifie chaque promesse


if __name__ == "__main__":
    main()
