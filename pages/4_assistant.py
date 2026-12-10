"""Assistant : Léa pose ses questions, les réponses viennent des données (et Claude les reformule)."""
import streamlit as st

import chatbot
import ui

df = ui.load_products()
index = ui.product_index()

ui.hero("Ton assistant Score Vert",
        "Pose une question sur un produit : toutes les réponses sont calculées à partir de nos données.", "💬")

if chatbot.llm_available():
    st.caption("✨ Réponses reformulées par Claude à partir des résultats calculés (aucun chiffre inventé).")
else:
    st.caption("Réponses calculées directement à partir des données. Ajoute une clé ANTHROPIC_API_KEY "
               "pour des réponses reformulées par Claude.")

st.session_state.setdefault("chat", [])
st.session_state.setdefault("chat_ctx", None)

SUGGESTIONS = ["C'est quoi le Score Vert ?", "Score vert des Prince de LU",
               "Quelles alternatives aux Prince de LU ?", "Quels sont les meilleurs biscuits sans huile de palme ?",
               "Est-ce que le muesli Bjorg contient du gluten ?", "Combien de céréales sont bio ?",
               "Compare Nutella biscuits et Petit Beurre LU", "C'est quoi NOVA ?"]


def ask(question: str) -> None:
    result = chatbot.answer(question, df, index, st.session_state.chat_ctx)
    result = chatbot.rephrase(question, result)
    st.session_state.chat_ctx = result["context_code"]
    st.session_state.chat.append({"role": "user", "text": question})
    st.session_state.chat.append({"role": "assistant", "text": result["text"],
                                  "products": result["products"][:3], "llm": result["llm"]})


def render(msg: dict) -> None:
    with st.chat_message(msg["role"], avatar="🧑‍🎓" if msg["role"] == "user" else "🌱"):
        st.markdown(msg["text"].replace("\n", "  \n"))   # garder les retours à la ligne
        if msg["role"] == "assistant":
            codes = [c for c in msg.get("products", []) if c in set(df["code"])]
            if codes:
                with st.expander(f"Voir {'le produit' if len(codes) == 1 else f'les {len(codes)} produits'}"):
                    for c in codes:
                        st.markdown(ui.product_card(df[df["code"] == c].iloc[0]), unsafe_allow_html=True)
            st.markdown(f"<div class='sv-llm-tag'>{'✨ reformulé par Claude' if msg.get('llm') else '🧮 calculé à partir des données'}</div>",
                        unsafe_allow_html=True)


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
