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


class ScopeCheck(BaseModel):
    """Is a message something the leasing assistant should handle?"""

    on_topic: bool = Field(
        description="True if the message is about renting at the community: units, tours, "
        "policies, fees, amenities, applications, or greetings and small talk around that."
    )
    reason: str = Field(description="One short sentence.")
