"""
chatbot.py — l'assistant qui répond aux questions de Léa À PARTIR DE NOS DONNÉES.

Principe en 2 étages (règle du sujet : le modèle de langage ne produit jamais un chiffre) :

  1. NOTRE CODE comprend la question et calcule la réponse :
       - trouver le produit cité (recherche floue sur nom + marque, TF-IDF sur les lettres,
         qui tolère les fautes : « prince choclat » -> « Prince Goût Chocolat ») ;
       - repérer l'intention (score, palme, bio, allergènes, alternatives, meilleurs produits...) ;
       - lire / calculer les faits dans les données nettoyées.
     -> une réponse complète en français, qui suffit toute seule.

  2. (optionnel) CLAUDE reformule ces faits en une réponse naturelle, s'il y a une clé API.
     Garde-fou : si la reformulation contient un nombre absent des faits calculés, on la jette
     et on affiche la réponse de l'étage 1.
"""
from __future__ import annotations

import os
import re
import unicodedata

import numpy as np
import pandas as pd
import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from green_score import ECO_POINTS
from recommender import NUTRI_RANK, alternatives, best_in

MODEL = "claude-opus-5-5"
ECO_LABEL = {"a-plus": "A+", "a": "A", "b": "B", "c": "C", "d": "D", "e": "E", "f": "F"}
CAT_WORDS = {"biscuit": "biscuits", "cookie": "biscuits", "gateau": "biscuits", "sable": "biscuits",
             "cereale": "breakfast_cereals", "muesli": "breakfast_cereals", "granola": "breakfast_cereals",
             "flocon": "breakfast_cereals", "petit-dej": "breakfast_cereals", "petit dej": "breakfast_cereals",
             "chocolat": "chocolates", "tablette": "chocolates"}
CAT_FR = {"biscuits": "biscuits", "breakfast_cereals": "céréales", "chocolates": "chocolats"}
ALLERGENS = {"gluten": "en:gluten", "ble": "en:gluten", "lait": "en:milk", "lactose": "en:milk",
             "soja": "en:soybeans", "oeuf": "en:eggs", "noisette": "en:nuts", "noix": "en:nuts",
             "amande": "en:nuts", "fruits a coque": "en:nuts", "arachide": "en:peanuts",
             "cacahuete": "en:peanuts", "sesame": "en:sesame-seeds"}
ALLERGEN_FR = {"en:gluten": "gluten", "en:milk": "lait", "en:soybeans": "soja", "en:eggs": "œuf",
               "en:nuts": "fruits à coque", "en:peanuts": "arachide", "en:sesame-seeds": "sésame"}
INGREDIENT_WORDS = {  # mots (sans accents) qui trahissent un allergène dans la liste d'ingrédients
    "en:gluten": ["ble", "froment", "gluten", "orge", "seigle", "epeautre", "avoine", "wheat"],
    "en:milk": ["lait", "beurre", "creme", "lactose", "lactoserum", "fromage", "milk"],
    "en:soybeans": ["soja", "soy"], "en:eggs": ["oeuf", "egg"],
    "en:nuts": ["noisette", "amande", "noix", "cajou", "pistache", "hazelnut", "almond"],
    "en:peanuts": ["arachide", "cacahuete", "peanut"], "en:sesame-seeds": ["sesame"],
}
INTENTS = [  # (intention, mots-clés sans accents) — l'ordre compte : la 1re trouvée gagne
    ("definition", ["c'est quoi", "cest quoi", "c est quoi", "qu est ce", "quoi le", "quoi la", "qu'est-ce", "quest-ce", "que veut dire", "comment est calcule",
                    "comment calcul", "explique", "definition", "ca veut dire"]),
    ("compare", ["compare", " vs ", " versus ", "difference entre", "lequel", "laquelle"]),
    ("alternative", ["alternative", "remplacer", "a la place", "plus vert", "plus ecolo", "mieux que",
                     "echanger", "substitut", "equivalent"]),
    ("best", ["meilleur", "top", "conseille", "recommande", "propose", "lesquels", "quels sont"]),
    ("stats", ["combien", "pourcentage", "proportion", "statistique"]),
    ("allergen", ["allergene", "allergie", "contient", "gluten", "lactose", "intolerant", "sans lait"]),
    ("palm", ["palme"]),
    ("bio", ["bio", "organic", "equitable"]),
    ("vegan", ["vegan", "vegetarien", "vegetalien"]),
    ("nova", ["nova", "transforme", "additif"]),
    ("nutri", ["nutri", "sante", "sucre", "sel", "gras", "calorie", "kcal", "healthy"]),
    ("eco", ["eco-score", "ecoscore", "eco score", "environnement", "planete", "climat", "carbone"]),
    ("ingredients", ["ingredient", "compose", "composition", "dedans"]),
    ("score", ["score vert", "note", "score"]),
]
STOPWORDS = set("""le la les un une des du de d l au aux et ou est sont a ce cet cette ces quel quelle quels
quelles mon ma mes ton ta tes son sa ses pour par avec sans dans sur que qui quoi est-ce il elle ils
elles je tu on nous vous y en ne pas plus moins tres bien bon bonne meilleur meilleure donne dis moi
peux tu peut produit produits paquet marque t s c j n qu ca combien celui ceux lui leur""".split())

DEFINITIONS = {
    "score vert": "Le Score Vert est notre note sur 100 : 60 % éco-score (A+ = 100 … F = 0), 20 % huile de "
                  "palme (sans = 100, inconnu = 50, peut-être = 25, avec = 0), 10 % bio et 10 % NOVA "
                  "(1 = 100 … 4 = 0). Il n'existe dans aucune colonne d'Open Food Facts : c'est notre calcul.",
    "nova": "NOVA classe les aliments selon leur transformation : 1 = brut ou peu transformé, "
            "2 = ingrédient culinaire, 3 = transformé, 4 = ultra-transformé (additifs, arômes, émulsifiants). "
            "Quand il manque, nous l'estimons à partir de produits qui se ressemblent (mention « estimé »).",
    "eco": "L'éco-score (A+ à F) mesure l'impact environnemental d'un produit : analyse de cycle de vie, "
           "plus des bonus et malus (origine, emballage, labels, espèces menacées comme l'huile de palme).",
    "nutri": "Le Nutri-Score (A à E) note la qualité nutritionnelle : il pénalise sucres, sel, graisses "
             "saturées et calories, et favorise fibres, protéines, fruits et légumes. Nos alternatives "
             "ont toujours un Nutri-Score égal ou meilleur.",
    "palm": "L'huile de palme est liée à la déforestation. Nous utilisons l'analyse des ingrédients "
            "d'Open Food Facts : avec, sans, peut-être, ou inconnu quand la liste d'ingrédients manque.",
}


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text).lower())
    return "".join(c for c in text if not unicodedata.combining(c)).replace("’", "'")


class ProductIndex:
    """Recherche floue de produits par nom + marque (tolère fautes et ordre des mots)."""

    def __init__(self, df: pd.DataFrame):
        self.df = df.reset_index(drop=True)
        text = (self.df["product_name"].fillna("") + " " + self.df["brand_main"].fillna("")).map(norm)
        self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True, min_df=2)
        self.matrix = self.vec.fit_transform(text)
        self.boost = np.log1p(self.df["popularity"].to_numpy()) / 100   # départage : le plus connu

    def search(self, query: str, k: int = 5, min_sim: float = 0.0) -> pd.DataFrame:
        q = norm(query).strip()
        if len(q) < 2:
            return self.df.iloc[0:0]
        sim = linear_kernel(self.vec.transform([q]), self.matrix).ravel()
        top = np.argsort(-(sim + self.boost))[:k]
        out = self.df.iloc[top].assign(similarity=sim[top])
        return out[out["similarity"] >= min_sim]


# =============================================================================
# Étage 1 : comprendre et calculer
# =============================================================================
def detect_intent(q: str) -> str:
    for intent, words in INTENTS:
        if any(w in q for w in words):
            return intent
    return "general"   # aucune intention reconnue : fiche produit si un produit est cité


def detect_category(q: str) -> str | None:
    return next((c for w, c in CAT_WORDS.items() if w in q), None)


def product_query(q: str) -> str:
    """Retire les mots de la question pour ne garder que le produit cité."""
    q = re.sub(r"[?!.,;:«»\"()]", " ", q)
    q = re.sub(r"-(il|elle|ils|elles|on|ce|ci|la)\b", " ", q)     # « contient-il », « celui-ci »
    for _, words in INTENTS:
        for w in words:
            q = q.replace(w.strip(), " ")
    return " ".join(w for w in q.split() if w not in STOPWORDS and len(w) > 1)


def describe(p: pd.Series) -> list[str]:
    """Les faits essentiels d'un produit, en phrases courtes."""
    nova_txt = ("NOVA inconnu" if pd.isna(p["nova_filled"]) else
                f"NOVA {int(p['nova_filled'])}" + (" (estimé)" if p["nova_source"] == "estimé" else ""))
    palm = {"oui": "oui", "non": "non (sans huile de palme)", "peut-être": "peut-être",
            "inconnu": "inconnu (liste d'ingrédients absente)"}
    return [f"Produit : {p['product_name']} ({p['brand_main']}, {CAT_FR[p['category']]})",
            f"Score Vert : {p['green_score']:.0f}/100",
            f"Éco-score : {ECO_LABEL[p['environmental_score_grade']]} · Nutri-Score : {p['nutriscore_grade'].upper()} · {nova_txt}",
            f"Huile de palme : {palm[p['palm_oil']]} · Bio : {'oui' if p['is_organic'] else 'non'}"]


def answer(question: str, df: pd.DataFrame, index: ProductIndex, context_code: str | None = None) -> dict:
    """Répond à une question. Renvoie {text, facts, products, context_code}."""
    q = norm(question)
    intent = detect_intent(q)
    category = detect_category(q)
    pq = product_query(q)

    # --- Le produit cité (ou celui de la conversation précédente)
    hits = index.search(pq, k=5, min_sim=0.45) if pq else index.df.iloc[0:0]
    if category is not None and not hits.empty:
        hits = hits[hits["category"] == category] if (hits["category"] == category).any() else hits
    product = hits.iloc[0] if not hits.empty else None
    # Question de suite (« et ses alternatives ? ») : aucun mot de produit -> produit précédent.
    # Si des mots de produit sont là mais ne correspondent à rien, on ne réutilise PAS le contexte.
    follow_up = len(pq.replace(" ", "")) < 3
    if product is None and follow_up and context_code and intent not in ("best", "stats", "definition"):
        ctx = df[df["code"] == context_code]
        product = ctx.iloc[0] if not ctx.empty else None

    # --- Définitions (sans produit)
    if intent == "definition" or (product is None and intent in ("nova", "eco", "nutri", "palm", "score")):
        key = next((k for k in ["score vert", "nova", "nutri", "palm", "eco"]
                    if k in q or (k == "palm" and "palme" in q) or (k == "eco" and "eco" in q)), "score vert")
        return _reply(DEFINITIONS[key], [DEFINITIONS[key]], [], context_code)

    # --- Statistiques sur nos données
    if intent == "stats":
        sub = df[df["category"] == category] if category else df
        label = CAT_FR[category] if category else "produits (biscuits, céréales, chocolats)"
        facts = [f"Nombre de {label} vendus en France dans nos données : {len(sub):,}".replace(",", " "),
                 f"Avec huile de palme : {(sub['palm_oil'] == 'oui').mean() * 100:.0f} %",
                 f"Bio : {sub['is_organic'].mean() * 100:.0f} %",
                 f"Éco-score A+, A ou B : {sub['environmental_score_grade'].isin(['a-plus', 'a', 'b']).mean() * 100:.0f} %",
                 f"Score Vert moyen : {sub['green_score'].mean():.0f}/100"]
        return _reply("Voici ce que disent nos données :\n- " + "\n- ".join(facts), facts, [], context_code)

    # --- Les meilleurs produits d'un rayon
    if intent == "best" and (product is None or category):
        cat = category or (product["category"] if product is not None else "biscuits")
        nutri_max = "c" if any(w in q for w in ["sain", "sante", "healthy", "leger"]) else None
        top = best_in(df, category=cat, nutri_max=nutri_max, n=5)
        if "palme" in q:
            top = best_in(df[df["palm_oil"] == "non"], category=cat, nutri_max=nutri_max, n=5)
        facts = [f"{r.product_name} ({r.brand_main}) : Score Vert {r.green_score:.0f}/100, "
                 f"éco-score {ECO_LABEL[r.environmental_score_grade]}, Nutri-Score {r.nutriscore_grade.upper()}"
                 for r in top.itertuples()]
        head = f"Les {len(top)} {CAT_FR[cat]} au meilleur Score Vert" + (
            " sans huile de palme" if "palme" in q else "") + (
            " (Nutri-Score A à C)" if nutri_max else "") + " :"
        return _reply(head + "\n- " + "\n- ".join(facts), [head] + facts, list(top["code"]),
                      top.iloc[0]["code"] if len(top) else context_code)

    if product is None:
        msg = ("Je n'ai pas trouvé ce produit dans nos données (biscuits, céréales et chocolats vendus en "
               "France). Essayez avec le nom et la marque, par exemple « Prince LU » ou « muesli Bjorg », "
               "ou demandez « quels sont les meilleurs biscuits ? ».")
        return _reply(msg, [msg], [], context_code)

    code = product["code"]
    facts = describe(product)

    # --- Comparer deux produits
    if intent == "compare":
        parts = [product_query(x) for x in re.split(r"\bet\b|\bvs\b|\bversus\b|\bou\b|,|\bavec\b", q)]
        found = [index.search(x, k=1, min_sim=0.45) for x in parts if len(x) >= 3]
        found = [f.iloc[0] for f in found if not f.empty]
        if len(found) >= 2 and found[0]["code"] != found[1]["code"]:
            a, b = found[0], found[1]
            winner = a if a["green_score"] >= b["green_score"] else b
            facts = describe(a) + describe(b) + [
                f"Le plus vert : {winner['product_name']} "
                f"(écart de {abs(a['green_score'] - b['green_score']):.0f} points de Score Vert)"]
            return _reply("\n".join(facts), facts, [a["code"], b["code"]], winner["code"])

    # --- Alternatives plus vertes
    if intent in ("alternative", "best"):
        alts, scope = alternatives(df, code, n=3)
        if alts.empty:
            facts.append("Aucune alternative plus verte avec un Nutri-Score égal ou meilleur dans nos données : "
                         "ce produit est déjà parmi les meilleurs de son rayon.")
        else:
            facts.append(f"Alternatives plus vertes ({scope}), Nutri-Score égal ou meilleur :")
            facts += [f"{r.product_name} ({r.brand_main}) : Score Vert {r.green_score:.0f}/100 "
                      f"(+{r.gain:.0f} points), éco-score {ECO_LABEL[r.environmental_score_grade]}, "
                      f"Nutri-Score {r.nutriscore_grade.upper()}" for r in alts.itertuples()]
        return _reply("\n".join(facts), facts, [code] + list(alts["code"]), code)

    # --- Questions ciblées sur un produit
    extra = []
    if intent == "allergen":
        tags = str(product.get("allergens_tags") or "")
        ing = norm(product.get("ingredients_text") or "")
        present = sorted({ALLERGEN_FR.get(t, t.replace("en:", "")) for t in tags.split(",") if t.strip()})
        asked = list(dict.fromkeys(v for k, v in ALLERGENS.items() if k in q))
        for tag in asked:
            words = [w for w in INGREDIENT_WORDS[tag] if re.search(rf"\b{w}", ing)]
            if tag in tags:
                verdict = "présent (allergène déclaré)"
            elif words:
                verdict = f"présent dans la liste d'ingrédients ({', '.join(words)})"
            elif not ing:
                verdict = "impossible à dire : ni allergènes ni ingrédients renseignés"
            else:
                verdict = "non trouvé dans les allergènes ni dans les ingrédients"
            extra.append(f"{ALLERGEN_FR[tag].capitalize()} : {verdict}")
        extra.append("Allergènes déclarés : " + (", ".join(present) if present else "non renseignés"))
        extra.append("Vérifiez toujours l'emballage en cas d'allergie.")
    elif intent == "ingredients":
        ing = product.get("ingredients_text")
        extra.append("Ingrédients : " + (ing[:500] + ("…" if len(ing) > 500 else "")
                                         if isinstance(ing, str) else "liste non renseignée dans les données"))
    elif intent == "nutri":
        for col, lab, unit in [("energy-kcal_100g", "Énergie", "kcal"), ("sugars_100g", "Sucres", "g"),
                               ("fat_100g", "Lipides", "g"), ("salt_100g", "Sel", "g"), ("fiber_100g", "Fibres", "g")]:
            v = product.get(col)
            extra.append(f"{lab} pour 100 g : " + (f"{v:.1f} {unit}" if pd.notna(v) else "inconnu"))
        if product.get("nutrition_suspect"):
            extra.append("Attention : ces valeurs semblent incohérentes dans la base, à vérifier sur le paquet.")
    elif intent == "nova":
        extra.append(f"Nombre d'additifs : {int(product['additives_n'])}" if pd.notna(product.get("additives_n"))
                     else "Nombre d'additifs : inconnu")
    elif intent == "vegan":
        extra.append("Vegan : " + ("oui" if product["is_vegan"] else "non ou inconnu")
                     + " · Végétarien : " + ("oui" if product["is_vegetarian"] else "non ou inconnu"))
    facts += extra
    return _reply("\n".join(facts), facts, [code], code)


def _reply(text, facts, products, context_code) -> dict:
    return {"text": text, "facts": facts, "products": products, "context_code": context_code, "llm": False}


# =============================================================================
# Étage 2 (optionnel) : une IA reformule, sans jamais inventer de chiffre
# =============================================================================
# Clés GRATUITES possibles (aucune carte bancaire) :
#   - Groq  : https://console.groq.com/keys          -> clé « gsk_… »  (modèle Llama, très rapide)
#   - Gemini: https://aistudio.google.com/apikey     -> clé « AIza… »  (offre gratuite Google)
# Claude (clé « sk-ant-… ») reste possible mais n'est pas gratuit.
# La clé vient des secrets (GROQ_API_KEY, GEMINI_API_KEY, ANTHROPIC_API_KEY) ou est collée
# par l'utilisateur dans la page Assistant (gardée seulement pendant sa session).
PROVIDERS = {
    "groq": {"label": "Llama (Groq, gratuit)", "env": "GROQ_API_KEY", "model_env": "GROQ_MODEL",
             "model": "llama-3.3-70b-versatile", "prefix": "gsk_"},
    "gemini": {"label": "Gemini (Google, gratuit)", "env": "GEMINI_API_KEY", "model_env": "GEMINI_MODEL",
               "model": "gemini-2.5-flash", "prefix": "AIza"},
    "claude": {"label": "Claude (Anthropic)", "env": "ANTHROPIC_API_KEY", "model_env": "CLAUDE_MODEL",
               "model": MODEL, "prefix": "sk-ant-"},
}

SYSTEM_PROMPT = """Tu es l'assistant de l'appli « EcoBite » (slogan : « Chaque bouchée compte. »), qui aide Léa, 22 ans, étudiante, à choisir \
des biscuits, céréales et chocolats plus respectueux de la planète au supermarché.

On te donne la question de Léa et des FAITS calculés par l'appli à partir des données Open Food Facts.
Reformule ces faits en une réponse naturelle, chaleureuse et courte (2 à 5 phrases, ou une courte liste \
si plusieurs produits), en français, en tutoyant Léa.

Règles strictes :
- N'utilise QUE les faits fournis pour parler des produits. N'ajoute aucun produit, aucune note, \
aucun nombre qui n'y figure pas. Ne fais aucun calcul toi-même.
- Si les faits ne répondent pas à la question, tu peux donner une explication générale courte, \
SANS AUCUN CHIFFRE, puis proposer de demander un produit précis.
- Pas de conseil médical : pour les allergies, rappelle de vérifier l'emballage."""


def detect_provider(key: str) -> str | None:
    key = (key or "").strip()
    return next((name for name, p in PROVIDERS.items() if key.startswith(p["prefix"])), None)


def llm_config(user_key: str | None = None) -> dict | None:
    """Choisit l'IA : d'abord la clé collée par l'utilisateur, puis les secrets (Groq, Gemini, Claude)."""
    if user_key and detect_provider(user_key):
        name = detect_provider(user_key)
        return {"provider": name, "key": user_key.strip(), **PROVIDERS[name]}
    for name, p in PROVIDERS.items():
        key = os.environ.get(p["env"])
        if key:
            return {"provider": name, "key": key, **p}
    return None


def llm_available(user_key: str | None = None) -> bool:
    return llm_config(user_key) is not None


def _numbers(text: str) -> set[str]:
    return {f"{float(n.replace(',', '.')):g}" for n in re.findall(r"\d+(?:[.,]\d+)?", text)}


def _call_groq(cfg: dict, user_msg: str) -> str:
    r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=30,
                      headers={"Authorization": f"Bearer {cfg['key']}"},
                      json={"model": os.environ.get(cfg["model_env"], cfg["model"]), "temperature": 0.3,
                            "max_tokens": 700,
                            "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                                         {"role": "user", "content": user_msg}]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def _call_gemini(cfg: dict, user_msg: str) -> str:
    model = os.environ.get(cfg["model_env"], cfg["model"])
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                      timeout=30, headers={"x-goog-api-key": cfg["key"]},
                      json={"system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                            "contents": [{"role": "user", "parts": [{"text": user_msg}]}],
                            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 700}})
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts)


def _call_claude(cfg: dict, user_msg: str) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=cfg["key"])
    response = client.beta.messages.create(
        model=os.environ.get(cfg["model_env"], cfg["model"]),
        max_tokens=1024,
        output_config={"effort": "low"},          # simple reformulation : peu de réflexion
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",                       # si refus de sécurité, un autre modèle reprend
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )
    if response.stop_reason == "refusal":
        return ""
    return "".join(b.text for b in response.content if b.type == "text")


CALLERS = {"groq": _call_groq, "gemini": _call_gemini, "claude": _call_claude}


def rephrase(question: str, result: dict, user_key: str | None = None) -> dict:
    """Demande à l'IA une version naturelle. En cas de problème, garde la réponse calculée
    et indique l'erreur dans result["llm_error"]."""
    cfg = llm_config(user_key)
    if cfg is None:
        return result
    facts = "\n".join(f"- {f}" for f in result["facts"])
    user_msg = f"Question de Léa : {question}\n\nFAITS :\n{facts}"
    try:
        text = CALLERS[cfg["provider"]](cfg, user_msg).strip()
    except requests.HTTPError as e:
        code = e.response.status_code if e.response is not None else "?"
        why = {400: "clé refusée ou requête invalide", 401: "clé refusée", 403: "clé refusée", 429: "quota gratuit atteint, réessaie dans une minute",
               404: "modèle introuvable"}.get(code, f"erreur {code}")
        return {**result, "llm_error": f"{cfg['label']} : {why}"}
    except Exception as e:  # réseau, réponse inattendue... : l'appli continue avec la réponse calculée
        return {**result, "llm_error": f"{cfg['label']} : indisponible ({type(e).__name__})"}
    # Garde-fou : aucun nombre inventé
    if not text:
        return result
    if not _numbers(text) <= _numbers(facts + " " + question):
        return {**result, "llm_error": "réponse de l'IA écartée (chiffre absent des données)"}
    return {**result, "text": text, "llm": cfg["label"]}
