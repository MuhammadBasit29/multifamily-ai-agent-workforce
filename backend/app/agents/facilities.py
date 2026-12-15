"""The Facilities agent: turns a unit after move-out, then hands it to Leasing.

A fixed LangGraph workflow (like the Resident agent), because a unit turn is a
known process with a set order:

    start_turn ──► schedule_turn_work ──► mark_ready ──► handoff_to_leasing ──► END

The last step is agent-to-agent: Facilities sends an A2A message to the Leasing
agent (a different framework, Google ADK), and checks Leasing confirmed the unit.
"""

import operator
from datetime import datetime, timedelta
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

import app.config  # noqa: F401  (loads .env and settings first)
from app.a2a.link import leasing_link
from app.agents.events import AgentEvent
from app.tools.mcp_client import call_tool

AGENT = "facilities"

# Standard turn checklist: each becomes a work order for a general technician.
TURN_TASKS = [
    "Move-out inspection and damage report",
    "Deep clean, touch-up paint and carpet clean",
]


class FacilitiesState(TypedDict, total=False):
    unit_id: str
    work_orders: list[dict]
    appointments: list[dict]
    available_from: str
    leasing_reply: str
    confirmed_by_leasing: bool
    summary: str
    events: Annotated[list[AgentEvent], operator.add]


def build_facilities_graph(leasing_model=None):
    """leasing_model: the model the Leasing agent uses (pass MockAdkLlm in tests)."""

    async def start_turn(state: FacilitiesState) -> dict[str, Any]:
        result = await call_tool("start_unit_turn", {"unit_id": state["unit_id"]})
        return {
            "events": [
                AgentEvent(type="tool_call", agent=AGENT, name="start_unit_turn", detail=result)
            ]
        }

    async def schedule_turn_work(state: FacilitiesState) -> dict[str, Any]:
        work_orders, appointments, events = [], [], []
        for task in TURN_TASKS:
            wo = await call_tool(
                "create_work_order",
                {
                    "unit_id": state["unit_id"],
                    "category": "other",
                    "urgency": "routine",
                    "description": f"Unit turn: {task}",
                },
            )
            slot = (await call_tool("find_tech_slots", {"category": "other", "limit": 1}))[0]
            booked = await call_tool(
                "book_tech_slot", {"work_order_id": wo["id"], "slot_id": slot["slot_id"]}
            )
            work_orders.append(wo)
            appointments.append({**booked, "technician": slot["technician"], "task": task})
            events.append(
                AgentEvent(
                    type="tool_call",
                    agent=AGENT,
                    name="book_tech_slot",
                    detail={"task": task, "start": booked["start"]},
                )
            )
        return {"work_orders": work_orders, "appointments": appointments, "events": events}

    async def mark_ready(state: FacilitiesState) -> dict[str, Any]:
        # Simulation: in production this runs when technicians close the work orders.
        # Here we fast-forward: the unit is ready the day after the last appointment.
        last = max(datetime.fromisoformat(a["start"]) for a in state["appointments"])
        available_from = (last + timedelta(days=1)).date().isoformat()
        result = await call_tool(
            "mark_unit_ready", {"unit_id": state["unit_id"], "available_from": available_from}
        )
        return {
            "available_from": available_from,
            "events": [
                AgentEvent(type="tool_call", agent=AGENT, name="mark_unit_ready", detail=result)
            ],
        }

    async def handoff_to_leasing(state: FacilitiesState) -> dict[str, Any]:
        unit_id = state["unit_id"]
        message = (
            f"Unit {unit_id} has finished its turn and is available for tours from "
            f"{state['available_from']}. Please confirm it is listed in available units."
        )
        async with leasing_link(model=leasing_model) as leasing:
            reply = await leasing.send(message)
        confirmed = f"Unit {unit_id}" in reply  # did Leasing actually see the unit?
        event = AgentEvent(
            type="handoff",
            agent=AGENT,
            name="a2a_to_leasing",
            detail={
                "to": "leasing",
                "protocol": "A2A",
                "message": message,
                "reply": reply,
                "confirmed": confirmed,
            },
        )
        return {"leasing_reply": reply, "confirmed_by_leasing": confirmed, "events": [event]}

    def summarize(state: FacilitiesState) -> dict[str, Any]:
        status = "confirmed" if state["confirmed_by_leasing"] else "NOT confirmed (needs review)"
        summary = (
            f"Unit {state['unit_id']} turn scheduled with "
            f"{len(state['appointments'])} jobs; ready from {state['available_from']}. "
            f"Leasing handoff {status}."
        )
        return {
            "summary": summary,
            "events": [AgentEvent(type="message", agent=AGENT, name="summary")],
        }

    graph = StateGraph(FacilitiesState)
    graph.add_node("start_turn", start_turn)
    graph.add_node("schedule_turn_work", schedule_turn_work)
    graph.add_node("mark_ready", mark_ready)
    graph.add_node("handoff_to_leasing", handoff_to_leasing)
    graph.add_node("summarize", summarize)
    graph.add_edge(START, "start_turn")
    graph.add_edge("start_turn", "schedule_turn_work")
    graph.add_edge("schedule_turn_work", "mark_ready")
    graph.add_edge("mark_ready", "handoff_to_leasing")
    graph.add_edge("handoff_to_leasing", "summarize")
    graph.add_edge("summarize", END)
    return graph.compile()


async def stream_facilities_agent(unit_id: str, leasing_model=None):
    """Yield each AgentEvent as its step finishes; the last item is the final state."""
    state: dict = {"unit_id": unit_id, "events": []}
    graph = build_facilities_graph(leasing_model)
    async for update in graph.astream(state, stream_mode="updates"):
        for node_output in update.values():
            for event in node_output.get("events", []):
                yield event
            for key, value in node_output.items():
                state[key] = state["events"] + value if key == "events" else value
    yield state


async def run_facilities_agent(unit_id: str, leasing_model=None) -> dict:
    result: dict = {}
    async for item in stream_facilities_agent(unit_id, leasing_model):
        if isinstance(item, dict):
            result = item
    return result
