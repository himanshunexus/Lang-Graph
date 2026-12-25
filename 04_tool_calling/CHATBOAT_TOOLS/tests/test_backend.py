import unittest
from unittest.mock import Mock, patch

import backend
import requests
from ddgs.exceptions import RatelimitException, TimeoutException
from langchain_core.messages import AIMessage, ToolMessage


class BackendToolTests(unittest.TestCase):
    def test_calculator_multiply_alias(self):
        result = backend.calculator.invoke(
            {"first_num": 19, "second_num": 23, "operation": "multiply"}
        )
        self.assertEqual(result["result"], 437)
        self.assertEqual(result["operation"], "mul")

    def test_calculator_division_by_zero_rejected(self):
        with self.assertRaisesRegex(ValueError, "Division by zero"):
            backend.calculator.invoke(
                {"first_num": 12, "second_num": 0, "operation": "divide"}
            )

    def test_calculator_unknown_operation_rejected(self):
        with self.assertRaisesRegex(ValueError, "operation must be"):
            backend.calculator.invoke(
                {"first_num": 1, "second_num": 2, "operation": "power"}
            )

    @patch.object(backend, "DDGS")
    def test_web_search_timeout_returns_ui_notice(self, ddgs_class):
        ddgs_class.return_value.text.side_effect = TimeoutException("timed out")
        result = backend.web_search.invoke({"query": "latest market news"})
        self.assertIn(backend.TOOL_NOTICE_PREFIX, result)
        self.assertIn("timed out", result.lower())

    @patch.object(backend, "DDGS")
    def test_web_search_rate_limit_returns_ui_notice(self, ddgs_class):
        ddgs_class.return_value.text.side_effect = RatelimitException("rate limited")
        result = backend.web_search.invoke({"query": "latest market news"})
        self.assertIn(backend.TOOL_NOTICE_PREFIX, result)
        self.assertIn("rate-limited", result)

    @patch.object(backend.requests, "get")
    def test_stock_quote_formats_recent_price(self, get):
        response = Mock()
        response.json.return_value = {
            "chart": {
                "result": [
                    {
                        "meta": {
                            "symbol": "AAPL",
                            "regularMarketPrice": 123.45,
                            "currency": "USD",
                            "exchangeName": "NMS",
                        }
                    }
                ]
            }
        }
        get.return_value = response
        result = backend.get_stock_price.invoke({"symbol": "aapl"})
        self.assertEqual(result["symbol"], "AAPL")
        self.assertEqual(result["price"], 123.45)
        get.assert_called_once()

    @patch.object(backend.requests, "get")
    def test_stock_quote_timeout_returns_notice(self, get):
        get.side_effect = requests.Timeout("timed out")
        result = backend.get_stock_price.invoke({"symbol": "AAPL"})
        self.assertIn(backend.TOOL_NOTICE_PREFIX, result["notice"])
        self.assertIn("timed out", result["notice"].lower())

    @patch.object(backend.requests, "get")
    def test_invalid_stock_symbol_does_not_make_request(self, get):
        with self.assertRaisesRegex(ValueError, "valid stock ticker"):
            backend.get_stock_price.invoke({"symbol": "NOT A TICKER!"})
        get.assert_not_called()

    @patch.object(backend, "chatbot")
    def test_chat_with_status_extracts_tool_notice(self, chatbot):
        chatbot.invoke.return_value = {
            "messages": [
                ToolMessage(
                    content=f"{backend.TOOL_NOTICE_PREFIX} Search timed out.",
                    tool_call_id="test-call",
                ),
                AIMessage(content="Search is temporarily unavailable."),
            ]
        }
        answer, notices = backend.chat_with_status("Find current news", "test-thread")
        self.assertEqual(answer, "Search is temporarily unavailable.")
        self.assertEqual(notices, ["Search timed out."])

    @patch.object(backend, "chatbot")
    def test_chat_rejects_empty_message(self, chatbot):
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            backend.chat_with_status("   ", "test-thread")
        chatbot.invoke.assert_not_called()


if __name__ == "__main__":
    unittest.main()
