"""Facilities agent + A2A handoff tests (Leasing runs on the deterministic MockAdkLlm)."""

import pytest

from app.agents.facilities import run_facilities_agent
from app.agents.mock_adk_llm import MockAdkLlm
from app.data.seed import seed
from app.tools import property_tools as tools
from app.tools.property_tools import ToolError


@pytest.fixture(autouse=True)
def fresh_db():
    seed()


async def test_unit_turn_ends_with_confirmed_handoff_to_leasing():
    # Unit 202 has given notice; it is not tour-ready yet.
    assert "202" not in [u["id"] for u in tools.list_available_units()]

    result = await run_facilities_agent("202", leasing_model=MockAdkLlm())

    assert [e.name for e in result["events"]] == [
        "start_unit_turn",
        "book_tech_slot",
        "book_tech_slot",
        "mark_unit_ready",
        "a2a_to_leasing",
        "summary",
    ]
    handoff = next(e for e in result["events"] if e.type == "handoff")
    assert handoff.detail["protocol"] == "A2A"
    assert result["confirmed_by_leasing"] is True
    assert "Unit 202" in result["leasing_reply"]
    # The unit is now visible to prospects.
    assert "202" in [u["id"] for u in tools.list_available_units()]


def test_cannot_mark_an_occupied_unit_ready():
    with pytest.raises(ToolError, match="not turning"):
        tools.mark_unit_ready("204", "2026-12-20")


def test_cannot_turn_a_unit_that_is_already_ready():
    with pytest.raises(ToolError, match="already ready"):
        tools.start_unit_turn("203")
