"""Mon compte & mes données : exercer ses droits RGPD directement dans l'appli
(accès, portabilité, rectification, limitation, effacement)."""
import json

import pandas as pd
import streamlit as st

import auth
import ui

if "user" not in st.session_state:          # compte supprimé ou session expirée
    st.success("Ton compte et toutes tes données ont été supprimés définitivement.")
    st.page_link("pages/0_connexion.py", label="Retour à l'accueil", icon="🏠")
    st.stop()
user = st.session_state.user
is_demo = user["username"] == auth.DEMO_USER[0]

ui.hero("Mon compte & mes données",
        "Tes données t'appartiennent : consulte-les, télécharge-les, corrige-les ou supprime-les.", "🔐")

if is_demo:
    st.info("Tu utilises le **compte de démonstration partagé** : il ne peut pas être modifié ni supprimé, "
            "et son panier est vidé à chaque connexion. Crée ton propre compte pour garder tes échanges.")

profile = auth.get_profile(user["username"]) or {}
swaps = auth.list_swaps(user["username"])

# ----------------------------------------------------------------------------- accès
st.markdown("<div class='sv-section'>👁️ Ce qu'EcoBite garde sur toi</div>", unsafe_allow_html=True)
labels = {"identifiant": "Identifiant", "prenom": "Prénom", "compte_cree_le": "Compte créé le",
          "consentement_le": "Politique acceptée le", "version_politique": "Version de la politique",
          "derniere_connexion": "Dernière connexion"}
st.dataframe(pd.DataFrame([{"Donnée": labels[k], "Valeur": (str(v).replace("T", " à ") if v else "—")}
                           for k, v in profile.items()]), hide_index=True, width="stretch")
st.caption(f"+ {len(swaps)} échange(s) dans ton panier · ton mot de passe n'est conservé que sous forme hachée "
           "(illisible, même pour nous) · tes photos et tes questions à l'assistant ne sont jamais enregistrées.")

# ----------------------------------------------------------------------------- portabilité
st.download_button("⬇️ Télécharger toutes mes données (JSON)",
                   data=json.dumps(auth.export_user_data(user["username"]), ensure_ascii=False, indent=2),
                   file_name=f"ecobite_mes_donnees_{user['username']}.json", mime="application/json")

if not is_demo:
    # ------------------------------------------------------------------------- rectification
    st.markdown("<div class='sv-section'>✏️ Corriger mes informations</div>", unsafe_allow_html=True)
    c1, c2 = st.columns(2, gap="large")
    with c1:
        with st.form("rename"):
            new_name = st.text_input("Prénom (facultatif)", value=profile.get("prenom") or "", max_chars=40)
            if st.form_submit_button("Enregistrer"):
                auth.update_display_name(user["username"], new_name)
                st.session_state.user["name"] = new_name.strip() or user["username"]
                st.success("Prénom mis à jour.")
    with c2:
        with st.form("password"):
            old = st.text_input("Mot de passe actuel", type="password")
            new1 = st.text_input("Nouveau mot de passe (8 caractères minimum)", type="password")
            new2 = st.text_input("Confirmer le nouveau mot de passe", type="password")
            if st.form_submit_button("Changer le mot de passe"):
                if new1 != new2:
                    st.error("Les deux nouveaux mots de passe ne sont pas identiques.")
                else:
                    ok, msg = auth.change_password(user["username"], old, new1)
                    (st.success if ok else st.error)(msg)

    # ------------------------------------------------------------------------- limitation / effacement
    st.markdown("<div class='sv-section'>🗑️ Supprimer</div>", unsafe_allow_html=True)
    d1, d2 = st.columns(2, gap="large")
    with d1:
        st.markdown("**Vider mon panier** : supprime tous tes échanges, le compte reste.")
        if st.button("Vider mon panier", disabled=not swaps):
            auth.clear_swaps(user["username"])
            st.toast("Panier vidé.")
            st.rerun()
    with d2:
        st.markdown("**Supprimer mon compte** : ton compte et tout ton historique sont effacés "
                    "**définitivement et immédiatement**.")
        with st.form("delete"):
            confirm = st.text_input(f"Pour confirmer, écris ton identifiant « {user['username']} »")
            if st.form_submit_button("Supprimer définitivement mon compte", type="primary"):
                if confirm.strip().lower() == user["username"]:
                    auth.delete_account(user["username"])
                    for key in list(st.session_state.keys()):
                        del st.session_state[key]
                    st.session_state.account_deleted = True
                    st.rerun()
                else:
                    st.error("L'identifiant ne correspond pas : rien n'a été supprimé.")

st.markdown("<div class='sv-section'>📜 Mes droits</div>", unsafe_allow_html=True)
st.markdown(f"Accès, rectification, effacement, portabilité, limitation, opposition, retrait du consentement : "
            f"tout est expliqué dans la politique de confidentialité. Contact : **{ui.privacy_contact()}**. "
            "Réclamation possible auprès de la [CNIL](https://www.cnil.fr/fr/plaintes).")
st.page_link("pages/7_confidentialite.py", label="Lire la politique de confidentialité", icon="🔒")

ui.footer()
