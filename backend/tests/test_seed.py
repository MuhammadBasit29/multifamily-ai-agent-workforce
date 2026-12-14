from sqlmodel import select

from app.data.db import get_session
from app.data.models import Resident, TechSlot, Unit, UnitStatus
from app.data.seed import seed


def test_seed_creates_expected_data():
    seed()
    with get_session() as s:
        units = s.exec(select(Unit)).all()
        residents = s.exec(select(Resident)).all()
        slots = s.exec(select(TechSlot)).all()

    assert len(units) == 12
    assert len(residents) == 8
    assert len(slots) == 4 * 5 * 4  # technicians x days x slots per day


def test_tour_ready_units_exist():
    seed()
    with get_session() as s:
        ready = s.exec(select(Unit).where(Unit.status == UnitStatus.VACANT_READY)).all()
    assert {u.id for u in ready} == {"102", "203"}


def test_every_resident_lives_in_a_real_unit():
    seed()
    with get_session() as s:
        unit_ids = {u.id for u in s.exec(select(Unit)).all()}
        for r in s.exec(select(Resident)).all():
            assert r.unit_id in unit_ids
