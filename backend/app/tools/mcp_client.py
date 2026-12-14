"""How agents call tools: through the MCP server, like any external agent would."""

from typing import Any

from fastmcp import Client

from app.tools.mcp_server import mcp


async def call_tool(name: str, arguments: dict[str, Any]) -> Any:
    """Call an MCP tool and return its result as plain Python data.

    Raises fastmcp's ToolError (with our helpful message) if the tool fails.
    """
    async with Client(mcp) as client:
        result = await client.call_tool(name, arguments)
    # .data is the tool's return value, already converted back to Python objects.
    # (Reading result.content[0].text would crash on empty results like [].)
    return result.data
