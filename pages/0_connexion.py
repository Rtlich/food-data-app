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

MAX_TRIES, LOCK_SECONDS = 5, 60


def login_locked() -> int:
    """Sécurité : après 5 échecs, connexion bloquée 60 s (limite les essais de mots de passe)."""
    import time
    until = st.session_state.get("login_lock_until", 0)
    return max(0, int(until - time.time()))


def start_session(username: str, name: str) -> None:
    if username == auth.DEMO_USER[0]:
        auth.clear_swaps(username)          # compte partagé : panier vidé à chaque connexion
    st.session_state.user = {"username": username, "name": name}
    st.session_state.pop("login_fails", None)
    st.rerun()


with right:
    if st.session_state.pop("account_deleted", False):
        st.success("Ton compte et toutes tes données ont été supprimés définitivement.")
    st.markdown("## Bienvenue 👋")
    st.caption("Connecte-toi pour retrouver ton panier vert.")
    tab_login, tab_signup = st.tabs(["Se connecter", "Créer un compte"])

    with tab_login:
        with st.form("login"):
            username = st.text_input("Identifiant", placeholder="lea")
            password = st.text_input("Mot de passe", type="password")
            ok = st.form_submit_button("Se connecter", type="primary", width="stretch")
        if ok:
            import time
            wait = login_locked()
            if wait:
                st.error(f"Trop d'essais : réessaie dans {wait} secondes.")
            else:
                name = auth.check_login(username, password)
                if name:
                    start_session(username.strip().lower(), name)
                else:
                    fails = st.session_state.get("login_fails", 0) + 1
                    st.session_state.login_fails = fails
                    if fails >= MAX_TRIES:
                        st.session_state.login_lock_until = time.time() + LOCK_SECONDS
                        st.session_state.login_fails = 0
                    st.error("Identifiant ou mot de passe incorrect.")

    with tab_signup:
        with st.form("signup"):
            display = st.text_input("Prénom", placeholder="ex. Léa")
            new_user = st.text_input("Identifiant (sans accent ni espace)", placeholder="ex. lea_2002")
            pwd1 = st.text_input("Mot de passe (8 caractères minimum)", type="password")
            pwd2 = st.text_input("Confirmer le mot de passe", type="password")
            consent = st.checkbox("J'ai lu et j'accepte la politique de confidentialité, et j'ai 15 ans ou plus.")
            st.caption("Un pseudonyme suffit, aucun e-mail n'est demandé. Le prénom est facultatif.")
            created = st.form_submit_button("Créer mon compte", type="primary", width="stretch")
        if created:
            if not new_user.strip():
                st.error("Écris un identifiant (le texte gris n'est qu'un exemple), par ex. lea_2002.")
            elif len(pwd1) < 8:
                st.error(f"Mot de passe trop court ({len(pwd1)} caractères) : il en faut au moins 8, "
                         "par ex. Lea2002!")
            elif pwd1 != pwd2:
                st.error("Les deux mots de passe ne sont pas identiques.")
            elif not consent:
                st.error("Coche la case pour accepter la politique de confidentialité.")
            else:
                ok, msg = auth.create_user(new_user, display, pwd1, consent=consent)
                if ok:
                    start_session(new_user.strip().lower(), display.strip() or new_user.strip().lower())
                st.error(msg)
        st.page_link("pages/7_confidentialite.py", label="Lire la politique de confidentialité", icon="🔒")

    st.divider()
    if st.button("✨ Essayer avec le compte de démo de Léa", width="stretch"):
        start_session(auth.DEMO_USER[0], auth.DEMO_USER[1])
    st.caption(f"Compte de démo **partagé** : identifiant **{auth.DEMO_USER[0]}**, mot de passe "
               f"**{auth.DEMO_USER[2]}** (n'y mets rien de personnel, son panier est vidé à chaque connexion). "
               "Les mots de passe sont stockés hachés (PBKDF2-SHA256), jamais en clair.")

ui.footer()
