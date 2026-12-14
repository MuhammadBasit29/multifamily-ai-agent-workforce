import json

import pytest
from fastmcp import Client

from app.data.seed import seed
from app.tools.mcp_server import mcp


@pytest.fixture(autouse=True)
def fresh_db():
    seed()


async def test_server_lists_all_tools():
    async with Client(mcp) as client:
        names = {tool.name for tool in await client.list_tools()}
    assert {"create_work_order", "find_tech_slots", "book_tour"} <= names


async def test_call_tool_through_mcp():
    async with Client(mcp) as client:
        result = await client.call_tool("list_available_units", {"bedrooms": 3})
    units = json.loads(result.content[0].text)
    assert units[0]["id"] == "203"
