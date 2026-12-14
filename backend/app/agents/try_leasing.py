"""Chat with the Leasing agent in the terminal. Type 'quit' to stop.

Run:  uv run python -m app.agents.try_leasing
Uses whatever LLM_PROVIDER is set in .env (mock or a real model).
"""

import asyncio

from app.agents.leasing import LeasingAgent
from app.data.seed import seed


async def main() -> None:
    seed()
    agent = LeasingAgent()
    print(f"Model: {agent.runner.agent.model}\n")
    print("Leasing agent ready. Try: 'Do you allow dogs?', 'Show me 1 bedroom units',")
    print("'Book a tour of unit 203 for Sam on 2026-12-15 at 15:00 UTC'.\n")
    while True:
        message = input("You: ").strip()
        if message.lower() in {"quit", "exit", ""}:
            break
        try:
            result = await agent.chat("terminal", message)
        except Exception as e:  # noqa: BLE001  top-level chat loop: report any failure, keep running
            print(
                f"Agent: Sorry, I'm having trouble right now ({type(e).__name__}). "
                "Please try again.\n"
            )
            continue
        for e in result["events"]:
            if e.type == "tool_call":
                print(f"   [tool] {e.name}({e.detail})")
        print(f"Agent: {result['reply']}\n")


if __name__ == "__main__":
    asyncio.run(main())
