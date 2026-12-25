from uuid import uuid4

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage

from backend import chatbot


st.set_page_config(
    page_title="LangGraph Chat",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(ellipse at 12% 0%, rgba(201, 168, 117, .25), transparent 38%),
            radial-gradient(ellipse at 92% 10%, rgba(244, 223, 188, .48), transparent 34%),
            #f3eadb;
        color: #1f2421;
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] {
        max-width: 1050px;
        padding: 2rem clamp(1rem, 4vw, 3rem) 4rem;
    }
    [data-testid="stAppViewContainer"] { color: #1f2421; }
    .hero {
        margin: 0 auto 1.5rem;
        padding: clamp(1.25rem, 4vw, 2rem);
        border: 1px solid rgba(115, 86, 48, .18);
        border-radius: 25px;
        background: rgba(255, 252, 245, .58);
        backdrop-filter: blur(18px);
        box-shadow: 0 14px 36px rgba(90, 67, 38, .08);
    }
    .hero h1 {
        margin: 0 0 .4rem;
        color: #1f2421;
        font-size: clamp(1.65rem, 4vw, 2.25rem);
        letter-spacing: -.03em;
    }
    .hero p { margin: 0; color: #4f5752; }
    [data-testid="stChatMessage"] {
        border: 1px solid rgba(115, 86, 48, .15);
        border-radius: 20px;
        padding: .8rem 1rem;
        background: rgba(255, 252, 246, .62);
        backdrop-filter: blur(12px);
        box-shadow: 0 7px 20px rgba(90, 67, 38, .05);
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
        border: 1px solid rgba(115, 86, 48, .24);
        border-radius: 999px;
        background: #ffffff !important;
        color: #1f2421 !important;
    }
    [data-testid="stChatInput"] textarea {
        color: #1f2421 !important;
        background: transparent !important;
    }
    [data-testid="stChatInput"] textarea::placeholder {
        color: #4f5752 !important;
        opacity: 1;
    }
    section[data-testid="stSidebar"] {
        background: rgba(255, 250, 240, .72);
        backdrop-filter: blur(18px);
        border-right: 1px solid rgba(115, 86, 48, .15);
    }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: #1f2421;
    }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
    section[data-testid="stSidebar"] .stCaption {
        color: #4f5752 !important;
    }
    section[data-testid="stSidebar"] .stButton button {
        width: 100%;
        overflow: hidden;
        text-align: left;
        text-overflow: ellipsis;
        white-space: nowrap;
        border-radius: 13px;
        border-color: rgba(115, 86, 48, .16);
        background: rgba(255, 255, 255, .48);
        color: #1f2421;
    }
    section[data-testid="stSidebar"] .stButton button:hover {
        border-color: rgba(156, 112, 55, .45);
        background: rgba(255, 255, 255, .82);
    }
    @media (max-width: 700px) {
        [data-testid="stMainBlockContainer"] {
            padding: 1rem .75rem 3rem;
        }
        .hero { border-radius: 18px; }
        [data-testid="stChatMessage"] { padding: .65rem .75rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def generate_thread_id() -> str:
    return str(uuid4())


def add_thread(thread_id: str) -> None:
    if thread_id not in st.session_state.chat_threads:
        st.session_state.chat_threads.append(thread_id)
    st.session_state.thread_titles.setdefault(thread_id, "New conversation")


def reset_chat() -> None:
    thread_id = generate_thread_id()
    st.session_state.thread_id = thread_id
    st.session_state.message_history = []
    add_thread(thread_id)


def load_conversation(thread_id: str) -> list[dict[str, str]]:
    state = chatbot.get_state({"configurable": {"thread_id": thread_id}})
    messages = state.values.get("messages", [])
    history = []

    for message in messages:
        if isinstance(message, HumanMessage):
            role = "user"
        elif isinstance(message, AIMessage):
            role = "assistant"
        else:
            continue

        content = message.content
        if isinstance(content, list):
            content = "".join(
                block["text"]
                for block in content
                if isinstance(block, dict) and isinstance(block.get("text"), str)
            )
        history.append({"role": role, "content": str(content)})

    return history


def stream_chat(user_message: str, thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    for message_chunk, metadata in chatbot.stream(
        {"messages": [HumanMessage(content=user_message)]},
        config=config,
        stream_mode="messages",
    ):
        content = message_chunk.content
        if isinstance(content, str):
            if content:
                yield content
        elif isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and isinstance(block.get("text"), str):
                    yield block["text"]


def name_thread(thread_id: str, first_message: str) -> None:
    if st.session_state.thread_titles.get(thread_id) == "New conversation":
        title = " ".join(first_message.split())
        if len(title) > 36:
            title = title[:33].rstrip() + "..."
        st.session_state.thread_titles[thread_id] = title or "New conversation"


if "message_history" not in st.session_state:
    st.session_state.message_history = []
if "chat_threads" not in st.session_state:
    st.session_state.chat_threads = []
if "thread_titles" not in st.session_state:
    st.session_state.thread_titles = {}
if "thread_id" not in st.session_state:
    st.session_state.thread_id = generate_thread_id()
add_thread(st.session_state.thread_id)

with st.sidebar:
    st.title("LangGraph Chatbot")
    st.caption("Your conversations, all in one place.")

    if st.button("＋  New chat", use_container_width=True, type="primary"):
        reset_chat()
        st.rerun()

    st.divider()
    st.subheader("My conversations")
    for thread_id in reversed(st.session_state.chat_threads):
        title = st.session_state.thread_titles.get(thread_id, "New conversation")
        is_current = thread_id == st.session_state.thread_id
        label = f"●  {title}" if is_current else title
        if st.button(
            label,
            key=f"thread_{thread_id}",
            use_container_width=True,
            type="secondary",
        ):
            st.session_state.thread_id = thread_id
            st.session_state.message_history = load_conversation(thread_id)
            st.rerun()

    st.divider()
    st.caption("Chats are held in memory and reset when the app restarts.")

if not st.session_state.message_history:
    st.markdown(
        """
        <div class="hero">
            <h1>A little space to think.</h1>
            <p>Start a new chat or choose one from your recent conversations.</p>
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
        ai_message = st.write_stream(
            stream_chat(user_input, st.session_state.thread_id)
        )

    st.session_state.message_history.append(
        {"role": "assistant", "content": ai_message}
    )
    name_thread(st.session_state.thread_id, user_input)
    st.rerun()
