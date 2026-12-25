import streamlit as st

from backend import create_conversation, list_conversations, load_conversation, stream_response


st.set_page_config(
    page_title="LangGraph Chat",
    page_icon="💬",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(ellipse at 8% 0%, rgba(216, 184, 132, .24), transparent 38%),
            radial-gradient(ellipse at 94% 12%, rgba(245, 224, 187, .38), transparent 34%),
            #f3eadb;
        color: #1f2421;
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] { max-width: 860px; padding-top: 2rem; }
    [data-testid="stAppViewContainer"] { color: #1f2421; }
    .hero {
        padding: 1.65rem 1.8rem;
        margin-bottom: 1.35rem;
        border: 1px solid rgba(115, 86, 48, .18);
        border-radius: 23px;
        background: rgba(255, 252, 245, .58);
        backdrop-filter: blur(18px);
        box-shadow: 0 12px 32px rgba(90, 67, 38, .08);
    }
    .hero h1 { margin: 0 0 .35rem 0; color: #1f2421; font-size: 2rem; }
    .hero p { margin: 0; color: #4f5752; }
    [data-testid="stChatMessage"] {
        border: 1px solid rgba(115, 86, 48, .15);
        border-radius: 19px;
        padding: .8rem 1rem;
        background: rgba(255, 252, 246, .58);
        backdrop-filter: blur(12px);
        box-shadow: 0 6px 18px rgba(90, 67, 38, .05);
        color: #1f2421;
    }
    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] {
        color: #1f2421;
    }
    [data-testid="stChatMessage"] [data-testid="stCaptionContainer"] {
        color: #4f5752;
    }
    [data-testid="stBottom"],
    [data-testid="stBottom"] > div {
        background: #f3eadb !important;
    }
    [data-testid="stChatInput"],
    [data-testid="stBottom"] [data-testid="stChatInput"] {
        border: 1px solid rgba(115, 86, 48, .22);
        border-radius: 999px;
        background: #ffffff !important;
        color: #1f2421 !important;
    }
    [data-testid="stChatInput"] textarea {
        background: transparent !important;
        color: #1f2421 !important;
    }
    [data-testid="stChatInput"] textarea::placeholder {
        color: #4f5752 !important;
        opacity: 1;
    }
    section[data-testid="stSidebar"] {
        background: rgba(255, 250, 240, .66);
        backdrop-filter: blur(18px);
        border-right: 1px solid rgba(115, 86, 48, .14);
    }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: #1f2421;
    }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
    section[data-testid="stSidebar"] .stCaption {
        color: #4f5752 !important;
    }
    section[data-testid="stSidebar"] .stButton button {
        text-align: left;
        border-radius: 13px;
        border-color: rgba(115, 86, 48, .16);
        background: rgba(255, 255, 255, .45);
        color: #1f2421;
    }
    section[data-testid="stSidebar"] .stButton button:hover {
        border-color: rgba(156, 112, 55, .45);
        background: rgba(255, 255, 255, .78);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def refresh_conversation_list() -> list[dict[str, str]]:
    conversations = list_conversations()
    st.session_state.chat_threads = conversations
    return conversations


def reset_chat() -> None:
    thread_id = create_conversation()
    st.session_state.thread_id = thread_id
    st.session_state.loaded_thread_id = thread_id
    st.session_state.message_history = []
    st.query_params["thread_id"] = thread_id
    refresh_conversation_list()


conversations = refresh_conversation_list()
known_thread_ids = {item["thread_id"] for item in conversations}
query_thread_id = st.query_params.get("thread_id")

if "thread_id" not in st.session_state or st.session_state.thread_id not in known_thread_ids:
    if query_thread_id in known_thread_ids:
        st.session_state.thread_id = query_thread_id
    else:
        st.session_state.thread_id = create_conversation()
        st.query_params["thread_id"] = st.session_state.thread_id

if st.session_state.get("loaded_thread_id") != st.session_state.thread_id:
    st.session_state.message_history = load_conversation(st.session_state.thread_id)
    st.session_state.loaded_thread_id = st.session_state.thread_id

if "message_history" not in st.session_state:
    st.session_state.message_history = []


with st.sidebar:
    st.title("LangGraph Chatbot")
    st.caption("A calm corner for thoughtful conversations.")

    if st.button("＋  New chat", use_container_width=True, type="primary"):
        reset_chat()
        st.rerun()

    st.divider()
    st.subheader("My conversations")
    conversations = refresh_conversation_list()
    for conversation in conversations:
        thread_id = conversation["thread_id"]
        title = conversation["title"]
        is_current = thread_id == st.session_state.thread_id
        button_label = f"●  {title}" if is_current else title
        if st.button(
            button_label,
            key=f"conversation_{thread_id}",
            use_container_width=True,
            type="secondary",
        ):
            st.session_state.thread_id = thread_id
            st.session_state.loaded_thread_id = thread_id
            st.session_state.message_history = load_conversation(thread_id)
            st.query_params["thread_id"] = thread_id
            st.rerun()


if not st.session_state.message_history:
    st.markdown(
        """
        <div class="hero">
            <h1>Good conversations, remembered.</h1>
            <p>Your chats are saved locally. Pick one from the sidebar to continue.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

for message in st.session_state.message_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

user_input = st.chat_input("Write a message…")
if user_input:
    st.session_state.message_history.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        ai_message = st.write_stream(
            stream_response(user_input, st.session_state.thread_id)
        )

    st.session_state.message_history.append(
        {"role": "assistant", "content": ai_message}
    )
    refresh_conversation_list()
    st.rerun()