"""Tools the agents can use to act on Maple Court's data.

These are plain Python functions. They don't know anything about LLMs.
The MCP server (mcp_server.py) exposes them to agents in a standard way.

Design rules for good agent tools:
  1. Clear names and docstrings: the LLM reads them to decide what to call.
  2. Small, specific inputs with types.
  3. Return plain JSON-friendly dicts.
  4. Fail with helpful messages the LLM can recover from.
"""

from datetime import datetime

from fastmcp.exceptions import ToolError as MCPToolError
from sqlmodel import col, select

from app.data.db import get_session
from app.data.models import (
    Resident,
    Technician,
    TechSlot,
    Tour,
    Unit,
    UnitStatus,
    Urgency,
    WorkOrder,
    WorkOrderStatus,
)
from app.data.seed import DEMO_TODAY

TOUR_OPEN_HOUR, TOUR_CLOSE_HOUR = 9, 18  # tours run 9 AM to 6 PM (UTC)
CATEGORY_TO_SKILL = {
    "plumbing": "plumbing",
    "electrical": "electrical",
    "hvac": "hvac",
    "appliance": "general",
    "pest": "general",
    "other": "general",
}


class ToolError(MCPToolError):
    """An error message written for the LLM, so it can fix its next call.

    It extends FastMCP's ToolError, so the MCP server treats it as an expected
    error: it sends the message to the agent instead of crashing.
    """


def get_resident_by_unit(unit_id: str) -> dict:
    """Look up the resident who lives in a unit. Example unit_id: "204"."""
    with get_session() as s:
        resident = s.exec(select(Resident).where(Resident.unit_id == unit_id)).first()
        if resident is None:
            raise ToolError(f"No resident found in unit {unit_id}. Check the unit number.")
        return {
            "name": resident.name,
            "unit_id": resident.unit_id,
            "email": resident.email,
            "balance_due": resident.balance_due,
        }


def list_available_units(bedrooms: int | None = None, max_rent: int | None = None) -> list[dict]:
    """List vacant units that are ready for tours. Optional filters: bedrooms, max_rent."""
    with get_session() as s:
        query = select(Unit).where(Unit.status == UnitStatus.VACANT_READY)
        if bedrooms is not None:
            query = query.where(Unit.bedrooms == bedrooms)
        if max_rent is not None:
            query = query.where(Unit.rent <= max_rent)
        units = s.exec(query.order_by(Unit.rent)).all()
        return [u.model_dump(mode="json") for u in units]


def create_work_order(unit_id: str, category: str, urgency: str, description: str) -> dict:
    """Create a maintenance work order.

    category: plumbing, electrical, hvac, appliance, pest or other
    urgency: emergency, urgent or routine
    """
    if category not in CATEGORY_TO_SKILL:
        raise ToolError(
            f"Unknown category '{category}'. Use one of: {', '.join(CATEGORY_TO_SKILL)}."
        )
    try:
        urgency_value = Urgency(urgency)
    except ValueError:
        raise ToolError("Urgency must be one of: emergency, urgent, routine.") from None

    with get_session() as s:
        if s.get(Unit, unit_id) is None:
            raise ToolError(f"Unit {unit_id} does not exist.")
        wo = WorkOrder(
            unit_id=unit_id, category=category, urgency=urgency_value, description=description
        )
        s.add(wo)
        s.commit()
        s.refresh(wo)
        return wo.model_dump(mode="json")


def find_tech_slots(category: str, limit: int = 3) -> list[dict]:
    """Find the earliest free technician slots with the right skill for a repair category."""
    skill = CATEGORY_TO_SKILL.get(category)
    if skill is None:
        raise ToolError(f"Unknown category '{category}'.")
    with get_session() as s:
        rows = s.exec(
            select(TechSlot, Technician)
            .join(Technician, TechSlot.technician_id == Technician.id)
            .where(Technician.skill == skill, col(TechSlot.booked).is_(False))
            .order_by(TechSlot.start)
            .limit(limit)
        ).all()
        return [
            {
                "slot_id": slot.id,
                "technician": tech.name,
                "skill": tech.skill,
                "start": slot.start.isoformat(),
            }
            for slot, tech in rows
        ]


def book_tech_slot(work_order_id: int, slot_id: int) -> dict:
    """Assign a technician slot to a work order and mark the order as scheduled."""
    with get_session() as s:
        wo = s.get(WorkOrder, work_order_id)
        slot = s.get(TechSlot, slot_id)
        if wo is None:
            raise ToolError(f"Work order {work_order_id} does not exist.")
        if slot is None:
            raise ToolError(f"Slot {slot_id} does not exist. Call find_tech_slots first.")
        if slot.booked:
            raise ToolError(f"Slot {slot_id} is already booked. Call find_tech_slots again.")
        slot.booked = True
        wo.slot_id = slot.id
        wo.status = WorkOrderStatus.SCHEDULED
        s.add_all([slot, wo])
        s.commit()
        return {"work_order_id": wo.id, "status": wo.status.value, "start": slot.start.isoformat()}


def list_work_orders(status: str | None = None) -> list[dict]:
    """List work orders, optionally filtered by status (open, scheduled, pending_approval, done)."""
    with get_session() as s:
        query = select(WorkOrder)
        if status is not None:
            query = query.where(WorkOrder.status == WorkOrderStatus(status))
        return [wo.model_dump(mode="json") for wo in s.exec(query).all()]


def book_tour(unit_id: str, prospect_name: str, start_iso: str) -> dict:
    """Book a tour of a vacant, tour-ready unit. start_iso example: 2026-12-15T15:00:00+00:00"""
    try:
        start = datetime.fromisoformat(start_iso)
    except ValueError:
        raise ToolError(
            "start_iso must be an ISO date-time, e.g. 2026-12-15T15:00:00+00:00"
        ) from None
    if start.tzinfo is None:
        raise ToolError("start_iso must include a timezone, e.g. +00:00 for UTC.")
    # Business rules from leasing.md, enforced in code (not just written in a document).
    if start.date() < DEMO_TODAY:
        raise ToolError(f"Tours can't be booked in the past. Today is {DEMO_TODAY}.")
    if start.weekday() == 6:
        raise ToolError(
            "The leasing office is closed on Sundays. "
            "Tours are Monday to Saturday, 9 AM to 6 PM (UTC)."
        )
    if not (TOUR_OPEN_HOUR <= start.hour < TOUR_CLOSE_HOUR):
        raise ToolError("Tours run from 9 AM to 6 PM (UTC). Please pick a time in that window.")

    with get_session() as s:
        unit = s.get(Unit, unit_id)
        if unit is None or unit.status != UnitStatus.VACANT_READY:
            raise ToolError(
                f"Unit {unit_id} is not available for tours. "
                "Call list_available_units to see options."
            )
        tour = Tour(unit_id=unit_id, prospect_name=prospect_name, start=start)
        s.add(tour)
        s.commit()
        s.refresh(tour)
        return {"tour_id": tour.id, "unit_id": unit_id, "start": start.isoformat()}


def search_policies(query: str) -> list[dict]:
    """Search Maple Court's policy documents (pets, fees, parking, amenities, leasing).

    Returns the most relevant sections with a citation. Answer questions ONLY from
    these results. An empty list means the policies don't cover the question.
    """
    from app.rag.retriever import get_retriever  # imported here to keep startup fast

    return [
        {"citation": chunk.citation, "text": chunk.text, "score": round(score, 2)}
        for chunk, score in get_retriever().search(query)
    ]


def start_unit_turn(unit_id: str) -> dict:
    """Mark a unit as turning (being cleaned and repaired) after a resident moves out."""
    with get_session() as s:
        unit = s.get(Unit, unit_id)
        if unit is None:
            raise ToolError(f"Unit {unit_id} does not exist.")
        if unit.status == UnitStatus.VACANT_READY:
            raise ToolError(f"Unit {unit_id} is already ready for tours; no turn needed.")
        unit.status = UnitStatus.VACANT_TURNING
        s.add(unit)
        s.commit()
        return {"unit_id": unit_id, "status": unit.status.value}


def mark_unit_ready(unit_id: str, available_from: str) -> dict:
    """Mark a turning unit as ready for tours. available_from example: 2026-12-17"""
    with get_session() as s:
        unit = s.get(Unit, unit_id)
        if unit is None:
            raise ToolError(f"Unit {unit_id} does not exist.")
        if unit.status != UnitStatus.VACANT_TURNING:
            raise ToolError(
                f"Unit {unit_id} is '{unit.status.value}', not turning. "
                "Only turning units can be marked ready."
            )
        unit.status = UnitStatus.VACANT_READY
        unit.available_from = available_from
        s.add(unit)
        s.commit()
        return {"unit_id": unit_id, "status": unit.status.value, "available_from": available_from}
    # Two guardrails are already built in here. You can't double-book a technician slot, and you can't book a tour of an occupied unit.
    # The rules are enforced in code, not in the prompt. Never trust an LLM to follow business rules just because you asked it to; enforce
    #  them in the tools.
