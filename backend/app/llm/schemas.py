"""Structured outputs: the exact shapes we require the LLM to return.

Instead of parsing free text, we ask the LLM to fill in a Pydantic model.
Literal types restrict each field to a fixed set of values.
"""

from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["plumbing", "electrical", "hvac", "appliance", "pest", "other"]
UrgencyLevel = Literal["emergency", "urgent", "routine"]


class MaintenanceTriage(BaseModel):
    """How the Resident agent classifies a maintenance request."""

    category: Category
    urgency: UrgencyLevel
    needs_more_info: bool = Field(description="True if the request is too vague to act on safely.")
    follow_up_question: str | None = Field(
        default=None, description="One short question to ask if needs_more_info is true."
    )
    reasoning: str = Field(description="One sentence explaining the classification.")
