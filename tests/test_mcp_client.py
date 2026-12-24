import unittest
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

import mcp_client


class FakeTool:
    def __init__(self, name, result=None, error=None):
        self.name = name
        self.description = f"{name} test tool"
        self.result = result
        self.error = error

    async def ainvoke(self, arguments):
        if self.error:
            raise self.error
        return self.result


class FakeMCPClient:
    def __init__(self, connections):
        self.connections = connections
        self.tools = [
            FakeTool("add"),
            FakeTool("subtract"),
            FakeTool("multiply", result=180),
            FakeTool("divide"),
            FakeTool("add_expense"),
            FakeTool("get_expenses", result=[{"amount": 320}]),
            FakeTool("get_expense_summary"),
            FakeTool("delete_expense"),
            FakeTool("schedule_event"),
            FakeTool("list_events"),
            FakeTool("delete_event"),
        ]

    async def get_tools(self, *, server_name=None):
        if server_name is None:
            return self.tools
        return {
            "math": self.tools[:4],
            "expenses": self.tools[4:8],
            "calendar": self.tools[8:],
        }[server_name]


class FakeModel:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.messages = []

    def bind_tools(self, tools):
        self.tool_names = {tool.name for tool in tools}
        return self

    async def ainvoke(self, messages):
        self.messages.append(messages)
        return next(self.responses)


class MCPClientTests(unittest.IsolatedAsyncioTestCase):
    @patch("mcp_client.MultiServerMCPClient", FakeMCPClient)
    @patch("mcp_client.create_chat_model")
    async def test_turn_chains_tools_and_returns_transparent_results(
        self, create_chat_model
    ):
        model = FakeModel(
            [
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "get_expenses",
                            "args": {"month": "2026-11", "category": ""},
                            "id": "expenses-1",
                            "type": "tool_call",
                        }
                    ],
                ),
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "multiply",
                            "args": {"a": 12, "b": 15},
                            "id": "multiply-1",
                            "type": "tool_call",
                        }
                    ],
                ),
                AIMessage(content="November spending included ₹320; 12 × 15 = 180."),
            ]
        )
        create_chat_model.return_value = model

        conversation, answer, tool_calls = await mcp_client.run_assistant_turn(
            [HumanMessage(content="Show November expenses and multiply 12 by 15.")]
        )

        self.assertEqual(len(tool_calls), 2)
        self.assertEqual(tool_calls[0]["tool"], "get_expenses")
        self.assertEqual(tool_calls[0]["result"], '[{"amount": 320}]')
        self.assertEqual(tool_calls[1]["tool"], "multiply")
        self.assertEqual(answer, "November spending included ₹320; 12 × 15 = 180.")
        self.assertIn("2026-12-24", model.messages[0][0].content)
        self.assertTrue(
            any(
                isinstance(message, ToolMessage)
                and message.tool_call_id == "expenses-1"
                for message in conversation
            )
        )

    @patch("mcp_client.MultiServerMCPClient", FakeMCPClient)
    @patch("mcp_client.create_chat_model")
    async def test_tool_errors_are_returned_to_gemini_as_tool_messages(
        self, create_chat_model
    ):
        client = FakeMCPClient({})
        failing_tool = FakeTool("divide", error=ValueError("Cannot divide by zero."))
        client.tools = [failing_tool]
        create_chat_model.return_value = FakeModel(
            [
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "divide",
                            "args": {"a": 1, "b": 0},
                            "id": "divide-1",
                            "type": "tool_call",
                        }
                    ],
                ),
                AIMessage(content="Division by zero is not allowed."),
            ]
        )

        with patch("mcp_client.MultiServerMCPClient", return_value=client):
            conversation, answer, tool_calls = await mcp_client.run_assistant_turn(
                [HumanMessage(content="Divide 1 by 0.")]
            )

        tool_message = next(
            message for message in conversation if isinstance(message, ToolMessage)
        )
        self.assertEqual(tool_message.content, "Error: Cannot divide by zero.")
        self.assertEqual(tool_calls[0]["result"], "Error: Cannot divide by zero.")
        self.assertEqual(answer, "Division by zero is not allowed.")

    @patch("mcp_client.MultiServerMCPClient", FakeMCPClient)
    @patch("mcp_client.create_chat_model")
    async def test_tool_loop_stops_at_iteration_limit(self, create_chat_model):
        repeated_tool_call = AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "add",
                    "args": {"a": 1, "b": 2},
                    "id": "add-call",
                    "type": "tool_call",
                }
            ],
        )
        model = FakeModel([repeated_tool_call] * 6)
        create_chat_model.return_value = model

        _, answer, tool_calls = await mcp_client.run_assistant_turn(
            [HumanMessage(content="Keep adding.")],
            max_iterations=5,
        )

        self.assertEqual(len(model.messages), 5)
        self.assertEqual(len(tool_calls), 5)
        self.assertIn("5-step tool limit", answer)

    async def test_sync_bridge_runs_even_when_called_from_an_async_context(self):
        async def get_value():
            return 42

        self.assertEqual(mcp_client.run_async_sync(get_value), 42)

    @patch("mcp_client.MultiServerMCPClient", FakeMCPClient)
    async def test_tool_catalog_is_discovered_per_server(self):
        catalog = await mcp_client.discover_tool_catalog()

        self.assertEqual(set(catalog), {"math", "expenses", "calendar"})
        self.assertEqual([tool["name"] for tool in catalog["math"]], [
            "add",
            "subtract",
            "multiply",
            "divide",
        ])
        self.assertEqual(len(catalog["expenses"]), 4)
        self.assertEqual(len(catalog["calendar"]), 3)


if __name__ == "__main__":
    unittest.main()
