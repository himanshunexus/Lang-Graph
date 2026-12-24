import asyncio
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Callable

from dotenv import load_dotenv
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_google_genai import ChatGoogleGenerativeAI


PROJECT_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = PROJECT_DIR.parent
load_dotenv(PROJECT_DIR / ".env")
load_dotenv(WORKSPACE_ROOT / ".env")

MAX_ITERATIONS = 5
SERVER_NAMES = {
    "math": "Math",
    "expenses": "Expenses",
    "calendar": "Calendar",
}
SERVER_FILES = {
    "math": "math_server.py",
    "expenses": "expense_server.py",
    "calendar": "calendar_server.py",
}


def build_server_config() -> dict:
    return {
        name: {
            "transport": "stdio",
            "command": sys.executable,
            "args": [str(PROJECT_DIR / "servers" / SERVER_FILES[name])],
        }
        for name in SERVER_NAMES
    }


def create_chat_model() -> ChatGoogleGenerativeAI:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY was not found in 10_mcp_chatboat/.env or the "
            "workspace-root .env file."
        )
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        api_key=api_key,
        vertexai=False,
    )


def message_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text_parts = [
            block["text"]
            for block in content
            if isinstance(block, dict) and isinstance(block.get("text"), str)
        ]
        if text_parts:
            return "\n".join(text_parts)
    return str(content)


def _result_text(result: object) -> str:
    if isinstance(result, str):
        return result
    if isinstance(result, list):
        text_parts = [
            block["text"]
            for block in result
            if isinstance(block, dict) and isinstance(block.get("text"), str)
        ]
        if text_parts:
            return "\n".join(text_parts)
    return json.dumps(result, ensure_ascii=False, default=str)


async def discover_tool_catalog() -> dict[str, list[dict[str, str]]]:
    client = MultiServerMCPClient(build_server_config())
    catalog = {}
    for server_name in SERVER_NAMES:
        tools = await client.get_tools(server_name=server_name)
        catalog[server_name] = [
            {"name": tool.name, "description": tool.description}
            for tool in tools
        ]
    return catalog


async def run_assistant_turn(
    conversation: list[BaseMessage],
    max_iterations: int = MAX_ITERATIONS,
) -> tuple[list[BaseMessage], str, list[dict]]:
    if not conversation or not isinstance(conversation[-1], HumanMessage):
        raise ValueError("Conversation must end with a user message.")
    if max_iterations < 1:
        raise ValueError("max_iterations must be at least one.")

    client = MultiServerMCPClient(build_server_config())
    tools_by_server = {
        server_name: await client.get_tools(server_name=server_name)
        for server_name in SERVER_NAMES
    }
    tools = [tool for server_tools in tools_by_server.values() for tool in server_tools]
    if not tools:
        raise RuntimeError("The local MCP servers exposed no tools.")

    named_tools = {tool.name: tool for tool in tools}
    model_with_tools = create_chat_model().bind_tools(tools)
    today = datetime.now().strftime("%Y-%m-%d")
    system_prompt = (
        f"Today's date is {today}. Resolve relative dates such as today, "
        "tomorrow, this week, and last month using that date. You can use "
        "local math, expense, and calendar tools. Use tools for requested "
        "records and calculations, and explain tool results clearly. "
        "Expense amounts are in INR."
    )
    messages: list[BaseMessage] = [
        SystemMessage(content=system_prompt),
        *conversation,
    ]
    tool_calls = []

    iteration = 0
    while iteration < max_iterations:
        iteration += 1
        response = await model_with_tools.ainvoke(messages)
        messages.append(response)
        if not response.tool_calls:
            return messages[1:], message_text(response.content), tool_calls

        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]
            arguments = tool_call.get("args", {})
            selected_tool = named_tools.get(tool_name)
            if selected_tool is None:
                result_text = f"Error: MCP tool {tool_name!r} was not found."
            else:
                try:
                    result = await selected_tool.ainvoke(arguments)
                    result_text = _result_text(result)
                except Exception as exc:
                    result_text = f"Error: {exc}"

            messages.append(
                ToolMessage(
                    content=result_text,
                    tool_call_id=tool_call["id"],
                )
            )
            tool_calls.append(
                {
                    "tool": tool_name,
                    "arguments": arguments,
                    "result": result_text,
                }
            )

    limit_message = (
        f"I reached the {max_iterations}-step tool limit before completing "
        "the request. Try asking a more focused question."
    )
    messages.append(AIMessage(content=limit_message))
    return messages[1:], limit_message, tool_calls


def run_async_sync(
    async_function: Callable,
    *args,
    **kwargs,
):
    def run_in_worker():
        return asyncio.run(async_function(*args, **kwargs))

    with ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(run_in_worker).result()


def discover_tool_catalog_sync() -> dict[str, list[dict[str, str]]]:
    return run_async_sync(discover_tool_catalog)


def get_assistant_reply(
    conversation: list[BaseMessage],
) -> tuple[list[BaseMessage], str, list[dict]]:
    return run_async_sync(run_assistant_turn, conversation)
