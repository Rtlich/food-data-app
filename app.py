"""
app.py — point d'entrée de l'appli Streamlit « Score Vert ».

Lancer :  streamlit run app.py

Rôle : configurer la page, charger le design, et décider quelles pages montrer :
  - pas connecté  -> seulement la page de connexion ;
  - connecté      -> le menu complet (accueil, échanger, scanner, assistant, panier, données).
"""
import os
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import auth  # noqa: E402
import ui    # noqa: E402

st.set_page_config(page_title="Score Vert", page_icon="🌱", layout="wide",
                   initial_sidebar_state="expanded")

# Clé Claude (optionnelle) : dans .streamlit/secrets.toml en local ou les secrets de Streamlit Cloud.
try:
    if "ANTHROPIC_API_KEY" in st.secrets:
        os.environ.setdefault("ANTHROPIC_API_KEY", st.secrets["ANTHROPIC_API_KEY"])
except Exception:  # pas de fichier de secrets : l'assistant marche sans Claude
    pass

ui.inject_css()
auth.ensure_demo_user()

if "user" not in st.session_state:
    nav = st.navigation([st.Page("pages/0_connexion.py", title="Connexion", icon="🔐")], position="hidden")
else:
    nav = st.navigation({
        "Mes courses": [
            st.Page("pages/1_accueil.py", title="Accueil", icon="🏠", default=True),
            st.Page("pages/2_echanger.py", title="Échanger mon produit", icon="🔄"),
            st.Page("pages/3_scanner.py", title="Scanner une photo", icon="📷"),
            st.Page("pages/4_assistant.py", title="Assistant", icon="💬"),
            st.Page("pages/5_panier.py", title="Mon panier vert", icon="🛒"),
        ],
        "Pour le jury": [
            st.Page("pages/6_donnees.py", title="Données & preuve", icon="🧹"),
        ],
    })
    with st.sidebar:
        st.markdown(f"### 👋 {st.session_state.user['name']}")
        st.caption(f"Connectée en tant que **{st.session_state.user['username']}**")
        if st.button("Se déconnecter", icon="🚪", width="stretch"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
        st.divider()
        st.caption("Contains data from Open Food Facts, available under the Open Database License.")

nav.run()
