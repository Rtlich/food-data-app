"""Scanner : une photo (ou un code) -> le produit, son Score Vert et des alternatives.
Plus un calculateur pour noter un produit à la main, quand il n'est nulle part."""
import pandas as pd
import streamlit as st
from PIL import Image

import ui
from green_score import CRITERIA_LABELS, ECO_POINTS, score_one
from recommender import alternatives_for
from scanner import find_product, read_code

df = ui.load_products()

ui.hero("Scanne ton produit",
        "Prends en photo le code-barres ou le QR code : on calcule son Score Vert et on te propose mieux.", "📷")


@st.cache_data(ttl=3600, show_spinner="Recherche du produit…")
def lookup(code: str):
    return find_product(code, ui.load_products())


def show_details(details: dict) -> None:
    rows = [{"Critère": CRITERIA_LABELS[k], "Points": v["points"], "Poids": f"{int(v['poids'] * 100)} %",
             "Contribution": v["contribution"]} for k, v in details.items()]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def show_result(code: str) -> None:
    prod = lookup(code)
    if prod is None:
        st.error(f"Code **{code}** introuvable dans nos données et sur Open Food Facts. "
                 "Tu peux le noter toi-même dans l'onglet « Calculateur ».")
        return
    score = prod["score"]["score"]
    prod["green_score"] = score
    st.markdown(f"<div class='sv-muted'>Code {code} · source : {prod['source']}</div>", unsafe_allow_html=True)
    c1, c2 = st.columns([1.2, 1], gap="large")
    with c1:
        st.markdown(ui.product_card(prod, highlight=True), unsafe_allow_html=True)
    with c2:
        if score is None:
            st.warning("L'éco-score de ce produit est inconnu : impossible de calculer son Score Vert. "
                       "Essaie le calculateur si tu connais ses informations.")
        else:
            st.markdown("**Détail du Score Vert**")
            show_details(prod["score"]["details"])
    if score is None or not prod.get("category"):
        if score is not None:
            st.info("Ce produit n'est pas un biscuit, des céréales ou du chocolat : "
                    "nous n'avons pas d'alternatives à proposer pour ce rayon.")
        return
    alts, scope = alternatives_for(df, pd.Series(prod), n=3)
    st.markdown("<div class='sv-section'>Plus vert, dans le même rayon</div>", unsafe_allow_html=True)
    if alts.empty:
        st.success("🏆 Déjà parmi les plus verts de son rayon à Nutri-Score égal !")
        return
    st.markdown(f"<div class='sv-muted'>Recherche : {scope}</div>", unsafe_allow_html=True)
    for col, (i, (_, a)) in zip(st.columns(3), enumerate(alts.iterrows(), 1)):
        col.markdown(ui.product_card(a, gain=a["gain"], rank=i), unsafe_allow_html=True)


tab_photo, tab_code, tab_calc = st.tabs(["📷 Photo (code-barres ou QR)", "⌨️ Saisir le code", "🧮 Calculateur"])

with tab_photo:
    st.markdown("Envoie une photo **nette** du **code-barres** ou du **QR code** du paquet "
                "(de face, bien éclairé), ou utilise la caméra.")
    up = st.file_uploader("Photo du paquet", type=["png", "jpg", "jpeg", "webp"])
    st.caption("🔒 Ta photo est analysée en mémoire puis oubliée : elle n'est ni enregistrée ni envoyée à un tiers. "
               "Seul le code lu est envoyé à Open Food Facts si le produit n'est pas dans nos données.")
    if st.toggle("Utiliser la caméra"):
        cam = st.camera_input("Vise le code-barres ou le QR code")
        up = cam or up
    if up is not None:
        img = Image.open(up)
        c1, c2 = st.columns([1, 3])
        c1.image(img, caption="Ta photo", width="stretch")
        with c2:
            with st.spinner("Lecture du code…"):
                found = read_code(img)
            code = found["code"]
            if code is None and found["raw"]:
                st.error("QR code lu, mais il ne contient pas de code-barres produit "
                         f"(contenu : « {found['raw'][:120]} »). Essaie le code-barres du paquet.")
            elif code is None:
                st.error("Code illisible. Rapproche-toi, évite les reflets, ou saisis le code à la main.")
            else:
                st.success(f"{found['kind'].capitalize()} lu : **{code}**")
        if code:
            show_result(code)

with tab_code:
    with st.form("code_form"):
        typed = st.text_input("Code-barres (les chiffres sous les barres)", placeholder="3017620422003")
        go = st.form_submit_button("Chercher", type="primary")
    if go:
        typed = typed.strip()
        if typed.isdigit() and 8 <= len(typed) <= 14:
            show_result(typed)
        else:
            st.error("Un code-barres contient 8 à 14 chiffres.")

with tab_calc:
    st.markdown("Note un produit **à la main**, avec les informations de son emballage.")
    c1, c2 = st.columns([1.3, 1], gap="large")
    with c1:
        eco = st.select_slider("Éco-score (sur le paquet ou le site Open Food Facts)", options=list(ECO_POINTS),
                               value="c", format_func=lambda g: ui.ECO_TXT[g])
        palm = st.radio("Huile de palme dans les ingrédients ?", ["non", "oui", "peut-être", "inconnu"],
                        horizontal=True, format_func={"non": "Non", "oui": "Oui", "peut-être": "Peut-être",
                                                      "inconnu": "Je ne sais pas"}.get)
        bio = st.toggle("Label bio (AB, Eurofeuille)")
        nova = st.select_slider("Niveau de transformation (NOVA)", options=[1, 2, 3, 4, None], value=4,
                                format_func=lambda n: {1: "1 · brut", 2: "2 · ingrédient", 3: "3 · transformé",
                                                       4: "4 · ultra-transformé", None: "inconnu"}[n])
    res = score_one(eco, palm, bio, nova)
    with c2:
        st.markdown(f"<div style='display:flex;justify-content:center'>{ui.score_ring(res['score'], 170)}</div>",
                    unsafe_allow_html=True)
        tips = []
        if palm != "non":
            tips.append(f"sans huile de palme : +{0.2 * (100 - {'oui': 0, 'peut-être': 25, 'inconnu': 50}[palm]):.0f} pts")
        if not bio:
            tips.append("en version bio : +10 pts")
        if eco not in ("a-plus", "a"):
            tips.append(f"avec un éco-score A : +{0.6 * (85 - ECO_POINTS[eco]):.0f} pts")
        if tips:
            st.markdown("**Pour gagner des points :**\n" + "\n".join(f"- {t}" for t in tips))
    show_details(res["details"])

ui.footer()
