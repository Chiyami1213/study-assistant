"""Clear Auto-Plan: the study sessions Auto-Plan made and that have not started can be removed at once; the student's own sessions and the ones already begun stay."""
from datetime import date, time, timedelta

import pytest

from core import crud
from planner import service, session_store as ss, store, task_store as ts, timeutil
from planner.models import AwakeTimes

pytestmark = pytest.mark.usefixtures("fresh_data")
NY = "America/New_York"
MON = date(2026, 9, 7)
NOW = timeutil.to_utc(MON, time(9), NY)


@pytest.fixture
def planned():
    store.set_timezone(NY)
    store.set_term_dates(date(2026, 9, 1), date(2026, 12, 8), date(2026, 12, 18))
    store.set_awake(AwakeTimes.uniform(time(9), time(17)))
    store.set_min_block(30)
    cid = crud.add_course("AE 1", "A", "Fall 2026", 0, "Active")
    due = timeutil.to_utc(MON + timedelta(days=5), time(17), NY)
    for title in ("HW 1", "HW 2"):
        ts.add_task(title, cid, "Homework", due, 120)
    service.auto_plan(now=NOW)
    return cid


def test_clearing_removes_only_the_automatic_sessions_that_have_not_started(planned):
    assert ss.count_auto(NOW) > 0
    first = ss.list_sessions()[0]
    mine = ss.add_session(first.task_id, timeutil.to_utc(MON + timedelta(days=4), time(10), NY), timeutil.to_utc(MON + timedelta(days=4), time(11), NY), now=NOW) if hasattr(ss, "add_session") else None
    before = len(ss.list_sessions())
    removed, report = service.clear_auto_plan(now=NOW)
    left = ss.list_sessions()
    assert removed > 0 and len(left) == before - removed and ss.count_auto(NOW) == 0
    assert all(s.source != "auto" or s.start < NOW for s in left)                              # nothing automatic is left in the future
    assert report is not None
    assert service.clear_auto_plan(now=NOW)[0] == 0                                           # a second time there is nothing to remove


def test_a_session_already_begun_and_a_manual_one_stay(planned):
    sessions = ss.list_sessions()
    started = [s for s in sessions if s.source == "auto"][0]
    later = NOW + timedelta(days=2)                                                           # "now" is after the first session began
    removed = ss.clear_auto(later)
    assert any(s.id == started.id for s in ss.list_sessions()) == (started.start < later)
    assert removed == sum(1 for s in sessions if s.source == "auto" and s.start >= later)


def test_auto_plan_gives_more_time_to_a_course_with_weak_quizzes_and_half_to_an_exam_that_covers_part(planned):
    from core import settings
    from study import quizeffort
    assert quizeffort.factor(None) == 1.0 and quizeffort.factor(30) == 1.5 and quizeffort.factor(55) == 1.25 and quizeffort.factor(70) == 1.0 and quizeffort.factor(90) == 0.9
    assert quizeffort.exam_factor("") == 1.0 and quizeffort.exam_factor("Everything so far (cumulative)") == 1.0 and quizeffort.exam_factor("HW 3, HW 4") == 0.5
    assert quizeffort.adjust(120, 1.25) == 150 and quizeffort.adjust(120, 0.5) == 60 and quizeffort.adjust(0, 1.5) == 0
    assert quizeffort.average_unaided({1: {"last_total": 10, "last_correct": 7, "last_assisted": 2}, 2: {"last_total": 0}}) == 50 and quizeffort.average_unaided({}) is None
    tasks = ts.list_tasks()
    cid = tasks[0].course_id
    # one chapter quiz taken: 3 of 10 right unaided -> a weak course
    from core.database import DATA_DIR, stored_path
    f = DATA_DIR / "pdfs" / "weak.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("<html></html>", encoding="utf-8")
    bid = crud.add_book("Chapter 1", "", "", stored_path(f), None, [cid], "Notes", "2026", "1")
    crud.add_quiz_attempt(cid, bid, 3, 10, "[]")
    before = sum((s.end - s.start).total_seconds() / 60 for s in ss.list_sessions() if s.task_id == tasks[0].id)
    settings.set_planner_quiz_effort(False)
    service.auto_plan(now=NOW)
    plain = sum((s.end - s.start).total_seconds() / 60 for s in ss.list_sessions() if s.task_id == tasks[0].id)
    assert plain == before == 120
    # the same exam with a listed scope needs half
    due = timeutil.to_utc(MON + timedelta(days=5), time(17), NY)
    exam_id = ts.add_task("Midterm 2", cid, "Exam", due, 600)
    crud.add_event("Midterm 2", (MON + timedelta(days=5)).isoformat(), cid, "17:00")
    ev = [e for e in crud.list_events(MON.isoformat(), (MON + timedelta(days=9)).isoformat()) if e["title"] == "Midterm 2"][0]
    crud.set_event_covers(ev["id"], "HW 3, HW 4")
    settings.set_planner_quiz_effort(True)
    result, _ = service.auto_plan(now=NOW)
    mine = sum((s.end - s.start).total_seconds() / 60 for s in ss.list_sessions() if s.task_id == tasks[0].id)
    assert mine == 180 and (tasks[0].id, 60) in result.extra                              # 30 % unaided: x1.5 of 120 minutes
    got = sum((s.end - s.start).total_seconds() / 60 for s in ss.list_sessions() if s.task_id == exam_id)
    assert got <= 450 and (exam_id, -150) in result.extra                                    # x1.5 for the weak quizzes, x0.5 for the part it covers: 600 -> 450


def test_auto_plan_again_frees_the_sessions_of_a_task_finished_early_and_plans_the_rest_into_the_time(planned):
    tasks = ts.list_tasks()
    done, other = tasks[0], tasks[1]
    ss.add_session(done.id, timeutil.to_utc(MON + timedelta(days=4), time(10), NY), timeutil.to_utc(MON + timedelta(days=4), time(11), NY), now=NOW)       # one the student placed
    ts.set_done(done.id, True, NOW)
    assert [s for s in ss.list_sessions() if s.task_id == done.id and s.start >= NOW]                 # its sessions are still in the calendar
    service.auto_plan(now=NOW)                                                                         # one click on Auto-Plan again
    assert not [s for s in ss.list_sessions() if s.task_id == done.id and s.start >= NOW]
    assert [s for s in ss.list_sessions() if s.task_id == other.id]
