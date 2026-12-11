"""
app.py — point d'entrée de l'appli Streamlit « EcoBite » (Chaque bouchée compte).

Lancer :  streamlit run app.py

Rôle : configurer la page, charger le design, et décider quelles pages montrer :
  - pas connecté  -> seulement la page de connexion ;
  - connecté      -> le menu complet (accueil, catalogue, échanger, scanner, assistant, panier).
"""
import os
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import auth  # noqa: E402
import ui    # noqa: E402

st.set_page_config(page_title="EcoBite · Chaque bouchée compte", page_icon=str(ROOT / "assets" / "favicon.png"), layout="wide",
                   initial_sidebar_state="expanded")

# Clés d'IA (optionnelles) : .streamlit/secrets.toml en local, ou les secrets de Streamlit Cloud.
# GROQ_API_KEY et GEMINI_API_KEY sont gratuites ; sans clé, l'assistant répond quand même.
try:
    for name in ("GROQ_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "GROQ_MODEL", "GEMINI_MODEL"):
        if name in st.secrets:
            os.environ.setdefault(name, str(st.secrets[name]))
except Exception:  # pas de fichier de secrets
    pass

ui.inject_css()
st.logo(str(ROOT / "assets" / "logo.svg"), icon_image=str(ROOT / "assets" / "logo_icon.svg"), size="large")
auth.ensure_demo_user()


@st.cache_resource(ttl=86400)
def _daily_purge() -> int:
    """RGPD, durée de conservation : comptes sans connexion depuis 12 mois supprimés (une fois par jour)."""
    return auth.purge_inactive()


_daily_purge()
privacy = st.Page("pages/7_confidentialite.py", title="Confidentialité", icon="🔒", url_path="confidentialite")

if "user" not in st.session_state:
    nav = st.navigation([st.Page("pages/0_connexion.py", title="Connexion", icon="🔐"), privacy], position="hidden")
else:
    nav = st.navigation({
        "Mes courses": [
            st.Page("pages/1_accueil.py", title="Accueil", icon="🏠", default=True),
            st.Page("pages/1b_catalogue.py", title="Catalogue", icon="🛍️"),
            st.Page("pages/2_echanger.py", title="Échanger mon produit", icon="🔄"),
            st.Page("pages/3_scanner.py", title="Scanner une photo", icon="📷"),
            st.Page("pages/4_assistant.py", title="Assistant", icon="💬"),
            st.Page("pages/5_panier.py", title="Mon panier vert", icon="🛒"),
        ],
        "Mon compte": [
            st.Page("pages/6_mon_compte.py", title="Mon compte & mes données", icon="🔐"),
            privacy,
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
