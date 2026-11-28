# Sources panel added by William; AI used as a tutor (skeleton of show_sources).

import streamlit as st
from answer import call_llm, model_name


def show_sources(sources):
    """Shows the tools called by MINO and what they returned."""
    if not sources:
        return
    with st.expander("Sources"):
        for source in sources:
            st.markdown(f"**{source['tool']}** {source['arguments']}")
            st.text(source["output"])


st.set_page_config(page_title="MINO", page_icon="🤖")
st.title("MINO")
st.caption("Assistant UNIGE pour le règlement d'études et le calendrier académique")
st.caption(f"Modèle : {model_name} via Ollama · Outils : calendrier, règlement, progression")

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("Options")
    if st.button("Nouvelle conversation"):
        st.session_state.messages = []
        st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        show_sources(msg.get("sources"))

prompt = st.chat_input("Pose ta question sur le règlement ou le calendrier...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("MINO réfléchit..."):
            answer, sources = call_llm(st.session_state.messages)
        st.markdown(answer)
        show_sources(sources)
    st.session_state.messages.append({"role": "assistant", "content": answer, "sources": sources})