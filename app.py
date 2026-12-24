import streamlit as st
from langchain_core.messages import BaseMessage, HumanMessage

from mcp_client import (
    SERVER_NAMES,
    discover_tool_catalog_sync,
    get_assistant_reply,
)


st.set_page_config(
    page_title="MCP Chat",
    page_icon="💬",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background: #F5F7FA;
        color: #0F172A;
    }
    [data-testid="stHeader"] {
        background: #F5F7FA;
    }
    .block-container {
        max-width: 940px;
        padding-top: 5rem;
        padding-bottom: 7rem;
    }
    [data-testid="stSidebar"] {
        background: #E9EEF5;
        border-right: 1px solid #D5DEE9;
    }
    [data-testid="stSidebar"] * {
        color: #0F172A;
    }
    .chat-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        flex-wrap: wrap;
        margin-bottom: 1.5rem;
    }
    .chat-header h1 {
        color: #0F172A;
        font-size: 2rem;
        line-height: 1.2;
        letter-spacing: -0.03em;
        margin: 0;
    }
    .server-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .server-pill {
        border: 1px solid #B8C8D8;
        border-radius: 999px;
        background: #FFFFFF;
        color: #0F172A;
        font-size: 0.82rem;
        font-weight: 650;
        padding: 0.35rem 0.7rem;
    }
    .server-pill.connected {
        border-color: #A7D8C2;
        background: #E8F7EF;
    }
    .server-pill.offline {
        border-color: #E6C3BE;
        background: #FFF1EF;
    }
    .chat-hero {
        padding: 1.5rem 1.7rem;
        margin-bottom: 1.5rem;
        border: 1px solid #D5DEE9;
        border-radius: 20px;
        background: linear-gradient(135deg, #FFFFFF 0%, #EDF4FA 100%);
        box-shadow: 0 8px 28px rgba(15, 23, 42, 0.06);
    }
    .chat-hero h2 {
        color: #0F172A;
        font-size: 1.55rem;
        line-height: 1.3;
        margin: 0 0 0.4rem;
    }
    .chat-hero p {
        color: #334155;
        font-size: 1rem;
        line-height: 1.6;
        margin: 0;
    }
    [data-testid="stChatMessage"] {
        border: 1px solid #D5DEE9;
        border-radius: 17px;
        background: #FFFFFF;
        color: #0F172A;
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.045);
    }
    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] li,
    [data-testid="stChatMessage"] code,
    [data-testid="stChatMessage"] span {
        color: #0F172A;
        line-height: 1.6;
    }
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        background: #EAF2FF;
        border-color: #CAD9F0;
    }
    [data-testid="stBottom"] {
        background: linear-gradient(180deg, rgba(245,247,250,0), #F5F7FA 32%);
    }
    [data-testid="stChatInput"] textarea {
        color: #0F172A;
        background: #FFFFFF;
        border: 1px solid #B8C8D8;
        border-radius: 16px;
    }
    [data-testid="stChatInput"] textarea::placeholder {
        color: #526174;
        opacity: 1;
    }
    [data-testid="stChatInput"] textarea:focus {
        border-color: #2563A6;
        box-shadow: 0 0 0 2px rgba(37, 99, 166, 0.16);
    }
    button[kind="secondary"] {
        border-radius: 12px;
    }
    @media (max-width: 640px) {
        .block-container {
            padding: 4.5rem 0.8rem 6rem;
        }
        .chat-header h1 {
            font-size: 1.7rem;
        }
        .chat-hero {
            padding: 1.1rem;
            border-radius: 16px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=60, show_spinner=False)
def load_tool_catalog() -> dict[str, list[dict[str, str]]]:
    return discover_tool_catalog_sync()


def render_tool_calls(tool_calls: list[dict]) -> None:
    if not tool_calls:
        return
    with st.status(
        f"Used {len(tool_calls)} MCP tool(s)",
        state="complete",
        expanded=False,
    ):
        for tool_call in tool_calls:
            st.markdown(f"**{tool_call['tool']}**")
            st.markdown("Arguments")
            st.json(tool_call["arguments"])
            st.markdown("Result")
            st.code(tool_call["result"], language="json")


if "conversation" not in st.session_state:
    st.session_state["conversation"] = []
if "display_turns" not in st.session_state:
    st.session_state["display_turns"] = []

try:
    tool_catalog = load_tool_catalog()
    catalog_error = None
except Exception as exc:
    tool_catalog = {}
    catalog_error = str(exc)

with st.sidebar:
    st.title("MCP Chat")
    st.caption("Gemini with local math, expense, and calendar tools")
    if st.button("New chat", use_container_width=True):
        st.session_state["conversation"] = []
        st.session_state["display_turns"] = []
        st.rerun()

    st.divider()
    with st.expander("Connected Tools", expanded=False):
        for server_name, display_name in SERVER_NAMES.items():
            server_tools = tool_catalog.get(server_name, [])
            st.markdown(f"**{display_name}**")
            if server_tools:
                for tool in server_tools:
                    st.caption(f"`{tool['name']}` — {tool['description']}")
            else:
                st.caption("No tools discovered.")
        if catalog_error:
            st.error(f"Could not discover MCP tools: {catalog_error}")

    st.divider()
    st.markdown("**Try asking**")
    quick_prompts = [
        "Show me expenses of last month",
        "Give me a summary of my expenses this month",
        "Add ₹320 for dinner under Food today",
        "What's on my calendar this week?",
        "Schedule a project sync tomorrow at 3 PM for 45 mins",
        "Multiply 12 and 15 using the math tool.",
    ]
    for prompt_index, prompt in enumerate(quick_prompts):
        if st.button(
            prompt,
            key=f"quick_prompt_{prompt_index}",
            use_container_width=True,
        ):
            st.session_state["quick_prompt"] = prompt
            st.rerun()

st.markdown(
    "<div class='chat-header'><h1>MCP Chat</h1><div class='server-pills'>"
    + "".join(
        f"<span class='server-pill "
        f"{'connected' if tool_catalog.get(server_name) else 'offline'}'>"
        f"{display_name} {'✓' if tool_catalog.get(server_name) else '○'}</span>"
        for server_name, display_name in SERVER_NAMES.items()
    )
    + "</div></div>",
    unsafe_allow_html=True,
)

if not st.session_state["display_turns"]:
    st.markdown(
        """
        <section class="chat-hero">
          <h2>Your local tools, ready to help.</h2>
          <p>Ask about expenses or calendar events, or use math tools. Tool calls and their results are visible below each reply.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )

for turn in st.session_state["display_turns"]:
    with st.chat_message("user"):
        st.markdown(turn["user"])
    with st.chat_message("assistant"):
        st.markdown(turn["assistant"])
        render_tool_calls(turn["tool_calls"])

quick_prompt = st.session_state.pop("quick_prompt", None)
user_text = st.chat_input("Ask about math, expenses, or your calendar...")
if quick_prompt:
    user_text = quick_prompt

if user_text:
    conversation: list[BaseMessage] = st.session_state["conversation"]
    conversation.append(HumanMessage(content=user_text))
    st.session_state["conversation"] = conversation

    with st.chat_message("user"):
        st.markdown(user_text)

    with st.chat_message("assistant"):
        try:
            with st.spinner("Gemini is checking your local tools..."):
                conversation, answer, tool_calls = get_assistant_reply(conversation)
            st.session_state["conversation"] = conversation
            st.session_state["display_turns"].append(
                {
                    "user": user_text,
                    "assistant": answer,
                    "tool_calls": tool_calls,
                }
            )
            st.markdown(answer)
            render_tool_calls(tool_calls)
        except Exception as exc:
            st.error(f"Could not complete the request: {exc}")
