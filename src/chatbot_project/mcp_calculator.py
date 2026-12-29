from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

mcp = FastMCP("Calculator")


@mcp.tool
def add(a: float, b: float) -> float:
    """Add two numbers: a + b."""
    return a + b


@mcp.tool
def subtract(a: float, b: float) -> float:
    """Subtract the second number from the first: a - b."""
    return a - b


@mcp.tool
def multiply(a: float, b: float) -> float:
    """Multiply two numbers: a * b."""
    return a * b


@mcp.tool
def divide(a: float, b: float) -> float:
    """Divide the first number by the second: a / b."""
    if b == 0:
        raise ToolError("Cannot divide by zero")
    return a / b


if __name__ == "__main__":
    mcp.run()  # uses stdio: the client starts this file and talks to it directly
