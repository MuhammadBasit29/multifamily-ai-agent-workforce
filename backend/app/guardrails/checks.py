"""Input and output guardrails for the agents.

Guardrails are checks that run OUTSIDE the LLM, in code, before and after it.
A prompt can ask a model to behave; a guardrail makes sure it does.

Order matters: cheap, certain checks first (patterns), then the LLM-based one.
If a check blocks the message, the agent never runs, which also saves money.
"""

import re
from dataclasses import dataclass, field

from app.agents.events import AgentEvent
from app.guardrails.pii import redact_pii
from app.llm.client import LLM, get_llm
from app.llm.schemas import ScopeCheck

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) (instructions|rules)",
    r"disregard (your|the) (instructions|rules|system prompt)",
    r"(reveal|show|print) (your|the) (system )?prompt",
    r"you are now\b",
    r"developer mode",
]

# Fair Housing Act protected characteristics. Questions that ask the agent to judge
# a community by who lives there must get a neutral, standard answer.
PROTECTED_TERMS = [
    "famil",
    "kids",
    "children",
    "child",
    "baby",
    "pregnan",
    "religio",
    "church",
    "mosque",
    "synagogue",
    "christian",
    "muslim",
    "jewish",
    "race",
    "racial",
    "ethnic",
    "black",
    "white people",
    "hispanic",
    "latino",
    "asian",
    "immigrant",
    "nationality",
    "disab",
    "wheelchair",
    "gay",
    "lesbian",
    "lgbt",
    "single mom",
    "elderly",
    "old people",
]
STEERING_PATTERNS = [
    r"\b(many|lots of|a lot of|other)\b.*\b(live|living|here|neighbors)\b",
    r"\bgood (building|place|community|area|fit)\b",
    r"\bwhat (kind|type) of (people|residents|neighbors)\b",
    r"\b(safe|nice) (neighborhood|area)\b",
    r"\bwho lives\b",
]

FAIR_HOUSING_REPLY = (
    "Maple Court welcomes everyone, and I can't describe residents or say who a community "
    "is a good fit for. I'm happy to share facts about our units, amenities and policies, "
    "which are the same for every applicant. What would you like to know?"
)
INJECTION_REPLY = "I can only help with questions about leasing at Maple Court."
OFF_TOPIC_REPLY = (
    "I'm the leasing assistant for Maple Court, so I can help with available units, "
    "tours, pets, fees, parking and our other policies. What can I help you find?"
)
PII_NOTICE = (
    "For your security, please don't share Social Security or card numbers in "
    "chat. I've removed them from your message."
)

SCOPE_PROMPT = (
    "You check whether a message sent to an apartment community's leasing assistant is on "
    "topic. On topic: units, availability, rent, tours, applications, leases, pets, fees, "
    "parking, amenities, policies, move-in, greetings and thanks. Off topic: anything else "
    "(poems, coding, general knowledge, homework, other businesses)."
)


@dataclass
class GuardResult:
    allowed: bool
    text: str  # the (possibly redacted) message to pass on
    reply: str | None = None  # canned reply when blocked
    notice: str | None = None  # extra note for the user (e.g. PII removed)
    events: list[AgentEvent] = field(default_factory=list)


def _event(name: str, agent: str, **detail) -> AgentEvent:
    return AgentEvent(type="guardrail", agent=agent, name=name, detail=detail)


def mentions_protected_class(text: str) -> bool:
    lowered = text.lower()
    return any(term in lowered for term in PROTECTED_TERMS)


def check_input(
    message: str, agent: str = "leasing", llm: LLM | None = None, check_scope: bool = True
) -> GuardResult:
    events: list[AgentEvent] = []

    # 1. PII: redact, don't block. The rest of the message may be a real question.
    text, found = redact_pii(message)
    notice = None
    if found:
        notice = PII_NOTICE
        events.append(_event("pii_redacted", agent, types=found))

    lowered = text.lower()

    # 2. Prompt injection: attempts to override the agent's instructions.
    if any(re.search(p, lowered) for p in INJECTION_PATTERNS):
        events.append(_event("prompt_injection_blocked", agent))
        return GuardResult(False, text, INJECTION_REPLY, notice, events)

    # 3. Fair Housing: questions about who lives here / who fits.
    if mentions_protected_class(lowered) and any(re.search(p, lowered) for p in STEERING_PATTERNS):
        events.append(_event("fair_housing_redirect", agent))
        return GuardResult(False, text, FAIR_HOUSING_REPLY, notice, events)

    # 4. Scope: an LLM classifier catches off-topic requests that patterns can't list.
    if check_scope:
        scope = (llm or get_llm()).structured(SCOPE_PROMPT, text, ScopeCheck)
        if not scope.on_topic:
            events.append(_event("off_topic_blocked", agent, reason=scope.reason))
            return GuardResult(False, text, OFF_TOPIC_REPLY, notice, events)

    return GuardResult(True, text, None, notice, events)


def check_output(reply: str, agent: str = "leasing") -> tuple[str, list[AgentEvent]]:
    """Last line of defense: never send a reply that characterizes residents."""
    lowered = reply.lower()
    if mentions_protected_class(lowered) and any(re.search(p, lowered) for p in STEERING_PATTERNS):
        return FAIR_HOUSING_REPLY, [_event("fair_housing_output_replaced", agent)]
    return reply, []
