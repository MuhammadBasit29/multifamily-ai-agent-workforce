"""Run a unit turn and watch the Facilities agent hand off to Leasing over A2A.

Run:  uv run python -m app.agents.try_facilities
"""

import asyncio

from app.agents.facilities import run_facilities_agent
from app.data.seed import seed
from app.tools import property_tools as tools


async def main() -> None:
    seed()
    unit_id = "202"  # resident gave notice
    print("Tour-ready units before:", [u["id"] for u in tools.list_available_units()])
    print(f"\nTurning unit {unit_id}...\n")

    result = await run_facilities_agent(unit_id)
    for e in result["events"]:
        if e.type == "handoff":
            print(f"   [handoff → {e.detail['to']} via {e.detail['protocol']}]")
            print(f"      sent:  {e.detail['message']}")
            print(f"      reply: {e.detail['reply']}")
            print(f"      confirmed: {e.detail['confirmed']}")
        else:
            print(f"   [{e.type}] {e.name} {e.detail or ''}")

    print(f"\n{result['summary']}")
    print("\nTour-ready units after:", [u["id"] for u in tools.list_available_units()])


if __name__ == "__main__":
    asyncio.run(main())
