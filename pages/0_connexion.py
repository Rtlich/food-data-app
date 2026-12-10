"""Page de connexion / création de compte (seule page visible avant connexion)."""
import streamlit as st

import auth
import ui

left, right = st.columns([1.1, 1], gap="large")

with left:
    st.markdown("""
<div class="sv-login-art">
  <div class="sv-leaves"><span>🍃</span><span>🌿</span><span>🍃</span><span>🌱</span></div>
  <div style="font-size:3rem" class="sv-hero-emoji">🌱</div>
  <h1>Score Vert</h1>
  <p>Au supermarché, échange ton paquet habituel contre un produit <b>du même type</b>,
  <b>aussi bon pour ta santé</b> et <b>meilleur pour la planète</b>, en quelques secondes.</p>
  <ul>
    <li>🔄 3 alternatives plus vertes pour chaque produit</li>
    <li>📷 Une photo du code-barres suffit</li>
    <li>💬 Un assistant qui répond à partir de 31 517 produits</li>
    <li>🛒 Ton panier vert et les points gagnés</li>
  </ul>
</div>""", unsafe_allow_html=True)

with right:
    st.markdown("## Bienvenue 👋")
    st.caption("Connecte-toi pour retrouver ton panier vert.")
    tab_login, tab_signup = st.tabs(["Se connecter", "Créer un compte"])

    with tab_login:
        with st.form("login"):
            username = st.text_input("Identifiant", placeholder="lea")
            password = st.text_input("Mot de passe", type="password")
            ok = st.form_submit_button("Se connecter", type="primary", width="stretch")
        if ok:
            name = auth.check_login(username, password)
            if name:
                st.session_state.user = {"username": username.strip().lower(), "name": name}
                st.rerun()
            else:
                st.error("Identifiant ou mot de passe incorrect.")

    with tab_signup:
        with st.form("signup"):
            display = st.text_input("Prénom", placeholder="Léa")
            new_user = st.text_input("Identifiant", placeholder="lea22")
            pwd1 = st.text_input("Mot de passe (8 caractères minimum)", type="password")
            pwd2 = st.text_input("Confirmer le mot de passe", type="password")
            created = st.form_submit_button("Créer mon compte", type="primary", width="stretch")
        if created:
            if pwd1 != pwd2:
                st.error("Les deux mots de passe ne sont pas identiques.")
            else:
                ok, msg = auth.create_user(new_user, display, pwd1)
                if ok:
                    st.session_state.user = {"username": new_user.strip().lower(), "name": display.strip() or new_user}
                    st.rerun()
                st.error(msg)

    st.divider()
    if st.button("✨ Essayer avec le compte de démo de Léa", width="stretch"):
        st.session_state.user = {"username": auth.DEMO_USER[0], "name": auth.DEMO_USER[1]}
        st.rerun()
    st.caption(f"Compte de démo : identifiant **{auth.DEMO_USER[0]}**, mot de passe **{auth.DEMO_USER[2]}**. "
               "Les mots de passe sont stockés hachés (PBKDF2-SHA256), jamais en clair.")

ui.footer()
