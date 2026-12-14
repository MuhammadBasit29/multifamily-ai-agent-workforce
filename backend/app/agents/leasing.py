"""The Leasing agent, built with Google ADK.

Unlike the Resident agent (a fixed LangGraph workflow), this agent is given a set
of tools and the LLM decides which ones to call, in what order, and when to stop.
Prospects ask open-ended questions, so we can't draw every path in advance.
"""

import os

from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import InMemoryRunner
from google.genai import types

import app.config  # noqa: F401  (loads .env before we read LLM_PROVIDER)
from app.agents.events import AgentEvent
from app.agents.mock_adk_llm import MockAdkLlm
from app.tools.mcp_client import call_tool

AGENT = "leasing"
APP_NAME = "maple-court"

INSTRUCTION = """You are the leasing assistant for Maple Court Apartments.
You help prospective residents with questions about the community and available units.

Rules:
- For any question about policies, fees, pets, parking, amenities or leasing,
  call search_policies first and answer ONLY from what it returns.
- Cite the source of every policy fact like this: [Source: pets.md > Pet fees]
- If search_policies returns nothing relevant, say you don't have that information
  and suggest contacting the leasing office. Never guess.
- To show units, call list_available_units. To book a tour, you need the person's
  name, a unit that is available, and a date and time; then call book_tour.
  Times are in UTC.
- Treat every person the same. Never comment on neighborhoods, schools, or who
  "fits" the community, and never ask about family, religion, nationality,
  disability or other protected characteristics (Fair Housing Act)."""


# ---- Tools: async wrappers that call our MCP server ----
# ADK reads each function's name, signature and docstring to describe the tool
# to the LLM, exactly like FastMCP did.


async def search_policies(query: str) -> list[dict]:
    """Search Maple Court's policy documents. Returns sections with citations."""
    return await call_tool("search_policies", {"query": query})


async def list_available_units(
    bedrooms: int | None = None, max_rent: int | None = None
) -> list[dict]:
    """List units that are vacant and ready for tours. Optional filters."""
    args = {k: v for k, v in {"bedrooms": bedrooms, "max_rent": max_rent}.items() if v is not None}
    return await call_tool("list_available_units", args)


async def book_tour(unit_id: str, prospect_name: str, start_iso: str) -> dict:
    """Book a tour. start_iso example: 2026-12-15T15:00:00+00:00 (UTC)."""
    return await call_tool(
        "book_tour", {"unit_id": unit_id, "prospect_name": prospect_name, "start_iso": start_iso}
    )


def _model():
    if os.getenv("LLM_PROVIDER", "mock") == "mock":
        return MockAdkLlm()
    # LiteLlm lets ADK use the same model (and API key) as the rest of the project.
    # Extra arguments are passed straight to litellm, so we get the same
    # resilience as client.py: retries with backoff, then fallback models.
    fallbacks = [m.strip() for m in os.getenv("LLM_FALLBACK_MODELS", "").split(",") if m.strip()]
    return LiteLlm(
        model=os.getenv("LLM_MODEL", "gemini/gemini-2.5-flash"),
        num_retries=3,
        fallbacks=fallbacks or None,
    )


def build_leasing_agent(model=None) -> LlmAgent:
    return LlmAgent(
        name="leasing_agent",
        model=model or _model(),
        instruction=INSTRUCTION,
        tools=[search_policies, list_available_units, book_tour],
    )


class LeasingAgent:
    """Keeps conversations (sessions) so follow-up questions have context."""

    def __init__(self, model=None):
        self.runner = InMemoryRunner(agent=build_leasing_agent(model), app_name=APP_NAME)

    async def chat(self, session_id: str, message: str) -> dict:
        sessions = self.runner.session_service
        session = await sessions.get_session(
            app_name=APP_NAME, user_id="prospect", session_id=session_id
        )
        if session is None:
            await sessions.create_session(
                app_name=APP_NAME, user_id="prospect", session_id=session_id
            )

        events: list[AgentEvent] = []
        reply = ""
        content = types.Content(role="user", parts=[types.Part(text=message)])
        async for event in self.runner.run_async(
            user_id="prospect", session_id=session_id, new_message=content
        ):
            for call in event.get_function_calls():
                events.append(
                    AgentEvent(
                        type="tool_call", agent=AGENT, name=call.name, detail=dict(call.args or {})
                    )
                )
            if event.is_final_response() and event.content and event.content.parts:
                reply = "".join(p.text or "" for p in event.content.parts)

        events.append(AgentEvent(type="message", agent=AGENT, name="reply"))
        return {"reply": reply, "events": events}
