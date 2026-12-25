import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastmcp import Client
from fastmcp.client.transports import PythonStdioTransport
from langchain.mcp import MCPAdapter
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI


WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(WORKSPACE_ROOT / ".env")

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_TOOL_ROUNDS = 5


def create_chat_model() -> ChatGoogleGenerativeAI:
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Gemini API key not found. Add GEMINI_API_KEY or GOOGLE_API_KEY "
            "to the workspace-root .env file."
        )
    return ChatGoogleGenerativeAI(
        model=MODEL_NAME,
        api_key=api_key,
        vertexai=False,
    )


def _tool_result_text(result: object) -> str:
    if isinstance(result, str):
        return result
    return json.dumps(result, default=str)


def _message_text(content: object) -> str:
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


async def chat() -> None:
    model = create_chat_model()
    server_path = Path(__file__).with_name("manim_server.py")
    server_env = {}
    if output_dir := os.getenv("MANIM_OUTPUT_DIR"):
        server_env["MANIM_OUTPUT_DIR"] = str(Path(output_dir).expanduser().resolve())
    server_client = Client(
        PythonStdioTransport(
            script_path=server_path,
            env=server_env,
        )
    )

    async with MCPAdapter(server_client) as adapter:
        tools = await adapter.list_tools()
        if not tools:
            raise RuntimeError(f"No MCP tools were discovered in {server_path}.")

        named_tools = {tool.name: tool for tool in tools}
        model_with_tools = model.bind_tools(tools)
        messages = [
            SystemMessage(
                content=(
                    "You are a math-animation assistant. For requests to show a "
                    "2D linear transformation, call render_linear_transformation "
                    "with the matrix coefficients and vector coordinates. Explain "
                    "the transformed vector and provide the returned video path. "
                    "Do not claim an animation was rendered unless the tool succeeds."
                )
            )
        ]

        print("Gemini Manim MCP client connected. Type 'exit' to quit.")
        print("Available tools:", ", ".join(named_tools))
        print(
            "Example: Show matrix [[0, -1], [1, 0]] rotating vector [2, 1]."
        )

        while True:
            user_text = await asyncio.to_thread(input, "\nYou: ")
            if user_text.strip().casefold() in {"exit", "quit"}:
                break
            if not user_text.strip():
                continue

            messages.append(HumanMessage(content=user_text))
            for _ in range(MAX_TOOL_ROUNDS):
                response = await model_with_tools.ainvoke(messages)
                messages.append(response)

                if not response.tool_calls:
                    print("Assistant:", _message_text(response.content))
                    break

                for tool_call in response.tool_calls:
                    tool_name = tool_call["name"]
                    selected_tool = named_tools.get(tool_name)
                    if selected_tool is None:
                        raise RuntimeError(
                            f"Gemini requested unknown MCP tool {tool_name!r}."
                        )
                    result = await selected_tool.ainvoke(tool_call["args"])
                    messages.append(
                        ToolMessage(
                            content=_tool_result_text(result),
                            tool_call_id=tool_call["id"],
                        )
                    )
            else:
                raise RuntimeError(
                    f"Gemini exceeded the limit of {MAX_TOOL_ROUNDS} tool rounds."
                )


if __name__ == "__main__":
    try:
        asyncio.run(chat())
    except KeyboardInterrupt:
        print("\nExiting Manim MCP client.")
