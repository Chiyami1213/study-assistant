"""The left panel of draggable blocks and the free time in the grid: drawing code, and what a drop does (rendered with Streamlit's test runner)."""
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pytest

from core import crud
from planner import commit_store as cs
from planner import freetime as F
from planner import service, session_store as ss, store, task_store as ts, timeutil
from planner.models import AwakeTimes
from planner import plan_grid as G
from planner import actions as planner_ui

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




# ---------- free time in the grid ----------
def test_free_items_are_clipped_to_the_day_and_labeled_with_their_length():
    tz = timeutil.zone(NY)
    day = date(2026, 9, 7)
    pieces = [(timeutil.to_utc(day, time(9), NY), timeutil.to_utc(day, time(10, 30), NY)),
              (timeutil.to_utc(day, time(23), NY), timeutil.to_utc(day + timedelta(days=1), time(1), NY)),
              (timeutil.to_utc(day, time(12), NY), timeutil.to_utc(day, time(12, 10), NY))]                 # 10 minutes: too small to show
    got = G.free_items(day, pieces, tz)
    assert [(i.kind, i.title, i.start, i.end) for i in got] == [("free", "1 h 30 min", 540, 630), ("free", "1 h", 23 * 60, 1440)]
    assert G.free_items(day + timedelta(days=2), pieces, tz) == []


def test_free_areas_are_drawn_behind_the_blocks_and_do_not_widen_the_grid():
    day = date(2026, 9, 7)
    free = {day: [G.Item("free", "2 h", 600, 720, "#7c6aff")]}
    html = G.grid_html([day], day, {day: [G.Item("class", "A", 600, 660, "#123456")]}, {}, set(), 6, 24, lambda c: c, None, free)
    assert html.index("wk-free") < html.index("wk-block") and ">2 h<" in html
    assert G.hour_range({day: [G.Item("free", "x", 0, 1440, "#1")]}) == (6, 24)               # free time never stretches the day


# ---------- the panel ----------




# ---------- dropping ----------
def test_how_long_a_dropped_study_session_is(seeded):
    big = ts.add_task("Big", seeded, "Project", due=due(5), estimate=600)
    small = ts.add_task("Small", seeded, "Quiz", due=due(5), estimate=45)
    tiny = ts.add_task("Tiny", seeded, "Other", due=due(5), estimate=10 if False else 20)
    assert planner_ui._drop_duration(big) == 120                                  # at most two hours
    assert planner_ui._drop_duration(small) == 45
    assert planner_ui._drop_duration(tiny) == 30                                   # at least the minimum block
    ss.add_session(small, due(1, 9, 0), due(1, 9, 45))
    assert planner_ui._drop_duration(small) == 30                                  # nothing left to plan: the minimum block












def test_a_weekly_time_that_makes_no_sense_is_refused_with_the_reason(seeded):
    assert "after it starts" in planner_ui.save_meeting("course", seeded, [1], time(12), time(11))
    assert planner_ui.save_meeting("course", seeded, [], time(9), time(10))
    assert crud.list_meetings(seeded) == []
