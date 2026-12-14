"""Talk to the MCP server the same way an agent will.

Run:  uv run python -m app.tools.try_mcp
"""

import asyncio
import json

from fastmcp import Client

from app.data.seed import seed
from app.tools.mcp_server import mcp


async def main() -> None:
    seed()
    async with Client(mcp) as client:
        print("Tools the agent will see:\n")
        for tool in await client.list_tools():
            print(f"- {tool.name}: {tool.description.splitlines()[0]}")

        print("\nCalling find_tech_slots(category='plumbing'):")
        result = await client.call_tool("find_tech_slots", {"category": "plumbing"})
        print(json.dumps(json.loads(result.content[0].text), indent=2))

        print("\nCalling create_work_order with a bad urgency (the agent gets a helpful error):")
        result = await client.call_tool(
            "create_work_order",
            {
                "unit_id": "204",
                "category": "plumbing",
                "urgency": "super urgent",
                "description": "Leak",
            },
            raise_on_error=False,
        )
        print(result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
