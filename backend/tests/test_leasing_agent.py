"""Leasing agent tests, using the deterministic MockAdkLlm inside real Google ADK."""

import pytest

from app.agents.leasing import LeasingAgent
from app.agents.mock_adk_llm import MockAdkLlm
from app.data.seed import seed


@pytest.fixture(autouse=True)
def fresh_db():
    seed()


@pytest.fixture
def agent():
    return LeasingAgent(model=MockAdkLlm())


def tools_called(result: dict) -> list[str]:
    return [e.name for e in result["events"] if e.type == "tool_call"]


async def test_policy_question_uses_search_and_cites_source(agent):
    result = await agent.chat("s1", "How much is the pet fee?")
    assert tools_called(result) == ["search_policies"]
    assert "$300" in result["reply"]
    assert "[Source: pets.md > Pet fees]" in result["reply"]


async def test_unit_question_lists_units(agent):
    result = await agent.chat("s2", "Do you have any 3 bedroom units available?")
    assert tools_called(result) == ["list_available_units"]
    assert "Unit 203" in result["reply"]


async def test_unknown_topic_does_not_guess(agent):
    result = await agent.chat("s3", "Do you have a rooftop bar?")
    assert "couldn't find" in result["reply"]
    assert "[Source" not in result["reply"]


async def test_tool_refusal_is_returned_to_the_llm_not_raised():
    from app.agents.leasing import book_tour

    result = await book_tour("203", "Sam", "2026-12-20T14:00:00+00:00")  # a Sunday
    assert "closed on Sundays" in result["error"]
