"""MCP server: exposes Maple Court's tools to any MCP-compatible agent.

Run it:  uv run python -m app.tools.mcp_server
"""

from fastmcp import FastMCP

from app.tools import property_tools as t

mcp = FastMCP("maple-court-tools")

# Register each plain function as an MCP tool. FastMCP reads the function name,
# type hints and docstring to build the tool description the LLM sees.

for fn in [
    t.get_resident_by_unit,
    t.list_available_units,
    t.create_work_order,
    t.find_tech_slots,
    t.book_tech_slot,
    t.list_work_orders,
    t.book_tour,
    t.search_policies,
    t.start_unit_turn,
    t.mark_unit_ready,
]:
    mcp.tool(fn)

if __name__ == "__main__":
    mcp.run()
