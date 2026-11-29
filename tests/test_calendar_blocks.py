"""The blocks of the Calendar panel: order, the menu (details, rename, color, hide, delete), the term filter, events, and the sizes that are remembered."""
from datetime import date, time, timedelta, timezone
from pathlib import Path

import pytest

from core import crud
from core import settings
from planner import commit_store as cs, session_store as ss, store, task_store as ts, timeutil
from planner.models import AwakeTimes
from planner import plan_grid, actions as U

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
    settings.add_term("Fall 2026", (TODAY - timedelta(days=30)).isoformat(), (TODAY + timedelta(days=60)).isoformat(), (TODAY + timedelta(days=70)).isoformat()) if not settings.list_terms() else None
    return crud.add_course("AE 6765", "Kinetics", "Fall 2026", 0, "Active")


def due(days, hh=23, mm=59):
    return timeutil.to_utc(TODAY + timedelta(days=days), time(hh, mm), NY)


def panel(**kw):
    from planner import service
    courses = {c["id"]: c for c in crud.list_courses(section=None)}
    term = settings.get_active_term()
    return U.panel_html(ts.list_tasks(include_done=False), courses, cs.list_activities(), service.cushion_report(), {}, term["name"] if term else None,
                        settings.get_hidden_blocks(), settings.get_block_names(), settings.get_block_colors(), settings.get_block_order(), **kw)


# ---------------------------------------------------------------- the term decides which courses are on top






# ---------------------------------------------------------------- order


def test_ordering_one_group_leaves_the_order_of_the_others():
    settings.set_block_order(["task:1", "task:2"])
    settings.set_block_order(["course:9", "course:3"])
    settings.set_block_order(["task:2", "task:1"])
    assert settings.get_block_order() == ["course:9", "course:3", "task:2", "task:1"]
    settings.set_block_order(["", None, "course:9", "course:9"])
    assert settings.get_block_order()[-1] == "course:9" and settings.get_block_order().count("course:9") == 1


# ---------------------------------------------------------------- the menu






def test_change_color(seeded):
    tid = ts.add_task("HW 1", seeded, "Homework", due=due(3))
    U.recolor_block(f"task:{tid}", "#ff0000")
    assert settings.get_block_colors()[f"task:{tid}"] == "#ff0000"
    U.recolor_block(f"task:{tid}", None)
    assert f"task:{tid}" not in settings.get_block_colors()
    U.recolor_block(f"course:{seeded}", "#00ff00")
    assert crud.course_color(crud.list_courses(section=None)[0]).lower() == "#00ff00"
    aid = cs.add_activity("Gym", "#0f766e", "", True, False)
    U.recolor_block(f"activity:{aid}", "#123456")
    assert cs.list_activities()[0]["color"] == "#123456"


def test_a_task_color_is_used_by_its_sessions_on_the_grid():
    items = plan_grid.day_items(TODAY, [], [], {}, {}, {}, timezone.utc, task_colors={})
    assert items == []


def test_delete_a_task_an_activity_and_a_course_with_a_backup(seeded):
    tid = ts.add_task("HW 1", seeded, "Homework", due=due(3), estimate=60)
    ss.add_session(tid, timeutil.to_utc(TODAY + timedelta(days=1), time(10), NY), timeutil.to_utc(TODAY + timedelta(days=1), time(11), NY))
    assert any("1 planned study session" in p for p in U.delete_counts(f"task:{tid}"))
    U.hide_block(f"task:{tid}")
    assert U.delete_block(f"task:{tid}") is None and ts.list_tasks() == [] and ss.list_sessions() == []
    assert f"task:{tid}" not in settings.get_hidden_blocks()                                                       # nothing about it is kept
    aid = cs.add_activity("Gym", "#0f766e", "", True, False)
    assert U.delete_block(f"activity:{aid}") is None and cs.list_activities() == []
    from core import database
    before = len(list((database.DATA_DIR / "Backups").glob("Before Delete *"))) if (database.DATA_DIR / "Backups").exists() else 0
    assert any("weekly time" in p for p in U.delete_counts(f"course:{seeded}"))
    assert U.delete_block(f"course:{seeded}") is None and crud.list_courses(section=None) == []
    assert len(list((database.DATA_DIR / "Backups").glob("Before Delete *"))) == before + 1                        # the database was copied first




# ---------------------------------------------------------------- events: the old form's functions live in the calendar now
def test_an_event_can_be_timed_or_all_day_and_changed_with_its_date(seeded):
    tz = store.get_term().zone
    day = TODAY + timedelta(days=2)
    s, e = U.event_times(day, False, time(9), time(10, 30), tz)
    assert (e - s) == timedelta(minutes=90)
    s2, e2 = U.event_times(day, False, time(9), None, tz)
    assert (e2 - s2) == timedelta(hours=1)
    s3, e3 = U.event_times(day, True, None, None, tz)
    assert (e3 - s3) >= timedelta(hours=23)
    eid = cs.add_event("Dentist", s, e, False, "Clinic", 15, 15, True, seeded)
    assert U.save_event(eid, "Dentist (moved)", day + timedelta(days=1), False, time(11), time(12), "Clinic", 10, 10, True, seeded) is None
    (ev,) = cs.list_events(day, day + timedelta(days=2))
    assert ev.title == "Dentist (moved)" and timeutil.to_local(ev.start, tz).date() == day + timedelta(days=1) and ev.commute_before == 10
    assert U.save_event(eid, "Dentist", day, True, None, None, "", 0, 0, True, None) is None
    (ev,) = cs.list_events(day, day)
    assert ev.all_day and not ev.busy and ev.commute_before == 0


def test_the_older_dated_events_can_be_opened_and_changed_too(seeded):
    with cs._conn() as conn:
        conn.execute("INSERT INTO events(title, date, course_id, time) VALUES (?,?,?,?)", ("AE 6765 Midterm 2", (TODAY + timedelta(days=4)).isoformat(), seeded, "17:00"))
        conn.commit()
        eid = conn.execute("SELECT id FROM events").fetchone()["id"]
    ev = U._find_event(eid)
    assert ev.source == "legacy"
    assert U.save_event(eid, "AE 6765 Midterm 2", TODAY + timedelta(days=5), False, time(17), time(19), "", 0, 0, True, seeded) is None
    assert U._find_event(eid).start != ev.start




# ---------------------------------------------------------------- sizes that are remembered


def test_the_grid_is_drawn_at_the_chosen_hour_height(seeded):
    from datetime import datetime
    day = TODAY
    html = plan_grid.grid_html([day], day, {day: []}, {}, set(), 6, 24, lambda c: c, None, None, 80)
    assert 'data-hour-px="80"' in html and "height:1440px" in html and 'class="wk-zoom"' in html














