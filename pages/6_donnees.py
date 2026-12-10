"""Données & preuve (pour le jury) : d'où viennent les données, ce qu'on a nettoyé, et la preuve que ça marche."""
import pandas as pd
import plotly.express as px
import streamlit as st

import ui
from config import EVAL_FILE
from evaluation import summarize

df = ui.load_products()
CAT_COLORS = {"Biscuits": "#257de0", "Céréales": "#f47230", "Chocolats": "#00b894"}

ui.hero("Données & preuve", "Ce que fait l'appli, sur quelles données, et la preuve en chiffres.", "🧹")

# ----------------------------------------------------------------------------- 1. Données
st.markdown("<div class='sv-section'>1. Les données</div>", unsafe_allow_html=True)
st.markdown("""
- **Source** : 3 fichiers Open Food Facts (décembre 2026) : biscuits, céréales, chocolats (108 932 produits).
- **Nettoyage** : `notebooks/Food_Data_Nettoyage.ipynb` (valeurs impossibles invalidées, palme en règles
  prioritaires, cohérences signalées, encodage), puis `src/prepare_app_data.py` pour l'appli.
- **Gardés** : vendus en France, éco-score et Nutri-Score valides, non obsolètes.
""")
log = ui.load_prep_log()
removed = log.pivot_table(index=["regle", "description"], columns="categorie", values="lignes_retirees").reset_index()
c1, c2 = st.columns([1.4, 1])
with c1:
    st.markdown("**Nettoyage complémentaire avant l'appli**")
    st.dataframe(removed, hide_index=True, width="stretch")
with c2:
    counts = df["category_label"].value_counts().rename_axis("Rayon").reset_index(name="Produits")
    fig = px.bar(counts, x="Rayon", y="Produits", color="Rayon", color_discrete_map=CAT_COLORS, text="Produits")
    fig.update_layout(height=260, showlegend=False, margin=dict(l=0, r=0, t=30, b=0),
                      title="Produits dans l'appli", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    fig.update_traces(marker_line_width=0)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

# ----------------------------------------------------------------------------- 2. Logique
st.markdown("<div class='sv-section'>2. La logique : le Score Vert</div>", unsafe_allow_html=True)
st.markdown("**Score Vert = 60 % éco-score + 20 % huile de palme + 10 % bio + 10 % NOVA**, "
            "puis 3 alternatives du même type, Nutri-Score égal ou meilleur, au meilleur Score Vert.")
fig = px.histogram(df, x="green_score", color="category_label", nbins=25, barmode="overlay",
                   color_discrete_map=CAT_COLORS, opacity=0.65,
                   labels={"green_score": "Score Vert", "category_label": "Rayon"})
fig.update_layout(height=300, margin=dict(l=0, r=0, t=30, b=0), title="Répartition du Score Vert par rayon",
                  yaxis_title="produits", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                  legend=dict(orientation="h", y=1.12))
st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

palm = pd.crosstab(df["category_label"], df["palm_oil"], normalize="index").mul(100).round(0)
st.markdown("**Huile de palme par rayon (%)** — « peut-être » = à vérifier d'après le notebook")
st.dataframe(palm, width="stretch")

# ----------------------------------------------------------------------------- 3. Preuve
st.markdown("<div class='sv-section'>3. La preuve que ça marche</div>", unsafe_allow_html=True)
if EVAL_FILE.exists():
    detail = pd.read_csv(EVAL_FILE, dtype={"code": str})
    s = summarize(detail)
    k = st.columns(4)
    k[0].markdown(ui.kpi(f"{s['au moins 1 alternative (%)']:.0f} %", "produits avec au moins 1 alternative", "✅"),
                  unsafe_allow_html=True)
    k[1].markdown(ui.kpi(f"+{s['gain moyen 1re alternative (points)']:.0f}", "points gagnés en moyenne", "📈"),
                  unsafe_allow_html=True)
    k[2].markdown(ui.kpi(f"{s['alternatives au Nutri-Score égal ou meilleur (%)']:.0f} %",
                         "Nutri-Score égal ou meilleur", "💚"), unsafe_allow_html=True)
    k[3].markdown(ui.kpi(f"{s['alternatives sans huile de palme (%)']:.0f} %", "alternatives sans palme", "🌴"),
                  unsafe_allow_html=True)
    st.caption(f"Test sur {s['produits testés']} produits tirés au hasard (100 par rayon) · "
               f"{s['alternatives du même type (%)']:.0f} % des alternatives sont du même type exact, "
               "les autres d'un type proche. Relancer : `python src/evaluation.py`.")
    with st.expander("Voir le détail des produits testés"):
        st.dataframe(detail, hide_index=True, width="stretch")
else:
    st.info("Lance `python src/evaluation.py` pour calculer la preuve.")

ui.footer()
