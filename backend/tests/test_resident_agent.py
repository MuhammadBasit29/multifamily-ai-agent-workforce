"""Graph tests: run the real agent graph with the mock LLM.

Because the mock is deterministic, we can assert exactly which path the agent took.
"""

import pytest

from app.agents.resident import run_resident_agent
from app.data.seed import seed
from app.llm.client import MockLLM


@pytest.fixture(autouse=True)
def fresh_db():
    seed()


def step_names(result: dict) -> list[str]:
    return [e.name for e in result["events"]]


async def test_emergency_is_escalated_and_scheduled():
    result = await run_resident_agent(
        "204", "Water is dripping from the ceiling near the light switch", MockLLM()
    )

    assert result["escalated"] is True
    assert step_names(result) == [
        "triage",
        "human_escalation",
        "create_work_order",
        "find_tech_slots",
        "book_tech_slot",
        "reply",
    ]
    assert result["appointment"]["status"] == "scheduled"
    assert "911" in result["reply"]


async def test_routine_request_is_not_escalated():
    result = await run_resident_agent("301", "The dishwasher is not draining at all", MockLLM())

    assert "escalated" not in result
    assert "human_escalation" not in step_names(result)
    assert result["work_order"]["urgency"] == "routine"
    assert "booked for" in result["reply"]


async def test_vague_message_gets_follow_up_and_no_work_order():
    result = await run_resident_agent("101", "something broke", MockLLM())

    assert step_names(result) == ["triage", "follow_up"]
    assert "work_order" not in result
    assert result["reply"].endswith("?")


async def test_two_requests_get_different_slots():
    first = await run_resident_agent(
        "204", "My kitchen sink is leaking under the cabinet", MockLLM()
    )
    second = await run_resident_agent(
        "101", "My bathroom sink is leaking under the vanity", MockLLM()
    )
    assert first["appointment"]["start"] != second["appointment"]["start"]
