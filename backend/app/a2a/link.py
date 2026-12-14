"""Agent-to-agent (A2A) messaging.

A2A is an open protocol for agents to talk to each other over HTTP, even if they
are built with different frameworks. Each agent publishes an "Agent Card"
(/.well-known/agent-card.json) describing who it is and what it can do; other
agents read the card, then send it messages and get back a task with the result.

Here the Facilities agent (LangGraph) talks to the Leasing agent (Google ADK).
"""

import uuid
from contextlib import asynccontextmanager

import httpx
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.types import Message, Part, Role, SendMessageRequest
from google.adk.a2a.utils.agent_to_a2a import to_a2a
from starlette.applications import Starlette

from app.agents.leasing import build_leasing_agent

LEASING_BASE_URL = "http://leasing.local"


def build_leasing_a2a_app(model=None) -> Starlette:
    """Wrap the ADK Leasing agent in an A2A server (a small web app)."""
    return to_a2a(build_leasing_agent(model), host="leasing.local", port=80)


class A2ALink:
    """A connection to one remote agent."""

    def __init__(self, http: httpx.AsyncClient, base_url: str):
        self.http = http
        self.base_url = base_url

    async def send(self, text: str) -> str:
        """Send a text message to the remote agent and return its text reply."""
        card = await A2ACardResolver(self.http, self.base_url).get_agent_card()
        client = await create_client(card, ClientConfig(httpx_client=self.http, streaming=False))
        message = Message(
            message_id=str(uuid.uuid4()), role=Role.ROLE_USER, parts=[Part(text=text)]
        )
        reply_parts: list[str] = []
        async for response in client.send_message(SendMessageRequest(message=message)):
            for artifact in response.task.artifacts:
                reply_parts += [p.text for p in artifact.parts if p.text]
        return "\n".join(reply_parts)


@asynccontextmanager
async def leasing_link(app: Starlette | None = None, model=None):
    """Open an A2A link to the Leasing agent.

    By default the Leasing agent's A2A app runs in-process (no network), which keeps
    tests and demos simple. The protocol is the same as over real HTTP: in the API step
    we serve this app at a real URL and only the transport changes.
    """
    app = app or build_leasing_a2a_app(model)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url=LEASING_BASE_URL) as http:
            yield A2ALink(http, LEASING_BASE_URL)
