"""API tests: call the real FastAPI app in-process and read its event streams."""

import json

import httpx
import pytest

from app.api.main import app


@pytest.fixture
async def client():
    # Run the app's startup/shutdown (seed data, A2A app) around each test.
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
            yield c


async def read_stream(response: httpx.Response) -> list[dict]:
    """Parse Server-Sent Events: every 'data: {...}' line is one message."""
    messages = []
    async for line in response.aiter_lines():
        if line.startswith("data: "):
            messages.append(json.loads(line.removeprefix("data: ")))
    return messages


async def post_stream(client: httpx.AsyncClient, url: str, body: dict) -> list[dict]:
    async with client.stream("POST", url, json=body) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        return await read_stream(response)


async def test_health(client):
    response = await client.get("/health")
    assert response.json() == {"status": "ok", "llm": "mock"}


async def test_resident_chat_streams_steps_then_reply(client):
    messages = await post_stream(
        client,
        "/api/resident/chat",
        {"unit_id": "204", "message": "Water is dripping from the ceiling near the light switch"},
    )

    steps = [m["event"]["name"] for m in messages if m["type"] == "event"]
    assert steps[:2] == ["triage", "human_escalation"]
    assert messages[-1]["type"] == "done"
    assert "911" in messages[-1]["reply"]


async def test_leasing_chat_streams_tool_calls(client):
    messages = await post_stream(
        client, "/api/leasing/chat", {"session_id": "t1", "message": "How much is the pet fee?"}
    )
    tool_calls = [
        m["event"]["name"]
        for m in messages
        if m["type"] == "event" and m["event"]["type"] == "tool_call"
    ]
    assert tool_calls == ["search_policies"]
    assert "$300" in messages[-1]["reply"]


async def test_facilities_turn_updates_dashboard(client):
    before = (await client.get("/api/dashboard")).json()["units_tour_ready"]
    messages = await post_stream(client, "/api/facilities/turn", {"unit_id": "202"})
    assert any(m["type"] == "event" and m["event"]["type"] == "handoff" for m in messages)
    after = (await client.get("/api/dashboard")).json()["units_tour_ready"]
    assert after == before + 1


async def test_agent_failure_becomes_error_event_not_crash(client):
    # Unit 203 is already tour-ready, so the turn tool refuses.
    messages = await post_stream(client, "/api/facilities/turn", {"unit_id": "203"})
    assert messages[-1]["type"] == "error"


async def test_input_validation_rejects_empty_message(client):
    response = await client.post("/api/leasing/chat", json={"session_id": "t2", "message": ""})
    assert response.status_code == 422  # FastAPI validation error


async def test_leasing_agent_card_served_over_http(client):
    card = (await client.get("/a2a/leasing/.well-known/agent-card.json")).json()
    assert card["name"] == "leasing_agent"
