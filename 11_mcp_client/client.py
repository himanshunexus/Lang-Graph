import argparse
import asyncio
import os
import sys
from pathlib import Path
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition


PROJECT_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = PROJECT_DIR.parent
load_dotenv(PROJECT_DIR / ".env")
load_dotenv(WORKSPACE_ROOT / ".env")

DEFAULT_EXPENSE_MCP_URL = "https://splendid-gold-dingo.fastmcp.app/mcp"
DEFAULT_MODEL = "gemini-3.5-flash-lite"


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def build_mcp_client(
    expense_url: str | None = None,
) -> MultiServerMCPClient:
    """Connect the local math server and configured remote expense server."""
    remote_url = expense_url or os.getenv(
        "EXPENSE_MCP_URL", DEFAULT_EXPENSE_MCP_URL
    )
    math_server = PROJECT_DIR / "math_server.py"
    if not math_server.is_file():
        raise FileNotFoundError(f"Local math MCP server not found: {math_server}")

    return MultiServerMCPClient(
        {
            "arith": {
                "transport": "stdio",
                "command": sys.executable,
                "args": [str(math_server)],
            },
            "expense": {
                "transport": "streamable_http",
                "url": remote_url,
            },
        }
    )


def create_chat_model() -> ChatGoogleGenerativeAI:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add it to 11_mcp_client/.env "
            "or the workspace-root .env file."
        )
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
        api_key=api_key,
        vertexai=False,
    )


async def build_graph(
    client: MultiServerMCPClient | None = None,
    model: object | None = None,
):
    """Discover MCP tools and build the async LangGraph tool-calling loop."""
    mcp_client = client or build_mcp_client()
    tools = await mcp_client.get_tools()
    if not tools:
        raise RuntimeError("The configured MCP servers exposed no tools.")
    llm_with_tools = (model or create_chat_model()).bind_tools(tools)

    async def chat_node(state: ChatState) -> dict[str, list[BaseMessage]]:
        response = await llm_with_tools.ainvoke(state["messages"])
        return {"messages": [response]}

    graph = StateGraph(ChatState)
    graph.add_node("chat_node", chat_node)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "chat_node")
    graph.add_conditional_edges("chat_node", tools_condition)
    graph.add_edge("tools", "chat_node")
    return graph.compile()


async def run_prompt(prompt: str, graph=None) -> str:
    if not prompt.strip():
        raise ValueError("Enter a non-empty prompt.")
    chatbot = graph or await build_graph()
    result = await chatbot.ainvoke(
        {"messages": [HumanMessage(content=prompt.strip())]}
    )
    return _message_text(result["messages"][-1].content)


def _message_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text = [
            part["text"]
            for part in content
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        ]
        return "\n".join(text)
    return str(content)


async def run_streaming_prompt(prompt: str, graph) -> None:
    """Stream each completed LangGraph state, including its assistant messages."""
    async for state in graph.astream(
        {"messages": [HumanMessage(content=prompt)]},
        stream_mode="values",
    ):
        last_message = state["messages"][-1]
        if getattr(last_message, "type", None) == "ai":
            text = _message_text(last_message.content)
            if text:
                print(text)


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Chat with Gemini using local and remote MCP tools."
    )
    parser.add_argument(
        "-p",
        "--prompt",
        help="Send one prompt and exit instead of starting interactive chat.",
    )
    args = parser.parse_args()

    try:
        graph = await build_graph()
    except Exception as exc:
        print(f"Could not initialize the MCP client: {exc}", file=sys.stderr)
        return
    if args.prompt:
        await run_streaming_prompt(args.prompt, graph)
        return

    print("Gemini + MCP client. Type 'exit' or 'quit' to stop.")
    while True:
        try:
            prompt = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if prompt.lower() in {"exit", "quit"}:
            break
        if not prompt:
            continue
        try:
            print("Assistant: ", end="", flush=True)
            await run_streaming_prompt(prompt, graph)
        except Exception as exc:
            print(f"\nRequest failed: {exc}")


if __name__ == "__main__":
    asyncio.run(main())
