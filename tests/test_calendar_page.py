"""Phase 6: the Calendar page with the planner (rendered with Streamlit's test runner on a temporary database)."""
from datetime import date, datetime, time, timedelta, timezone

from pathlib import Path

import pytest

from core import crud
from planner import commit_store as cs
from planner import service, session_store as ss, store, task_store as ts, timeutil
from planner.models import AwakeTimes

pytestmark = pytest.mark.usefixtures("fresh_data")
NY = "America/New_York"
TODAY = date.today()
APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture
def seeded():
    store.set_timezone(NY)
    store.set_term_dates(TODAY - timedelta(days=30), TODAY + timedelta(days=60), TODAY + timedelta(days=70))
    store.set_awake(AwakeTimes.uniform(time(8), time(22)))
    store.set_min_block(30)
    cid = crud.add_course("AE 6765", "Kinetics", "Fall 2026", 0, "Active")
    return cid


def due(days, hh=23, mm=59):
    return timeutil.to_utc(TODAY + timedelta(days=days), time(hh, mm), NY)


























