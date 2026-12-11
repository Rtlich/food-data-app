"""Échanger : Léa choisit son produit habituel, l'appli propose 3 alternatives plus vertes."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import auth
import ui
from green_score import breakdown
from recommender import alternatives

df = ui.load_products()
index = ui.product_index()
user = st.session_state.user

ui.hero("Échange ton produit habituel",
        "Même type de produit · Nutri-Score égal ou meilleur · plus vert pour la planète.", "🔄")

with st.expander("🔄 C'est quoi, un échange ? Et que valent les points ?", expanded=not st.session_state.get("seen_concept")):
    st.markdown(ui.points_explainer(), unsafe_allow_html=True)
st.session_state.seen_concept = True

# ----------------------------------------------------------------------------- choix du produit
c1, c2 = st.columns([1.5, 2])
with c1:
    cat = st.segmented_control("Rayon", ["Tous", "biscuits", "breakfast_cereals", "chocolates"], default="Tous",
                               format_func=lambda c: c if c == "Tous" else f"{ui.CAT_EMOJI[c]} {ui.CAT_FR[c]}")
with c2:
    query = st.text_input("Ton produit habituel", placeholder="ex. Prince LU, Special K, chocolat noir Lindt…",
                          value=st.session_state.get("swap_query", ""))

pool = df if cat in (None, "Tous") else df[df["category"] == cat]
if query.strip():
    res = index.search(query, k=60, min_sim=0.15)
    res = res[res["code"].isin(pool["code"])].head(12)
else:
    res = pool.sort_values("popularity", ascending=False).head(12)

picked = st.session_state.pop("swap_pick", None)        # produit choisi dans le catalogue (une fois)
if picked is not None and picked in set(df["code"]):
    if picked not in set(res["code"]):
        res = pd.concat([df[df["code"] == picked], res])
    st.session_state.swap_code = picked
default = st.session_state.get("swap_code")

if res.empty:
    st.info("Aucun produit trouvé. Essaie avec le nom et la marque, ou un autre rayon.")
    st.stop()

labels = {r.code: f"{ui.CAT_EMOJI[r.category]}  {r.product_name} · {r.brand_main}"
                  f"{' · ' + str(r.quantity) if isinstance(r.quantity, str) else ''}  —  Score Vert {r.green_score:.0f}"
          for r in res.itertuples()}
code = st.selectbox("Choisis le bon paquet", list(labels), format_func=labels.get,
                    index=list(labels).index(default) if default in labels else 0)
st.session_state.swap_code = code

o1, o2, o3, _ = st.columns([1, 1, 1, 2])
palm_free = o1.toggle("🌴 Sans huile de palme")
organic = o2.toggle("🌾 Bio uniquement")
vegan = o3.toggle("🌱 Vegan")

p = df[df["code"] == code].iloc[0]
alts, scope = alternatives(df, code, n=3, palm_free=palm_free, organic=organic, vegan=vegan)

# ----------------------------------------------------------------------------- produit actuel
left, right = st.columns([1, 1.25], gap="large")
with left:
    st.markdown("<div class='sv-section'>Ton produit</div>", unsafe_allow_html=True)
    st.markdown(ui.product_card(p, highlight=True), unsafe_allow_html=True)

    bd = breakdown(p)
    fig = go.Figure()
    fig.add_bar(y=bd["Critère"], x=bd["Maximum"], orientation="h", marker_color="#e8f1e6",
                hoverinfo="skip", showlegend=False)
    fig.add_bar(y=bd["Critère"], x=bd["Contribution"], orientation="h", marker_color="#1e8a4c",
                text=[f"{c:.0f} / {m:.0f}" for c, m in zip(bd["Contribution"], bd["Maximum"])],
                textposition="outside", showlegend=False,
                hovertemplate="%{y} : %{x:.1f} points<extra></extra>")
    fig.update_layout(barmode="overlay", height=230, margin=dict(l=0, r=40, t=30, b=0),
                      title=dict(text="D'où viennent ses points", font=dict(size=14)),
                      xaxis=dict(range=[0, 70], visible=False), yaxis=dict(autorange="reversed"),
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    with st.expander("Comment est calculé le Score Vert ?"):
        st.markdown("""
**Score Vert = 60 % éco-score + 20 % huile de palme + 10 % bio + 10 % NOVA**

| Critère | Points |
|---|---|
| Éco-score | A+ 100 · A 85 · B 70 · C 50 · D 30 · E 15 · F 0 |
| Huile de palme | sans 100 · inconnu 50 · à vérifier 25 · avec 0 |
| Bio | oui 100 · non 0 |
| NOVA | 1 → 100 · 2 → 67 · 3 → 33 · 4 → 0 · inconnu → 50 |

Une information inconnue vaut la moitié des points : on ne récompense ni ne punit l'absence de donnée.""")

# ----------------------------------------------------------------------------- alternatives
with right:
    st.markdown("<div class='sv-section'>Tes 3 alternatives plus vertes</div>", unsafe_allow_html=True)
    if alts.empty:
        st.success("🏆 Bravo : aucun produit du même rayon n'est plus vert avec un Nutri-Score au moins aussi "
                   "bon. Ton choix est déjà parmi les meilleurs !")
    else:
        st.markdown(f"<div class='sv-muted'>Recherche : {scope} · Nutri-Score {p['nutriscore_grade'].upper()} "
                    f"ou mieux{' · sans palme' if palm_free else ''}{' · bio' if organic else ''}"
                    f"{' · vegan' if vegan else ''}</div>", unsafe_allow_html=True)
        best = alts.iloc[0]
        lvl_txt, _ = ui.gain_level(best["gain"])
        st.markdown(f"""
<div class="sv-swap">
  <div class="sv-swap-col">{ui.score_ring(p['green_score'], 96, label=False)}<div>{ui.esc(p['product_name'])}</div></div>
  <div class="sv-swap-arrow">➜</div>
  <div class="sv-swap-col">{ui.score_ring(best['green_score'], 96, label=False)}<div>{ui.esc(best['product_name'])}</div></div>
</div>
<div class="sv-muted" style="text-align:center;margin:-6px 0 14px">Meilleur échange : <b>+{best['gain']:.0f} points</b>
 · {lvl_txt}{" · produit au score excellent ✅" if best['green_score'] >= 75 else ('' if best['gain'] >= ui.GOAL else f" (à partir de +{ui.GOAL}, tu passes à un produit au score excellent)")}</div>""",
            unsafe_allow_html=True)
        for i, (_, a) in enumerate(alts.iterrows(), 1):
            st.markdown(ui.product_card(a, gain=a["gain"], rank=i), unsafe_allow_html=True)
            if st.button(f"Je prends celui-ci (+{a['gain']:.0f} pts)", key=f"take_{a['code']}",
                         icon="🔄", width="stretch"):
                auth.save_swap(user["username"], p["code"], p["product_name"], a["code"], a["product_name"], a["gain"])
                st.toast(f"Ajouté à ton panier vert : +{a['gain']:.0f} points 🌱")
                st.balloons()

ui.footer()
