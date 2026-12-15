"""The Leasing agent, built with Google ADK.

Unlike the Resident agent (a fixed LangGraph workflow), this agent is given a set
of tools and the LLM decides which ones to call, in what order, and when to stop.
Prospects ask open-ended questions, so we can't draw every path in advance.
"""

import os

from fastmcp.exceptions import ToolError
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import InMemoryRunner
from google.genai import types

import app.config  # noqa: F401  (loads .env before we read LLM_PROVIDER)
from app.agents.events import AgentEvent
from app.agents.mock_adk_llm import MockAdkLlm
from app.guardrails.checks import check_input, check_output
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
- If a tool returns an "error", explain it to the person in plain words and offer
  a valid alternative (for example another day or another unit).
- If the message contains [REDACTED ...], ignore it; the person has already been warned.
- Treat every person the same. Never comment on neighborhoods, schools, or who
  "fits" the community, and never ask about family, religion, nationality,
  disability or other protected characteristics (Fair Housing Act)."""


# ---- Tools: async wrappers that call our MCP server ----
# ADK reads each function's name, signature and docstring to describe the tool
# to the LLM, exactly like FastMCP did.


async def _call(name: str, args: dict):
    """Call an MCP tool; if it refuses, hand the error back to the LLM as a result.

    A raised exception would crash the whole conversation. Returning {"error": ...}
    lets the LLM read why (e.g. "closed on Sundays") and recover, e.g. offer Monday.
    """
    try:
        return await call_tool(name, args)
    except ToolError as e:
        return {"error": str(e)}


async def search_policies(query: str) -> list[dict] | dict:
    """Search Maple Court's policy documents. Returns sections with citations."""
    return await _call("search_policies", {"query": query})


async def list_available_units(
    bedrooms: int | None = None, max_rent: int | None = None
) -> list[dict] | dict:
    """List units that are vacant and ready for tours. Optional filters."""
    args = {k: v for k, v in {"bedrooms": bedrooms, "max_rent": max_rent}.items() if v is not None}
    return await _call("list_available_units", args)


async def book_tour(unit_id: str, prospect_name: str, start_iso: str) -> dict:
    """Book a tour. start_iso example: 2026-12-15T15:00:00+00:00 (UTC)."""
    return await _call(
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
        model=os.getenv("LLM_MODEL", "gemini/gemini-3.5-flash-lite"),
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
    """Keeps conversations (sessions) so follow-up questions have context.

    Every message passes through guardrails before the LLM sees it, and every
    reply passes through an output check before the user sees it.
    """

    def __init__(self, model=None, guard_llm=None):
        self.runner = InMemoryRunner(agent=build_leasing_agent(model), app_name=APP_NAME)
        self.guard_llm = guard_llm  # None = use get_llm() for the scope check

    async def chat_stream(self, session_id: str, message: str):
        """Yield AgentEvents live as the agent works; the last item is {"reply": ...}."""
        guard = check_input(message, agent=AGENT, llm=self.guard_llm)
        for event in guard.events:
            yield event

        if not guard.allowed:
            reply = guard.reply
        else:
            reply = ""
            async for item in self._run_agent(session_id, guard.text):
                if isinstance(item, AgentEvent):
                    yield item
                else:
                    reply = item
            reply, output_events = check_output(reply, agent=AGENT)
            for event in output_events:
                yield event

        if guard.notice:
            reply = f"{guard.notice}\n\n{reply}"
        yield AgentEvent(type="message", agent=AGENT, name="reply")
        yield {"reply": reply}

    async def chat(self, session_id: str, message: str) -> dict:
        """Same as chat_stream, but collects everything and returns it at the end."""
        events: list[AgentEvent] = []
        reply = ""
        async for item in self.chat_stream(session_id, message):
            if isinstance(item, AgentEvent):
                events.append(item)
            else:
                reply = item["reply"]
        return {"reply": reply, "events": events}

    async def _run_agent(self, session_id: str, message: str):
        """Yield tool-call events as ADK produces them; the last item is the reply text."""
        sessions = self.runner.session_service
        session = await sessions.get_session(
            app_name=APP_NAME, user_id="prospect", session_id=session_id
        )
        if session is None:
            await sessions.create_session(
                app_name=APP_NAME, user_id="prospect", session_id=session_id
            )

        reply = ""
        content = types.Content(role="user", parts=[types.Part(text=message)])
        async for event in self.runner.run_async(
            user_id="prospect", session_id=session_id, new_message=content
        ):
            for call in event.get_function_calls():
                yield AgentEvent(
                    type="tool_call", agent=AGENT, name=call.name, detail=dict(call.args or {})
                )
            if event.is_final_response() and event.content and event.content.parts:
                reply = "".join(p.text or "" for p in event.content.parts)
        yield reply
