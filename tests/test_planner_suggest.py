"""Auto-Plan only suggests: nothing is saved until the student accepts a session; the days are loaded evenly; the day slider of the planner settings."""
from datetime import date, time, timedelta

import pytest

from core import database, settings
from planner import service, session_store as ss, store, task_store as ts, timeutil
from planner.models import AwakeTimes
from planner.sessions import AUTO

pytestmark = pytest.mark.usefixtures("fresh_data")
NY = "America/New_York"
MON = date(2026, 9, 7)
NOW = timeutil.to_utc(MON, time(9), NY)


@pytest.fixture
def setup():
    store.set_timezone(NY)
    store.set_term_dates(date(2026, 9, 1), date(2026, 12, 8), date(2026, 12, 18))
    store.set_awake(AwakeTimes.uniform(time(9), time(17)))
    store.set_min_block(30)


def at(d, hh=0, mm=0):
    return timeutil.to_utc(d, time(hh, mm), NY)


def count():
    return database.get_conn().execute("SELECT COUNT(*) FROM study_sessions").fetchone()[0]


def test_a_suggestion_saves_nothing_and_leaves_the_calendar_alone_until_it_is_accepted(setup):
    a = ts.add_task("A", due=at(MON + timedelta(days=2), 17), estimate=120)
    mine = ss.add_session(a, at(MON + timedelta(days=1), 9), at(MON + timedelta(days=1), 10))           # already on the calendar (part of the 120 minutes)
    result = service.suggest_plan(NOW)
    assert count() == 1 and result.remove == ()                                    # nothing saved, nothing replaced
    assert sum(c.minutes for c in result.add) == 60                                 # only what is still needed
    service.accept_sessions(result.add[:1], NOW)
    assert count() == 2 and ss.get_session(mine) is not None
    assert [s.source for s in ss.list_sessions() if s.id != mine] == [AUTO]


def test_two_tasks_with_the_same_deadline_are_not_piled_on_the_first_day(setup):
    settings.set_planner_spread(True)
    due = at(MON + timedelta(days=4), 17)
    ts.add_task("P1", due=due, estimate=120, category="Project")
    ts.add_task("P2", due=due, estimate=120, category="Project")
    result = service.suggest_plan(NOW)
    assert len(result.add) == 2 and len(set(c.start.date() for c in result.add)) == 2


def test_the_day_slider_keeps_the_order_and_a_bed_time_after_midnight(qapp):
    from qtui.widgets import DayTimeSlider
    s = DayTimeSlider()
    s.set_times(7 * 60 + 30, 9 * 60 + 30, 24 * 60 + 30)
    assert s.times() == (450, 570, 1470) and s.summary().endswith("+1")
    s.set_times(20 * 60, 10 * 60, 9 * 60)
    wake, study, bed = s.times()
    assert wake <= study < bed
    s._move(1, 100)                                                                # start studying cannot go before waking up
    assert s.times()[1] >= s.times()[0]
    s._move(2, 0)                                                                  # bed stays after the start of studying
    assert s.times()[2] > s.times()[1]


def test_a_suggestion_stays_until_it_is_ticked_but_goes_quietly_when_over_or_in_the_way(setup):
    from planner.sessions import Chunk
    t = ts.add_task("A", due=at(MON + timedelta(days=3), 17), estimate=240)
    day1 = MON + timedelta(days=1)
    later = Chunk(t, at(day1, 10), at(day1, 12))
    past = Chunk(t, at(MON, 9), at(MON, 9, 30))                                    # its time is over at 10:00
    assert service.current_suggestions([later, past], at(MON, 10)) == [later]
    ss.add_session(t, at(day1, 11), at(day1, 13))                                  # something now stands in the way of it
    assert service.current_suggestions([later], at(MON, 10)) == []


def test_the_suggestions_are_kept_in_the_settings_between_runs(fresh_data):
    settings.set_suggestions([{"task": 3, "start": "2026-09-08T14:00:00Z", "end": "2026-09-08T16:00:00Z"}])
    assert settings.get_suggestions() == [{"task": 3, "start": "2026-09-08T14:00:00Z", "end": "2026-09-08T16:00:00Z"}]
    settings.set_suggestions([])
    assert settings.get_suggestions() == []


def test_an_html_note_is_a_study_guide_and_other_notes_stay_notes():
    from library import browse
    guide = {"kind": "Notes", "pdf_path": "pdfs\ch1.html", "course_ids": [], "title": "Ch 1"}
    scan = {"kind": "Notes", "pdf_path": "pdfs\scan.pdf", "course_ids": [], "title": "Scan"}
    assert browse.category(guide) == "Study Guide" and browse.category(scan) == "Notes"
    assert browse.type_tiles([guide, scan]) == [("Study Guide", 1), ("Notes", 1)]
    assert browse.books_of_type([guide, scan], "Study Guide") == [guide] and browse.books_of_type([guide, scan], "Notes") == [scan]
    assert [h for h, _b, _c in browse._sorted_groups([guide, scan], "Type")] == ["Study Guides", "Notes"]


def test_one_session_is_never_longer_than_three_hours_and_lec_0_is_not_a_chapter():
    from planner.sessions import _split_long
    from study import studyfocus
    s = at(MON, 14, 30)
    parts = _split_long([(s, 300)], [(s, s + timedelta(hours=6))])
    assert [m for _a, m in parts] == [150, 150] and parts[1][0] == s + timedelta(minutes=165)       # a 15 minute break between them
    tight = _split_long([(s, 300)], [(s, s + timedelta(minutes=300))])
    assert tight[1][0] == s + timedelta(minutes=150)                                                  # no room for a break: side by side
    assert _split_long([(s, 180)], []) == [(s, 180)]
    assert [i[0] for i in studyfocus.chapter_items([{"lecture": "0", "title": "Overview", "pct": 100}, {"lecture": "1", "title": "A", "pct": 50}])] == ["Lec 0", "Lec 1"]


def test_suggested_sessions_never_overlap_each_other_even_with_breaks_between_split_parts(setup):
    settings.set_planner_spread(True)
    settings.set_planner_auto_block(True)
    due = at(MON + timedelta(days=2), 17)
    for name, cat, est in (("A", "Exam", 600), ("B", "Exam", 600), ("C", "Project", 300), ("D", "Homework", 300)):
        ts.add_task(name, due=due, estimate=est, category=cat)
    result = service.suggest_plan(NOW)
    spans = sorted((c.start, c.end) for c in result.add)
    assert all(b[0] >= a[1] for a, b in zip(spans, spans[1:]))
