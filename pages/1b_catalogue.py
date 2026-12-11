"""Catalogue : les produits en photo, chacun avec son Score Vert calculé.
Les photos viennent d'Open Food Facts, produit par produit (12 par page, mises en cache)."""
import math

import streamlit as st

import ui

df = ui.load_products()
index = ui.product_index()
PER_PAGE = 12

ui.hero("Le catalogue Score Vert",
        "Chaque produit en photo, avec son Score Vert calculé à partir de nos données.", "🛍️")

# ----------------------------------------------------------------------------- filtres (une seule ligne)
f1, f2, f3 = st.columns([1.3, 1.6, 1])
cat = f1.segmented_control("Rayon", ["Tous", "biscuits", "breakfast_cereals", "chocolates"], default="Tous",
                           format_func=lambda c: c if c == "Tous" else f"{ui.CAT_EMOJI[c]} {ui.CAT_FR[c]}")
query = f2.text_input("Rechercher", placeholder="ex. muesli, Lindt, cookies…")
sort = f3.selectbox("Trier par", ["Plus populaires", "Score Vert ↓", "Score Vert ↑"])

g1, g2, g3, g4 = st.columns([1, 1, 1, 1.6])
palm_free = g1.toggle("🌴 Sans palme")
organic = g2.toggle("🌾 Bio")
good_nutri = g3.toggle("🥗 Nutri-Score A-B")
min_score = g4.slider("Score Vert minimum", 0, 100, 0, step=5)

pool = df if cat in (None, "Tous") else df[df["category"] == cat]
if query.strip():
    hits = index.search(query, k=400, min_sim=0.15)
    pool = pool[pool["code"].isin(hits["code"])]
if palm_free:
    pool = pool[pool["palm_oil"] == "non"]
if organic:
    pool = pool[pool["is_organic"]]
if good_nutri:
    pool = pool[pool["nutriscore_grade"].isin(["a", "b"])]
if min_score:
    pool = pool[pool["green_score"] >= min_score]

if sort == "Score Vert ↓":
    pool = pool.sort_values(["green_score", "popularity"], ascending=[False, False])
elif sort == "Score Vert ↑":
    pool = pool.sort_values(["green_score", "popularity"], ascending=[True, False])
else:
    pool = pool.sort_values("popularity", ascending=False)

n = len(pool)
st.markdown(f"<div class='sv-muted'>{ui.fmt_int(n)} produit{'s' if n > 1 else ''} · "
            f"Score Vert moyen {pool['green_score'].mean():.0f}/100</div>" if n else
            "<div class='sv-muted'>Aucun produit ne correspond à ces filtres.</div>", unsafe_allow_html=True)
if not n:
    st.stop()

# ----------------------------------------------------------------------------- pagination
pages = math.ceil(n / PER_PAGE)
key = (cat, query, sort, palm_free, organic, good_nutri, min_score)
if st.session_state.get("cat_key") != key:                  # filtres changés -> retour page 1
    st.session_state.cat_key, st.session_state.cat_page = key, 1
page = st.session_state.get("cat_page", 1)
shown = pool.iloc[(page - 1) * PER_PAGE: page * PER_PAGE]

with st.spinner("Chargement des photos…"):
    images = ui.images_for(shown["code"])

for start in range(0, len(shown), 4):
    for col, (_, p) in zip(st.columns(4), shown.iloc[start:start + 4].iterrows()):
        with col:
            st.markdown(ui.tile(p, images.get(str(p["code"]))), unsafe_allow_html=True)
            if st.button("Plus vert ? →", key=f"alt_{p['code']}", width="stretch"):
                st.session_state.swap_pick = p["code"]
                st.session_state.swap_query = ""
                st.switch_page("pages/2_echanger.py")

p1, p2, p3 = st.columns([1, 2, 1])
if p1.button("← Précédent", disabled=page <= 1, width="stretch"):
    st.session_state.cat_page = page - 1
    st.rerun()
p2.markdown(f"<div style='text-align:center;padding-top:8px'>Page <b>{page}</b> / {pages}</div>",
            unsafe_allow_html=True)
if p3.button("Suivant →", disabled=page >= pages, width="stretch"):
    st.session_state.cat_page = page + 1
    st.rerun()

st.caption("Photos : Open Food Facts (contributeurs), licence CC BY-SA. Un produit sans photo affiche son rayon.")
ui.footer()
