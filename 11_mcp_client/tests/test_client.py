import unittest
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool

import client


class FakeMCPClient:
    def __init__(self, tools):
        self.tools = tools

    async def get_tools(self):
        return self.tools


class FakeModel:
    def __init__(self):
        self.calls = 0

    def bind_tools(self, tools):
        self.tool_names = {item.name for item in tools}
        return self

    async def ainvoke(self, messages):
        self.calls += 1
        if self.calls == 1:
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "add",
                        "args": {"a": 12, "b": 15},
                        "id": "add-1",
                        "type": "tool_call",
                    }
                ],
            )
        self.tool_result = messages[-1]
        return AIMessage(content="12 + 15 = 27.")


@tool
def add(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b


class ClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_graph_executes_local_style_tool_and_returns_answer(self):
        model = FakeModel()
        graph = await client.build_graph(FakeMCPClient([add]), model)

        result = await graph.ainvoke(
            {"messages": [HumanMessage(content="Add 12 and 15.")]}
        )

        self.assertEqual(model.tool_names, {"add"})
        self.assertIsInstance(model.tool_result, ToolMessage)
        self.assertEqual(model.tool_result.content, "27.0")
        self.assertEqual(result["messages"][-1].content, "12 + 15 = 27.")

    async def test_run_prompt_rejects_empty_input(self):
        with self.assertRaisesRegex(ValueError, "non-empty prompt"):
            await client.run_prompt("  ", graph=object())

    def test_empty_tool_call_content_is_not_rendered_as_list(self):
        self.assertEqual(client._message_text([]), "")

    def test_server_config_uses_local_path_and_streamable_http(self):
        with patch.dict("os.environ", {"EXPENSE_MCP_URL": "https://example.test/mcp"}):
            config = client.build_mcp_client().connections

        self.assertEqual(config["arith"]["transport"], "stdio")
        self.assertEqual(config["arith"]["args"], [str(client.PROJECT_DIR / "math_server.py")])
        self.assertEqual(config["expense"]["transport"], "streamable_http")
        self.assertEqual(config["expense"]["url"], "https://example.test/mcp")


if __name__ == "__main__":
    unittest.main()
