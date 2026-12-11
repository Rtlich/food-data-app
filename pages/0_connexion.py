"""Page de connexion / création de compte (seule page visible avant connexion)."""
import streamlit as st

import auth
import ui

n_products = ui.fmt_int(len(ui.load_products()))
left, right = st.columns([1.1, 1], gap="large")

with left:
    st.markdown(f"""
<div class="sv-login-art">
  <div class="sv-leaves"><span>🍃</span><span>🌿</span><span>🍃</span><span>🌱</span></div>
  <div class="sv-login-logo">{ui.logo_svg('white', 380)}</div>
  <p>Au supermarché, échange ton paquet habituel contre un produit <b>du même type</b>,
  <b>aussi bon pour ta santé</b> et <b>meilleur pour la planète</b>, en quelques secondes.</p>
  <ul>
    <li>🔄 3 alternatives plus vertes pour chaque produit</li>
    <li>📷 Une photo du code-barres ou du QR code suffit</li>
    <li>💬 Un assistant qui répond à partir de {n_products} produits</li>
    <li>🛒 Ton panier vert et les points gagnés</li>
  </ul>
</div>""", unsafe_allow_html=True)
    if ui.VIDEO.exists():
        st.markdown("#### 🎬 Découvre EcoBite en 1 minute")
        st.video(str(ui.VIDEO))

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
            display = st.text_input("Prénom", placeholder="ex. Léa")
            new_user = st.text_input("Identifiant (sans accent ni espace)", placeholder="ex. lea_2002")
            pwd1 = st.text_input("Mot de passe (8 caractères minimum)", type="password")
            pwd2 = st.text_input("Confirmer le mot de passe", type="password")
            created = st.form_submit_button("Créer mon compte", type="primary", width="stretch")
        if created:
            if not new_user.strip():
                st.error("Écris un identifiant (le texte gris n'est qu'un exemple), par ex. lea_2002.")
            elif len(pwd1) < 8:
                st.error(f"Mot de passe trop court ({len(pwd1)} caractères) : il en faut au moins 8, "
                         "par ex. Lea2002!")
            elif pwd1 != pwd2:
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
