from types import SimpleNamespace

import pytest

from app.llm import client as llm_client
from app.llm.client import LiteLLMClient, MockLLM, get_llm
from app.llm.schemas import MaintenanceTriage


@pytest.mark.parametrize(
    ("message", "category", "urgency"),
    [
        ("I smell gas in my kitchen near the stove", "appliance", "emergency"),
        ("Water is dripping from the ceiling near the light switch", "electrical", "emergency"),
        ("My kitchen sink is leaking under the cabinet", "plumbing", "urgent"),
        ("The dishwasher is not draining at all", "appliance", "routine"),
        ("I keep seeing roaches in the bathroom", "pest", "routine"),
    ],
)
def test_mock_triage_rules(message, category, urgency):
    result = MockLLM().structured("", message, MaintenanceTriage)
    assert (result.category, result.urgency) == (category, urgency)


def test_mock_asks_follow_up_for_vague_messages():
    result = MockLLM().structured("", "something broke", MaintenanceTriage)
    assert result.needs_more_info
    assert result.follow_up_question


def test_get_llm_defaults_to_mock(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert get_llm().name == "mock"


def _fake_response(content: str):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def test_litellm_client_retries_after_invalid_json(monkeypatch):
    """No real API call: we replace litellm.completion with a fake."""
    replies = iter(
        [
            '{"category": "plumbing", "urgency": "super urgent"}',  # invalid
            (  # valid
                '{"category": "plumbing", "urgency": "urgent", "needs_more_info": false, '
                '"reasoning": "Leak under sink."}'
            ),
        ]
    )
    calls = []

    def fake_completion(**kwargs):
        calls.append(kwargs)
        return _fake_response(next(replies))

    monkeypatch.setattr(llm_client.litellm, "completion", fake_completion)
    result = LiteLLMClient("gemini/fake").structured("sys", "sink leaking", MaintenanceTriage)

    assert result.urgency == "urgent"
    assert len(calls) == 2  # first answer was rejected, second accepted
