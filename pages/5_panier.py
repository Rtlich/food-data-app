"""Mon panier vert : les échanges de Léa et les points gagnés pour la planète."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import auth
import ui

df = ui.load_products()
user = st.session_state.user
swaps = auth.list_swaps(user["username"])

ui.hero("Mon panier vert", "Chaque échange fait gagner des points de Score Vert à ton panier.", "🛒")

if not swaps:
    st.info("Ton panier est vide pour l'instant. Va sur « Échanger mon produit » et choisis une alternative !")
    st.page_link("pages/2_echanger.py", label="Échanger mon premier produit", icon="🔄")
    ui.footer()
    st.stop()

s = pd.DataFrame(swaps)
scores = df.set_index("code")["green_score"]
s["avant"] = s["from_code"].map(scores)
s["apres"] = s["to_code"].map(scores)

c1, c2, c3 = st.columns(3)
c1.markdown(ui.kpi(str(len(s)), "échanges réalisés", "🔄"), unsafe_allow_html=True)
c2.markdown(ui.kpi(f"+{s['gain'].sum():.0f}", "points de Score Vert gagnés", "🏆"), unsafe_allow_html=True)
c3.markdown(ui.kpi(f"{s['avant'].mean():.0f} → {s['apres'].mean():.0f}", "Score Vert moyen avant → après", "🌱"),
            unsafe_allow_html=True)

total = s["gain"].sum()
goal_pct = min(total / ui.GOAL, 1) * 100
if total >= ui.GOAL:
    goal_msg = (f"🏆 <b>Objectif atteint : +{total:.0f} points !</b> Ton panier est passé à des produits au "
                f"score excellent. Prochain palier : +{(int(total // ui.GOAL) + 1) * ui.GOAL} points.")
else:
    goal_msg = (f"Encore <b>+{ui.GOAL - total:.0f} points</b> pour atteindre l'objectif de +{ui.GOAL} : "
                "à ce niveau, tes échanges t'amènent vers des produits au score excellent.")
st.markdown(f"""
<div class="sv-goal">
  <div class="sv-explain-title">🎯 Objectif +{ui.GOAL} points</div>
  <div class="sv-goal-bar"><div class="sv-goal-fill {'done' if total >= ui.GOAL else ''}" style="width:{goal_pct:.0f}%"></div></div>
  <div class="sv-muted">{goal_msg}</div>
</div>""", unsafe_allow_html=True)
with st.expander("Que valent les points ?"):
    st.markdown(ui.points_explainer(), unsafe_allow_html=True)

st.markdown("<div class='sv-section'>Avant / après, échange par échange</div>", unsafe_allow_html=True)
labels = [f"{a[:28]} → {b[:28]}" for a, b in zip(s["from_name"], s["to_name"])]
fig = go.Figure()
for (_, r), lab in zip(s.iterrows(), labels):
    fig.add_trace(go.Scatter(x=[r["avant"], r["apres"]], y=[lab, lab], mode="lines",
                             line=dict(color="#c9dcc4", width=4), showlegend=False, hoverinfo="skip"))
fig.add_trace(go.Scatter(x=s["avant"], y=labels, mode="markers", name="avant",
                         marker=dict(size=14, color="#f2a600", line=dict(color="white", width=2)),
                         hovertemplate="avant : %{x:.0f}<extra></extra>"))
fig.add_trace(go.Scatter(x=s["apres"], y=labels, mode="markers+text", name="après",
                         text=[f"+{g:.0f}" for g in s["gain"]], textposition="middle right",
                         marker=dict(size=14, color="#1e8a4c", line=dict(color="white", width=2)),
                         hovertemplate="après : %{x:.0f}<extra></extra>"))
fig.update_layout(height=max(220, 60 * len(s) + 80), margin=dict(l=0, r=30, t=10, b=30),
                  xaxis=dict(range=[0, 108], title="Score Vert", gridcolor="#e7e7e7"),
                  yaxis=dict(autorange="reversed"), legend=dict(orientation="h", y=1.08),
                  plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

st.markdown("<div class='sv-section'>Mes échanges</div>", unsafe_allow_html=True)
for r in s.itertuples():
    a, b, c = st.columns([5, 1, 1])
    a.markdown(f"**{ui.esc(r.from_name)}** ➜ **{ui.esc(r.to_name)}**  \n"
               f"<span class='sv-muted'>{r.created_at.replace('T', ' à ')}</span>", unsafe_allow_html=True)
    b.markdown(f"<div class='sv-gain' style='position:static;display:inline-block'>+{r.gain:.0f}</div>",
               unsafe_allow_html=True)
    if c.button("Retirer", key=f"del_{r.id}", icon="🗑️"):
        auth.delete_swap(user["username"], r.id)
        st.rerun()

ui.footer()
