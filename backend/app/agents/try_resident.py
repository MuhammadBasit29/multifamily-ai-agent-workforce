"""Chat with the Resident agent from the terminal and watch every step.

Run:  uv run python -m app.agents.try_resident
Uses whatever LLM_PROVIDER is set in .env (mock or a real model).
"""

import asyncio

from app.agents.resident import build_resident_graph, run_resident_agent
from app.data.seed import seed
from app.llm.client import get_llm

EXAMPLES = [
    ("204", "Water is dripping from the ceiling near the light switch"),
    ("301", "The dishwasher is not draining at all"),
    ("103", "It smells kind of weird near the water heater, probably nothing"),
    ("101", "something broke"),
]


async def main() -> None:
    seed()
    llm = get_llm()
    print(f"LLM: {llm.name}\n")
    print("Graph structure (paste into mermaid.live to see it):")
    print(build_resident_graph(llm).get_graph().draw_mermaid())

    for unit_id, message in EXAMPLES:
        print(f"\nUnit {unit_id}: {message!r}")
        result = await run_resident_agent(unit_id, message, llm)
        for e in result["events"]:
            print(f"   [{e.type}] {e.name} {e.detail if e.detail else ''}")
        print(f"   Reply: {result['reply']}")


if __name__ == "__main__":
    asyncio.run(main())
