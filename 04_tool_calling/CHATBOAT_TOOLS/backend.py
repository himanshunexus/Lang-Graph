import os
import re
from typing import Annotated, TypedDict

import requests
from ddgs import DDGS
from dotenv import load_dotenv
from langchain_core.messages import (
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from ddgs.exceptions import RatelimitException, TimeoutException
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition


APP_DIR = os.path.dirname(os.path.abspath(__file__))
for env_directory in (
    APP_DIR,
    os.path.dirname(APP_DIR),
    os.path.dirname(os.path.dirname(APP_DIR)),
):
    load_dotenv(os.path.join(env_directory, ".env"))
    if os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"):
        break

if not (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")):
    raise RuntimeError(
        "Gemini API key not found. Add GOOGLE_API_KEY or GEMINI_API_KEY "
        "to CHATBOAT_TOOLS/.env."
    )


llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")
TOOL_NOTICE_PREFIX = "TOOL_NOTICE:"


@tool
def web_search(query: str) -> str:
    """Search the public web for current information on a topic."""
    try:
        results = DDGS(timeout=10).text(query, max_results=5)
    except TimeoutException:
        return f"{TOOL_NOTICE_PREFIX} Web search timed out. Search is temporarily unavailable."
    except RatelimitException:
        return f"{TOOL_NOTICE_PREFIX} Web search is temporarily rate-limited."
    if not results:
        return "No search results were found."

    return "\n\n".join(
        f"{index}. {result.get('title', 'Result')}\n"
        f"{result.get('body', '')}\n"
        f"Source: {result.get('href', '')}"
        for index, result in enumerate(results, start=1)
    )


@tool
def calculator(first_num: float, second_num: float, operation: str) -> dict:
    """Calculate addition, subtraction, multiplication, or division for two numbers."""
    operations = {
        "add": ("add", lambda: first_num + second_num),
        "addition": ("add", lambda: first_num + second_num),
        "plus": ("add", lambda: first_num + second_num),
        "sub": ("sub", lambda: first_num - second_num),
        "subtract": ("sub", lambda: first_num - second_num),
        "subtraction": ("sub", lambda: first_num - second_num),
        "minus": ("sub", lambda: first_num - second_num),
        "mul": ("mul", lambda: first_num * second_num),
        "multiply": ("mul", lambda: first_num * second_num),
        "multiplication": ("mul", lambda: first_num * second_num),
        "times": ("mul", lambda: first_num * second_num),
        "div": ("div", lambda: first_num / second_num),
        "divide": ("div", lambda: first_num / second_num),
        "division": ("div", lambda: first_num / second_num),
    }

    normalized_operation = operation.strip().lower()
    if normalized_operation not in operations:
        raise ValueError(
            "operation must be add, subtract, multiply, or divide."
        )
    operation_name, calculate = operations[normalized_operation]
    if operation_name == "div" and second_num == 0:
        raise ValueError("Division by zero is not allowed.")

    return {
        "first_num": first_num,
        "second_num": second_num,
        "operation": operation_name,
        "result": calculate(),
    }


@tool
def get_stock_price(symbol: str) -> dict:
    """Get a recent stock quote without a separate API key, using Yahoo Finance."""
    symbol = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9.^=-]{1,20}", symbol):
        raise ValueError("Enter a valid stock ticker symbol.")

    try:
        response = requests.get(
            f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
            params={"range": "1d", "interval": "1m"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15,
        )
    except requests.Timeout:
        return {
            "notice": (
                f"{TOOL_NOTICE_PREFIX} Stock quote request timed out for {symbol}."
            )
        }
    response.raise_for_status()
    payload = response.json()

    chart = payload.get("chart", {})
    if chart.get("error"):
        raise ValueError(f"Quote provider error: {chart['error'].get('description')}")

    result = (chart.get("result") or [None])[0]
    if result is None:
        raise ValueError(f"No quote data found for ticker '{symbol}'.")

    metadata = result.get("meta", {})
    price = metadata.get("regularMarketPrice")
    if price is None:
        prices = result.get("indicators", {}).get("quote", [{}])[0].get("close", [])
        price = next((value for value in reversed(prices) if value is not None), None)
    if price is None:
        raise ValueError(f"No recent price is available for ticker '{symbol}'.")

    return {
        "symbol": metadata.get("symbol", symbol),
        "price": price,
        "currency": metadata.get("currency", "unknown"),
        "exchange": metadata.get("exchangeName", "unknown"),
        "market_state": metadata.get("marketState", "unknown"),
        "quote_time": metadata.get("regularMarketTime"),
        "source": "Yahoo Finance chart API; quotes may be delayed.",
    }


tools = [web_search, get_stock_price, calculator]
llm_with_tools = llm.bind_tools(tools)


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def chat_node(state: ChatState) -> dict[str, list[BaseMessage]]:
    response = llm_with_tools.invoke(
        [
            SystemMessage(
                content=(
                    "Use web_search for current facts. If search reports a timeout "
                    "or rate limit, tell the user and do not retry. For stock-price "
                    "questions, only quote a verified publicly traded ticker; never "
                    "guess a ticker for a company. If a tool result begins with "
                    f"{TOOL_NOTICE_PREFIX}, explain the temporary issue clearly."
                )
            ),
            *state["messages"],
        ]
    )
    return {"messages": [response]}


graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_node("tools", ToolNode(tools))
graph.add_edge(START, "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")

chatbot = graph.compile(checkpointer=MemorySaver())


def chat_with_status(
    user_message: str,
    thread_id: str = "tools-cli",
) -> tuple[str, list[str]]:
    """Return the assistant response and any notices from tool failures."""
    if not user_message.strip():
        raise ValueError("Message cannot be empty.")

    result = chatbot.invoke(
        {"messages": [HumanMessage(content=user_message)]},
        config={"configurable": {"thread_id": thread_id}},
    )
    notices = []
    for message in result["messages"]:
        if not isinstance(message, ToolMessage) or not isinstance(message.content, str):
            continue
        marker_index = message.content.find(TOOL_NOTICE_PREFIX)
        if marker_index >= 0:
            notice = message.content[marker_index + len(TOOL_NOTICE_PREFIX):]
            notices.append(notice.strip().strip("\"'{} "))
    return result["messages"][-1].text, notices


def chat(user_message: str, thread_id: str = "tools-cli") -> str:
    """Send a message to the tool-using assistant and return its final response."""
    response, _ = chat_with_status(user_message, thread_id)
    return response


if __name__ == "__main__":
    print("Gemini tools chatbot. Type 'exit' to quit.")
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in {"exit", "quit", "bye"}:
            break
        if not user_input:
            print("Please enter a message.")
            continue
        print("Assistant:", chat(user_input))
