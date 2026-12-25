from fastmcp import FastMCP


mcp = FastMCP("Local Math Server")


@mcp.tool
def add_numbers(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b


@mcp.tool
def multiply_numbers(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b


@mcp.tool
def divide_numbers(a: float, b: float) -> float:
    """Divide the first number by the second."""
    if b == 0:
        raise ValueError("The divisor must not be zero.")
    return a / b


if __name__ == "__main__":
    mcp.run(transport="stdio")
