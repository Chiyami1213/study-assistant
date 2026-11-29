"""Phase 7 on the Calendar page: the study timer bar, start and log buttons, how much of a session was used, and suggested estimates."""
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pytest

from core import crud
from planner import service, session_store as ss, store, task_store as ts, timeutil, track_store as tr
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
    return crud.add_course("AE 6765", "Kinetics", "Fall 2026", 0, "Active")


def due(days, hh=23, mm=59):
    return timeutil.to_utc(TODAY + timedelta(days=days), time(hh, mm), NY)




















