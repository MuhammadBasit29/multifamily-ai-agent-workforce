"""Compare the mock and a real model on the same messages.

Run:  uv run python -m app.llm.try_llm
(Uses the real model only if LLM_PROVIDER=litellm and an API key are set in .env.)
"""

from app.llm.client import MockLLM, get_llm
from app.llm.schemas import MaintenanceTriage

SYSTEM = (
    "You triage apartment maintenance requests. Classify the category and urgency. "
    "emergency = risk to safety or major property damage (gas, fire, flooding, water near "
    "electricity, no heat in freezing weather). urgent = fix within 24 hours. "
    "routine = can wait a few days. If the message is too vague, set needs_more_info."
)

MESSAGES = [
    "I smell gas in my kitchen near the stove",
    "Water is dripping from the ceiling near the light switch",
    "My kitchen sink is leaking under the cabinet",
    "It smells kind of weird near the water heater, probably nothing",
    "something broke",
]


def main() -> None:
    models = [MockLLM()]
    real = get_llm()
    if real.name != "mock":
        models.append(real)

    for message in MESSAGES:
        print(f"\n{message!r}")
        for model in models:
            r = model.structured(SYSTEM, message, MaintenanceTriage)
            print(
                f"  {model.name:>28}: {r.category:<10} {r.urgency:<9} more_info={r.needs_more_info}"
            )


if __name__ == "__main__":
    main()
