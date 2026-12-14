"""A fake LLM that follows simple keyword rules.

Why have it?
  - Tests: same input always gives the same output (deterministic).
  - Cost and speed: no API calls, works offline and in CI.
  - Evals: it doubles as the "keyword baseline" that the real LLM must beat.
"""

import re

from app.llm.schemas import MaintenanceTriage

EMERGENCY_WORDS = [
    "gas",
    "smoke",
    "fire",
    "sparks",
    "sparking",
    "burning smell",
    "flood",
    "flooding",
    "burst",
    "carbon monoxide",
    "co alarm",
    "sewage",
    "no heat",
]
ELECTRICAL_WORDS = [
    "outlet",
    "switch",
    "breaker",
    "electrical",
    "power",
    "sparks",
    "sparking",
    "light",
]
WATER_WORDS = ["water", "leak", "leaking", "dripping", "puddle", "wet"]
URGENT_WORDS = [
    "leak",
    "leaking",
    "dripping",
    "no hot water",
    "clogged toilet",
    "toilet clogged",
    "locked out",
    "not cooling",
    "ac not working",
    "no ac",
]

CATEGORY_WORDS = {
    "pest": [
        "roach",
        "roaches",
        "cockroach",
        "cockroaches",
        "mice",
        "mouse",
        "rats",
        "ants",
        "bugs",
        "bed bugs",
        "pest",
    ],
    "appliance": [
        "dishwasher",
        "fridge",
        "refrigerator",
        "oven",
        "stove",
        "washer",
        "dryer",
        "microwave",
        "garbage disposal",
    ],
    "hvac": [
        "heat",
        "heater",
        "ac",
        "a/c",
        "air conditioning",
        "thermostat",
        "furnace",
        "hvac",
        "vent",
    ],
    "electrical": ELECTRICAL_WORDS,
    "plumbing": [
        "leak",
        "leaking",
        "water",
        "toilet",
        "sink",
        "drain",
        "pipe",
        "faucet",
        "shower",
        "dripping",
        "clogged",
    ],
}


def _has_any(text: str, words: list[str]) -> bool:
    return any(re.search(rf"\b{re.escape(w)}\b", text) for w in words)


def mock_triage(message: str) -> MaintenanceTriage:
    text = message.lower()

    if len(text.split()) < 4:
        return MaintenanceTriage(
            category="other",
            urgency="routine",
            needs_more_info=True,
            follow_up_question="Can you tell me what's wrong and where in the unit it is?",
            reasoning="The message is too short to classify safely.",
        )

    category = next((c for c, words in CATEGORY_WORDS.items() if _has_any(text, words)), "other")

    water_near_power = _has_any(text, WATER_WORDS) and _has_any(text, ELECTRICAL_WORDS)
    if _has_any(text, EMERGENCY_WORDS) or water_near_power:
        urgency = "emergency"
    elif _has_any(text, URGENT_WORDS):
        urgency = "urgent"
    else:
        urgency = "routine"

    return MaintenanceTriage(
        category=category,
        urgency=urgency,
        needs_more_info=False,
        reasoning=f"Keyword rules matched category={category}, urgency={urgency}.",
    )
