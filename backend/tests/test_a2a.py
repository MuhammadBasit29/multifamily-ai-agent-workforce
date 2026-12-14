"""A2A protocol tests: the Leasing agent is reachable as an A2A server."""

import httpx

from app.a2a.link import LEASING_BASE_URL, build_leasing_a2a_app, leasing_link
from app.agents.mock_adk_llm import MockAdkLlm
from app.data.seed import seed


async def test_leasing_publishes_an_agent_card():
    app = build_leasing_a2a_app(MockAdkLlm())
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url=LEASING_BASE_URL) as http:
            card = (await http.get("/.well-known/agent-card.json")).json()
    assert card["name"] == "leasing_agent"
    skill_names = {s["name"] for s in card["skills"]}
    assert {"search_policies", "list_available_units", "book_tour"} <= skill_names


async def test_send_message_over_a2a():
    seed()
    async with leasing_link(model=MockAdkLlm()) as leasing:
        reply = await leasing.send("How much is the pet fee?")
    assert "$300" in reply
