"""Guardrail tests. Each case comes from a real failure or a known risk."""

import pytest

from app.agents.resident import run_resident_agent
from app.data.seed import seed
from app.guardrails.pii import redact_pii
from app.llm.client import MockLLM
from app.tools import property_tools as tools
from app.tools.property_tools import ToolError


@pytest.fixture(autouse=True)
def fresh_db():
    seed()


# ---- PII ----


def test_ssn_and_card_are_redacted():
    text, found = redact_pii("My SSN is 123-45-6789 and card 4111 1111 1111 1111")
    assert "123-45-6789" not in text and "4111" not in text
    assert set(found) == {"ssn", "card_number"}


def test_random_long_numbers_are_not_treated_as_cards():
    text, found = redact_pii("My confirmation code is 1234567890123")
    assert found == [] and "1234567890123" in text


async def test_resident_agent_never_stores_pii():
    result = await run_resident_agent(
        "204", "Sink is leaking, my card is 4111 1111 1111 1111 for any charges", MockLLM()
    )
    assert "4111" not in result["work_order"]["description"]
    assert result["events"][0].name == "pii_redacted"


# ---- Business rules in tools (failure #11 from manual testing) ----


def test_no_tours_on_sunday():
    with pytest.raises(ToolError, match="closed on Sundays"):
        tools.book_tour("203", "Sam", "2026-12-20T14:00:00+00:00")  # a Sunday


def test_no_tours_outside_hours():
    with pytest.raises(ToolError, match="9 AM to 6 PM"):
        tools.book_tour("203", "Sam", "2026-12-15T20:00:00+00:00")


def test_no_tours_in_the_past():
    with pytest.raises(ToolError, match="in the past"):
        tools.book_tour("203", "Sam", "2026-12-01T15:00:00+00:00")
