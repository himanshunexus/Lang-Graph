import os
import sqlite3
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated, TypedDict
from uuid import uuid4

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages


APP_DIR = Path(__file__).resolve().parent
DATABASE_PATH = Path(
    os.getenv("CHATBOT_DB_PATH", str(APP_DIR / "chat_history.sqlite"))
)
load_dotenv(dotenv_path=APP_DIR / ".env")

api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
if not api_key:
    raise RuntimeError(
        "Gemini API key was not found. Add GOOGLE_API_KEY or GEMINI_API_KEY "
        "to CHATBOAT_RESUME/.env."
    )


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    api_key=api_key,
)


def chat_node(state: ChatState) -> dict[str, list[BaseMessage]]:
    response = llm.invoke(state["messages"])
    return {"messages": [response]}


graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_edge(START, "chat_node")
graph.add_edge("chat_node", END)

_connection = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
_connection.execute("PRAGMA journal_mode=WAL")
_connection.execute("PRAGMA busy_timeout=5000")
_checkpointer = SqliteSaver(_connection)
_checkpointer.setup()
_connection.execute(
    """
    CREATE TABLE IF NOT EXISTS conversations (
        thread_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """
)
_connection.commit()
_database_lock = threading.RLock()

chatbot = graph.compile(checkpointer=_checkpointer)


def create_conversation() -> str:
    thread_id = str(uuid4())
    with _database_lock:
        _connection.execute(
            "INSERT INTO conversations (thread_id, title) VALUES (?, ?)",
            (thread_id, "New conversation"),
        )
        _connection.commit()
    return thread_id


def list_conversations() -> list[dict[str, str]]:
    with _database_lock:
        rows = _connection.execute(
            """
            SELECT thread_id, title
            FROM conversations
            ORDER BY updated_at DESC, created_at DESC
            """
        ).fetchall()
    return [{"thread_id": row[0], "title": row[1]} for row in rows]


def _message_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block["text"]
            for block in content
            if isinstance(block, dict) and isinstance(block.get("text"), str)
        )
    return str(content)


def load_conversation(thread_id: str) -> list[dict[str, str]]:
    with _database_lock:
        snapshot = chatbot.get_state(
            {"configurable": {"thread_id": thread_id}}
        )
        messages = snapshot.values.get("messages", [])

    history = []
    for message in messages:
        if isinstance(message, HumanMessage):
            role = "user"
        elif isinstance(message, AIMessage):
            role = "assistant"
        else:
            continue
        history.append({"role": role, "content": _message_text(message.content)})
    return history


def _conversation_title(user_message: str) -> str:
    title = " ".join(user_message.split())
    if len(title) > 40:
        title = title[:37].rstrip() + "..."
    return title or "New conversation"


def stream_response(user_message: str, thread_id: str) -> Iterator[str]:
    """Stream assistant text chunks and persist this turn to the selected thread."""
    if not user_message.strip():
        raise ValueError("Message cannot be empty.")

    with _database_lock:
        row = _connection.execute(
            "SELECT title FROM conversations WHERE thread_id = ?",
            (thread_id,),
        ).fetchone()
        if row is None:
            raise ValueError("Conversation does not exist. Start a new chat.")
        title = row[0]
        if title == "New conversation":
            title = _conversation_title(user_message)
        _connection.execute(
            """
            UPDATE conversations
            SET title = ?, updated_at = CURRENT_TIMESTAMP
            WHERE thread_id = ?
            """,
            (title, thread_id),
        )
        _connection.commit()

        for message_chunk, metadata in chatbot.stream(
            {"messages": [HumanMessage(content=user_message)]},
            config={"configurable": {"thread_id": thread_id}},
            stream_mode="messages",
        ):
            text = _message_text(message_chunk.content)
            if text:
                yield text