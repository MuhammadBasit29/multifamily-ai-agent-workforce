"""Fill the database with a fictional community: Maple Court Apartments.

Run with:  uv run python -m app.data.seed
The data is fixed (no randomness), so every run produces the same database.
That makes tests and evals repeatable.
"""

from datetime import UTC, date, datetime, time, timedelta

from sqlmodel import SQLModel

from app.data.db import create_tables, engine, get_session
from app.data.models import (
    Resident,
    Technician,
    TechSlot,
    Unit,
    UnitStatus,
    Urgency,
    WorkOrder,
    WorkOrderStatus,
)

UNITS = [
    # id, beds, baths, sqft, rent, floor, status, available_from
    ("101", 1, 1.0, 680, 1150, 1, UnitStatus.OCCUPIED, None),
    ("102", 1, 1.0, 680, 1175, 1, UnitStatus.VACANT_READY, "2027-01-02"),
    ("103", 2, 2.0, 1020, 1525, 1, UnitStatus.OCCUPIED, None),
    ("104", 2, 1.0, 950, 1450, 1, UnitStatus.VACANT_TURNING, "2027-01-15"),
    ("201", 1, 1.0, 700, 1195, 2, UnitStatus.OCCUPIED, None),
    ("202", 2, 2.0, 1040, 1575, 2, UnitStatus.NOTICE, "2027-02-01"),
    ("203", 3, 2.0, 1310, 1895, 2, UnitStatus.VACANT_READY, "2026-12-20"),
    ("204", 2, 2.0, 1040, 1560, 2, UnitStatus.OCCUPIED, None),
    ("301", 1, 1.0, 720, 1225, 3, UnitStatus.OCCUPIED, None),
    ("302", 2, 2.0, 1060, 1610, 3, UnitStatus.OCCUPIED, None),
    ("303", 3, 2.0, 1330, 1940, 3, UnitStatus.VACANT_TURNING, "2027-01-08"),
    ("304", 2, 2.0, 1060, 1595, 3, UnitStatus.OCCUPIED, None),
]

RESIDENTS = [
    # name, unit, balance_due
    ("Aisha Khan", "101", 0),
    ("Marcus Lee", "103", 0),
    ("Priya Patel", "201", 75),
    ("Daniel Ortiz", "202", 0),
    ("Emily Chen", "204", 0),
    ("Jamal Brooks", "301", 1560),
    ("Sofia Rossi", "302", 0),
    ("Noah Kim", "304", 0),
]

TECHNICIANS = [
    ("Luis Hernandez", "plumbing"),
    ("Grace Okafor", "electrical"),
    ("Tom Becker", "hvac"),
    ("Rina Sato", "general"),
]

# Fixed "today" so slots and evals never drift. Agents read this too.
# All times are stored in UTC; the UI converts to local time for display.
DEMO_TODAY = date(2026, 12, 14)
SLOT_HOURS = [9, 11, 14, 16]  # UTC hours


def _slots():
    for tech_id in range(1, len(TECHNICIANS) + 1):
        for day_offset in range(5):
            day = DEMO_TODAY + timedelta(days=day_offset)
            for hour in SLOT_HOURS:
                start = datetime.combine(day, time(hour), tzinfo=UTC)
                yield TechSlot(technician_id=tech_id, start=start)


def seed() -> None:
    SQLModel.metadata.drop_all(engine)  # start clean every time
    create_tables()

    with get_session() as s:
        for uid, beds, baths, sqft, rent, floor, status, avail in UNITS:
            s.add(
                Unit(
                    id=uid,
                    bedrooms=beds,
                    bathrooms=baths,
                    sqft=sqft,
                    rent=rent,
                    floor=floor,
                    status=status,
                    available_from=avail,
                )
            )
        s.commit()  # units must exist before rows that reference them

        for name, unit_id, balance in RESIDENTS:
            first = name.split()[0].lower()
            s.add(
                Resident(
                    name=name,
                    unit_id=unit_id,
                    email=f"{first}@example.com",
                    phone="555-0100",
                    balance_due=balance,
                )
            )

        for name, skill in TECHNICIANS:
            s.add(Technician(name=name, skill=skill))
        s.commit()

        s.add_all(list(_slots()))

        # One existing work order so the dashboard isn't empty
        s.add(
            WorkOrder(
                unit_id="301",
                category="appliance",
                urgency=Urgency.ROUTINE,
                description="Dishwasher not draining",
                status=WorkOrderStatus.OPEN,
            )
        )
        s.commit()

    print(
        f"Seeded Maple Court: {len(UNITS)} units, {len(RESIDENTS)} residents, "
        f"{len(TECHNICIANS)} technicians."
    )


if __name__ == "__main__":
    seed()
