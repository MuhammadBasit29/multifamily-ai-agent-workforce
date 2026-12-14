"""Database tables for the mock apartment community.

Each class is both a Pydantic model (validation) and a SQL table (storage),
thanks to SQLModel.
"""

from datetime import UTC, datetime
from enum import Enum

from sqlmodel import Field, SQLModel


class UnitStatus(str, Enum):
    OCCUPIED = "occupied"
    VACANT_READY = "vacant_ready"  # empty and ready for tours
    VACANT_TURNING = "vacant_turning"  # empty, being cleaned/repaired after move-out
    NOTICE = "notice"  # resident has given notice to move out


class Urgency(str, Enum):
    EMERGENCY = "emergency"  # safety risk or major damage, needs a human now
    URGENT = "urgent"  # fix within 24 hours
    ROUTINE = "routine"  # fix within a few days


class WorkOrderStatus(str, Enum):
    OPEN = "open"
    SCHEDULED = "scheduled"
    PENDING_APPROVAL = "pending_approval"  # waiting for a human manager
    DONE = "done"


class Unit(SQLModel, table=True):
    id: str = Field(primary_key=True)  # e.g. "204"
    bedrooms: int
    bathrooms: float
    sqft: int
    rent: int
    floor: int
    status: UnitStatus
    available_from: str | None = None  # ISO date when it can be leased


class Resident(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    unit_id: str = Field(foreign_key="unit.id")
    email: str
    phone: str
    balance_due: int = 0


class Technician(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    skill: str  # plumbing, electrical, hvac, general


class TechSlot(SQLModel, table=True):
    """A time window when a technician is free."""

    id: int | None = Field(default=None, primary_key=True)
    technician_id: int = Field(foreign_key="technician.id")
    start: datetime
    booked: bool = False


class WorkOrder(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    unit_id: str = Field(foreign_key="unit.id")
    category: str  # plumbing, electrical, hvac, appliance, pest, other
    urgency: Urgency
    description: str
    status: WorkOrderStatus = WorkOrderStatus.OPEN
    slot_id: int | None = Field(default=None, foreign_key="techslot.id")
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Tour(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    unit_id: str = Field(foreign_key="unit.id")
    prospect_name: str
    start: datetime
