"""Accueil : bienvenue, chiffres clés, comment ça marche, produits les plus verts."""
import streamlit as st

import auth
import ui
from recommender import best_in

df = ui.load_products()
user = st.session_state.user
swaps = auth.list_swaps(user["username"])

ui.hero(f"Bonjour {user['name']} !",
        "Ton paquet habituel a sûrement un cousin plus vert dans le même rayon. "
        "On le trouve pour toi, sans sacrifier ta santé ni ton plaisir.")

c1, c2, c3, c4 = st.columns(4)
c1.markdown(ui.kpi(ui.fmt_int(len(df)), "biscuits, céréales et chocolats vendus en France, analysés", "🛒"), unsafe_allow_html=True)
c2.markdown(ui.kpi(f"{(df.loc[df.category == 'biscuits', 'palm_oil'] == 'oui').mean() * 100:.0f} %",
                   "des biscuits avec huile de palme", "🌴"), unsafe_allow_html=True)
c3.markdown(ui.kpi(f"{df['green_score'].mean():.0f}/100", "Score Vert moyen", "🌱"), unsafe_allow_html=True)
c4.markdown(ui.kpi(f"+{sum(s['gain'] for s in swaps):.0f}", f"points gagnés ({len(swaps)} échanges)", "🏆"),
            unsafe_allow_html=True)

st.markdown("<div class='sv-section'>Comment ça marche ?</div>", unsafe_allow_html=True)
v1, v2 = st.columns([1.25, 1], gap="large")
with v1:
    if ui.VIDEO.exists():
        st.video(str(ui.VIDEO))
with v2:
    st.markdown(ui.points_explainer(), unsafe_allow_html=True)
s1, s2, s3 = st.columns(3)
for col, num, title, text in [
    (s1, 1, "Choisis ton produit", "Cherche ton paquet habituel par son nom, ou prends en photo son code-barres."),
    (s2, 2, "Découvre son Score Vert", "Une note sur 100 : éco-score, huile de palme, bio et niveau de transformation."),
    (s3, 3, "Échange-le", "3 produits du même type, au Nutri-Score égal ou meilleur, mais plus verts."),
]:
    col.markdown(f"<div class='sv-step'><div class='sv-step-num'>{num}</div><h4>{title}</h4><p>{text}</p></div>",
                 unsafe_allow_html=True)

st.write("")
b1, b2, b3 = st.columns(3)
b1.page_link("pages/2_echanger.py", label="Échanger un produit", icon="🔄", width="stretch")
b2.page_link("pages/3_scanner.py", label="Scanner un code-barres", icon="📷", width="stretch")
b3.page_link("pages/4_assistant.py", label="Poser une question", icon="💬", width="stretch")

st.markdown("<div class='sv-section'>Les champions du Score Vert</div>", unsafe_allow_html=True)
st.markdown("<div class='sv-muted'>Les plus verts de chaque rayon, avec un Nutri-Score de A à C.</div>",
            unsafe_allow_html=True)
cols = st.columns(3)
for col, cat in zip(cols, ["biscuits", "breakfast_cereals", "chocolates"]):
    with col:
        st.markdown(f"#### {ui.CAT_EMOJI[cat]} {ui.CAT_FR[cat]}")
        for i, (_, p) in enumerate(best_in(df, category=cat, nutri_max="c", n=2).iterrows(), 1):
            st.markdown(ui.product_card(p, rank=i), unsafe_allow_html=True)

ui.footer()
