"""Assistant : Léa pose ses questions, les réponses viennent des données
(et une IA gratuite, Groq ou Gemini, les reformule si une clé est fournie)."""
import streamlit as st

import chatbot
import ui

df = ui.load_products()
index = ui.product_index()

ui.hero("Ton assistant Score Vert",
        "Pose une question sur un produit : toutes les réponses sont calculées à partir de nos données.", "💬")

st.session_state.setdefault("llm_key", "")
st.session_state.setdefault("llm_consent", False)
cfg = chatbot.llm_config(st.session_state.llm_key)
active = cfg is not None and st.session_state.llm_consent
status = (cfg["label"] + " activée" if active else cfg["label"] + " disponible (non activée)" if cfg
          else "non branchée (clé gratuite possible)")
with st.expander("✨ IA : " + status, expanded=False):
    st.markdown(
        "L'assistant calcule toujours ses réponses à partir des données. Une IA peut ensuite les "
        "**reformuler en phrases naturelles**, sans pouvoir ajouter de chiffre (garde-fou).\n\n"
        "Clé **gratuite**, sans carte bancaire :\n"
        "- **Groq** (Llama) : [console.groq.com/keys](https://console.groq.com/keys) → clé `gsk_…`\n"
        "- **Gemini** (Google) : [aistudio.google.com/apikey](https://aistudio.google.com/apikey) → clé `AIza…`")
    typed = st.text_input("Colle ta clé (gardée seulement pendant ta session)", type="password",
                          value=st.session_state.llm_key, placeholder="gsk_… ou AIza…")
    if typed != st.session_state.llm_key:
        if typed and not chatbot.detect_provider(typed):
            st.error("Clé non reconnue : elle doit commencer par gsk_ (Groq), AIza (Gemini) ou sk-ant- (Claude).")
        else:
            st.session_state.llm_key = typed
            st.rerun()
    if cfg:
        consent = st.checkbox(
            f"J'accepte que mes questions et les faits calculés soient envoyés à {cfg['label']} pour être "
            "reformulés (service externe, éventuellement hors UE ; ton identifiant n'est jamais envoyé).",
            value=st.session_state.llm_consent)
        if consent != st.session_state.llm_consent:
            st.session_state.llm_consent = consent
            st.rerun()
    if st.session_state.llm_key and st.button("Retirer ma clé"):
        st.session_state.llm_key, st.session_state.llm_consent = "", False
        st.rerun()
st.caption("🔒 N'écris pas d'informations personnelles ou de santé : l'assistant n'en a pas besoin. "
           "Tes questions ne sont pas enregistrées, elles disparaissent à la fin de ta visite.")

st.session_state.setdefault("chat", [])
st.session_state.setdefault("chat_ctx", None)

SUGGESTIONS = ["C'est quoi le Score Vert ?", "Score vert des Prince de LU",
               "Quelles alternatives aux Prince de LU ?", "Quels sont les meilleurs biscuits sans huile de palme ?",
               "Est-ce que le muesli Bjorg contient du gluten ?", "Combien de céréales sont bio ?",
               "Compare Nutella biscuits et Petit Beurre LU", "C'est quoi NOVA ?"]


def ask(question: str) -> None:
    result = chatbot.answer(question, df, index, st.session_state.chat_ctx)
    if st.session_state.llm_consent:        # RGPD : envoi à une IA externe seulement avec accord
        result = chatbot.rephrase(question, result, st.session_state.llm_key)
    st.session_state.chat_ctx = result["context_code"]
    st.session_state.chat.append({"role": "user", "text": question})
    st.session_state.chat.append({"role": "assistant", "text": result["text"],
                                  "products": result["products"][:3], "llm": result["llm"],
                                  "llm_error": result.get("llm_error")})


def render(msg: dict) -> None:
    with st.chat_message(msg["role"], avatar="🧑‍🎓" if msg["role"] == "user" else "🌱"):
        st.markdown(msg["text"].replace("\n", "  \n"))   # garder les retours à la ligne
        if msg["role"] == "assistant":
            codes = [c for c in msg.get("products", []) if c in set(df["code"])]
            if codes:
                with st.expander(f"Voir {'le produit' if len(codes) == 1 else f'les {len(codes)} produits'}"):
                    for c in codes:
                        st.markdown(ui.product_card(df[df["code"] == c].iloc[0]), unsafe_allow_html=True)
            tag = f"✨ reformulé par {msg['llm']}" if msg.get("llm") else "🧮 calculé à partir des données"
            if msg.get("llm_error"):
                tag += f" · ⚠️ {ui.esc(msg['llm_error'])}"
            st.markdown(f"<div class='sv-llm-tag'>{tag}</div>", unsafe_allow_html=True)


if not st.session_state.chat:
    with st.chat_message("assistant", avatar="🌱"):
        st.markdown(f"Salut {st.session_state.user['name']} ! Je connais **{ui.fmt_int(len(df))} biscuits, "
                    "céréales et chocolats** vendus en France. Demande-moi un Score Vert, une alternative, "
                    "les allergènes ou les ingrédients d'un produit. Quelques idées :")
    picked = st.pills("Suggestions", SUGGESTIONS, label_visibility="collapsed")
    if picked:
        ask(picked)
        st.rerun()

for m in st.session_state.chat:
    render(m)

if question := st.chat_input("Ta question… (ex. « le chocolat noir Lindt contient-il du lait ? »)"):
    with st.spinner("Je cherche dans les données…"):
        ask(question)
    st.rerun()

if st.session_state.chat and st.button("Nouvelle conversation", icon="🧹"):
    st.session_state.chat, st.session_state.chat_ctx = [], None
    st.rerun()

ui.footer()
