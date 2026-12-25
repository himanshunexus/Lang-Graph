from uuid import uuid4

import httpx
import requests
import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage

from backend import chatbot, chat_with_status


st.set_page_config(
    page_title="Gemini Tools Chat",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(ellipse at 10% 0%, rgba(119, 205, 215, .28), transparent 38%),
            radial-gradient(ellipse at 95% 16%, rgba(178, 229, 224, .40), transparent 34%),
            #eaf7f8;
        color: #173338;
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] {
        max-width: 1000px;
        padding: 1.5rem clamp(1rem, 4vw, 3rem) 4rem;
    }
    .water-hero {
        padding: clamp(1.3rem, 4vw, 2rem);
        margin-bottom: 1.4rem;
        border: 1px solid rgba(47, 125, 137, .18);
        border-radius: 24px;
        background: rgba(255, 255, 255, .63);
        backdrop-filter: blur(16px);
        box-shadow: 0 12px 32px rgba(37, 103, 113, .09);
    }
    .water-hero h1 {
        margin: 0 0 .4rem;
        color: #173338;
        font-size: clamp(1.65rem, 4vw, 2.25rem);
    }
    .water-hero p { margin: 0; color: #48666b; }
    [data-testid="stChatMessage"] {
        border: 1px solid rgba(47, 125, 137, .16);
        border-radius: 19px;
        padding: .8rem 1rem;
        background: rgba(255, 255, 255, .68);
        backdrop-filter: blur(12px);
        box-shadow: 0 6px 18px rgba(37, 103, 113, .05);
        color: #173338;
    }
    [data-testid="stBottom"],
    [data-testid="stBottom"] > div {
        background: #eaf7f8 !important;
    }
    [data-testid="stChatInput"] {
        border: 1px solid rgba(47, 125, 137, .25);
        border-radius: 999px;
        background: #fff !important;
    }
    [data-testid="stChatInput"] textarea {
        color: #173338 !important;
        background: transparent !important;
    }
    [data-testid="stChatInput"] textarea::placeholder {
        color: #567378 !important;
        opacity: 1;
    }
    section[data-testid="stSidebar"] {
        background: rgba(245, 253, 253, .78);
        backdrop-filter: blur(16px);
        border-right: 1px solid rgba(47, 125, 137, .15);
    }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: #173338;
    }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #48666b !important;
    }
    section[data-testid="stSidebar"] .stButton button {
        width: 100%;
        overflow: hidden;
        text-align: left;
        text-overflow: ellipsis;
        white-space: nowrap;
        border-radius: 13px;
        border-color: rgba(47, 125, 137, .18);
        background: rgba(255, 255, 255, .72);
        color: #173338;
    }
    section[data-testid="stSidebar"] .stButton button:hover {
        border-color: rgba(23, 138, 154, .48);
        background: #fff;
    }
    @media (max-width: 700px) {
        [data-testid="stMainBlockContainer"] {
            padding: 1rem .75rem 3rem;
        }
        .water-hero { border-radius: 18px; }
        [data-testid="stChatMessage"] { padding: .65rem .75rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def new_thread() -> str:
    return str(uuid4())


def set_new_chat() -> None:
    thread_id = new_thread()
    st.session_state.thread_id = thread_id
    st.session_state.chat_threads.insert(0, thread_id)
    st.session_state.thread_titles[thread_id] = "New conversation"
    st.session_state.message_history = []


def restore_messages(thread_id: str) -> list[dict[str, str]]:
    snapshot = chatbot.get_state({"configurable": {"thread_id": thread_id}})
    restored = []
    for message in snapshot.values.get("messages", []):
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
        restored.append({"role": role, "content": str(content)})
    return restored


def name_thread(thread_id: str, message: str) -> None:
    if st.session_state.thread_titles.get(thread_id) == "New conversation":
        title = " ".join(message.split())
        if len(title) > 36:
            title = title[:33].rstrip() + "..."
        st.session_state.thread_titles[thread_id] = title or "New conversation"


if "thread_id" not in st.session_state:
    st.session_state.thread_id = new_thread()
if "chat_threads" not in st.session_state:
    st.session_state.chat_threads = [st.session_state.thread_id]
if "thread_titles" not in st.session_state:
    st.session_state.thread_titles = {st.session_state.thread_id: "New conversation"}
if "message_history" not in st.session_state:
    st.session_state.message_history = []

with st.sidebar:
    st.title("🌊 Gemini Tools Chat")
    st.caption("Search the web, check a quote, or calculate something.")
    if st.button("＋  New chat", use_container_width=True, type="primary"):
        set_new_chat()
        st.rerun()

    st.divider()
    st.subheader("Conversations")
    for thread_id in st.session_state.chat_threads:
        title = st.session_state.thread_titles.get(thread_id, "New conversation")
        label = f"●  {title}" if thread_id == st.session_state.thread_id else title
        if st.button(label, key=f"thread_{thread_id}", use_container_width=True):
            st.session_state.thread_id = thread_id
            st.session_state.message_history = restore_messages(thread_id)
            st.rerun()
    st.divider()
    st.caption("Conversation history is stored in memory until the backend restarts.")

if not st.session_state.message_history:
    st.markdown(
        """
        <div class="water-hero">
            <h1>What can I help you explore?</h1>
            <p>Ask a question, search the web, get a stock quote, or do a calculation.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

for item in st.session_state.message_history:
    with st.chat_message(item["role"]):
        st.markdown(item["content"])

user_input = st.chat_input("Message Gemini…")
if user_input:
    st.session_state.message_history.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        try:
            with st.spinner("Thinking and checking tools…"):
                answer, notices = chat_with_status(
                    user_input,
                    thread_id=st.session_state.thread_id,
                )
            st.markdown(answer)
            for notice in notices:
                st.warning(notice)
            st.session_state.message_history.append(
                {"role": "assistant", "content": answer}
            )
            name_thread(st.session_state.thread_id, user_input)
        except (httpx.TimeoutException, requests.Timeout):
            timeout_message = (
                "The request timed out while contacting Gemini or an external data "
                "source. Please try again."
            )
            st.error(timeout_message)
            st.session_state.message_history.append(
                {"role": "assistant", "content": timeout_message}
            )
        except requests.RequestException as error:
            network_message = f"A network request failed: {error}"
            st.error(network_message)
            st.session_state.message_history.append(
                {"role": "assistant", "content": network_message}
            )
        except ValueError as error:
            tool_message = f"Could not complete the request: {error}"
            st.error(tool_message)
            st.session_state.message_history.append(
                {"role": "assistant", "content": tool_message}
            )
    st.rerun()
