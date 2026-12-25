import unittest

from fastmcp import Client

from math_server import mcp


class MathServerTests(unittest.IsolatedAsyncioTestCase):
    async def test_arithmetic_tools(self) -> None:
        async with Client(mcp) as client:
            addition = await client.call_tool(
                "add_numbers",
                {"a": 12, "b": 15},
            )
            multiplication = await client.call_tool(
                "multiply_numbers",
                {"a": 12, "b": 15},
            )
            division = await client.call_tool(
                "divide_numbers",
                {"a": 15, "b": 3},
            )

        self.assertEqual(addition.content[0].text, "27.0")
        self.assertEqual(multiplication.content[0].text, "180.0")
        self.assertEqual(division.content[0].text, "5.0")

    async def test_division_by_zero_returns_tool_error(self) -> None:
        async with Client(mcp) as client:
            result = await client.call_tool(
                "divide_numbers",
                {"a": 10, "b": 0},
                raise_on_error=False,
            )

        self.assertTrue(result.is_error)


if __name__ == "__main__":
    unittest.main()
