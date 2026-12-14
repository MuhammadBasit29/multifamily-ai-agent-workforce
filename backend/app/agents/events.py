"""Agent events: a record of every step an agent takes.

The UI's live "agent activity" panel will show these, and evals will check them.
"""

from typing import Any, Literal

from pydantic import BaseModel

EventType = Literal["classification", "guardrail", "tool_call", "handoff", "message"]


class AgentEvent(BaseModel):
    type: EventType
    agent: str
    name: str
    detail: dict[str, Any] = {}
