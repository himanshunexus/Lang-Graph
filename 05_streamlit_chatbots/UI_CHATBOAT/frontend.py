from uuid import uuid4

import streamlit as st

from backend import get_reply


st.set_page_config(
    page_title="Gemini Chat",
    page_icon="💬",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(ellipse at 10% 0%, rgba(92, 82, 255, .16), transparent 38%),
            radial-gradient(ellipse at 95% 15%, rgba(0, 190, 160, .10), transparent 32%),
            #0b1020;
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] { max-width: 860px; padding-top: 2rem; }
    .hero {
        padding: 1.6rem 1.8rem;
        margin-bottom: 1.4rem;
        border: 1px solid rgba(255,255,255,.10);
        border-radius: 22px;
        background: linear-gradient(135deg, rgba(91,83,255,.20), rgba(20,184,166,.10));
    }
    .hero h1 { margin: 0 0 .35rem 0; font-size: 2rem; }
    .hero p { margin: 0; color: #b8c2d8; }
    [data-testid="stChatMessage"] {
        border: 1px solid rgba(255,255,255,.07);
        border-radius: 18px;
        padding: .8rem 1rem;
        background: rgba(255,255,255,.035);
    }
    [data-testid="stChatInput"] {
        border: 1px solid rgba(255,255,255,.14);
        border-radius: 18px;
    }
    section[data-testid="stSidebar"] {
        border-right: 1px solid rgba(255,255,255,.08);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid4())
if "message_history" not in st.session_state:
    st.session_state.message_history = []

with st.sidebar:
    st.markdown("## 💬 Gemini Chat")
    st.caption("A private conversation, powered by Gemini and LangGraph.")
    if st.button("＋  New conversation", use_container_width=True):
        st.session_state.thread_id = str(uuid4())
        st.session_state.message_history = []
        st.rerun()
    st.divider()
    st.caption("Conversation memory is kept for this app session.")

st.markdown(
    """
    <div class="hero">
        <h1>Chat with Gemini</h1>
        <p>Ask a question, explore an idea, or just say hello.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

for message in st.session_state.message_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

user_input = st.chat_input("Write a message…")
if user_input:
    st.session_state.message_history.append(
        {"role": "user", "content": user_input}
    )
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            ai_message = get_reply(user_input, st.session_state.thread_id)
        st.markdown(ai_message)

    st.session_state.message_history.append(
        {"role": "assistant", "content": ai_message}
    )