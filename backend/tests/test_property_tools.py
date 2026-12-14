import pytest

from app.data.seed import seed
from app.tools import property_tools as tools
from app.tools.property_tools import ToolError


@pytest.fixture(autouse=True)
def fresh_db():
    """Reset the database before every test so tests don't affect each other."""
    seed()


def test_get_resident_by_unit():
    assert tools.get_resident_by_unit("204")["name"] == "Emily Chen"


def test_get_resident_unknown_unit_gives_helpful_error():
    with pytest.raises(ToolError, match="No resident found"):
        tools.get_resident_by_unit("999")


def test_list_available_units_with_filter():
    units = tools.list_available_units(bedrooms=3)
    assert [u["id"] for u in units] == ["203"]


def test_create_and_schedule_work_order():
    wo = tools.create_work_order("204", "plumbing", "urgent", "Kitchen sink leaking")
    slots = tools.find_tech_slots("plumbing")
    assert slots[0]["technician"] == "Luis Hernandez"

    booked = tools.book_tech_slot(wo["id"], slots[0]["slot_id"])
    assert booked["status"] == "scheduled"


def test_cannot_double_book_a_slot():
    wo1 = tools.create_work_order("204", "plumbing", "urgent", "Leak")
    wo2 = tools.create_work_order("101", "plumbing", "routine", "Slow drain")
    slot_id = tools.find_tech_slots("plumbing")[0]["slot_id"]
    tools.book_tech_slot(wo1["id"], slot_id)
    with pytest.raises(ToolError, match="already booked"):
        tools.book_tech_slot(wo2["id"], slot_id)


def test_invalid_urgency_is_rejected():
    with pytest.raises(ToolError, match="Urgency must be one of"):
        tools.create_work_order("204", "plumbing", "super urgent", "Leak")


def test_tour_only_for_ready_units():
    with pytest.raises(ToolError, match="not available for tours"):
        tools.book_tour("204", "Sam", "2026-12-15T15:00:00+00:00")
    tour = tools.book_tour("203", "Sam", "2026-12-15T15:00:00+00:00")
    assert tour["unit_id"] == "203"
