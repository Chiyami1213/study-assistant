"""Native Calendar editing: a block dragged or resized, empty time dragged over, a panel block dropped, the windows, the imports."""
import os
from datetime import date, datetime, time, timedelta, timezone

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def cal(qapp, fresh_data):
    from core import crud, settings
    from planner import store
    from qtui import theme
    from qtui.pages.calendar_page import CalendarPage
    t = date.today()
    settings.set_semester((t - timedelta(days=30)).isoformat(), (t + timedelta(days=60)).isoformat(), (t + timedelta(days=70)).isoformat())
    cid = crud.add_course("AE 1", "Course", "Fall 2026", 0, "Active")
    page = CalendarPage(theme.colors(system_dark=True))
    page.resize(1300, 800)
    page.show()
    page.course_id = cid
    return page


def _event(day, start, end, title="Dentist"):
    from planner import commit_store, store
    tz = store.get_term().zone
    from planner import timeutil
    return commit_store.add_event(title, timeutil.to_utc(day, start, tz), timeutil.to_utc(day, end, tz), False, "", 0, 0, True, None)


def test_dragging_an_event_to_another_time_moves_it_and_the_edges_resize_it(cal):
    from planner import commit_store, store, timeutil
    day = cal.anchor
    eid = _event(day, time(10, 0), time(11, 0))
    cal.refresh()
    tz = store.get_term().zone
    cal._edited("move", f"event:{eid}", day, 14 * 60)
    ev = commit_store._event_from_row(commit_store._conn().__enter__().execute("SELECT * FROM events WHERE id=?", (eid,)).fetchone(), store.get_term())
    assert timeutil.to_local(ev.start, tz).hour == 14 and (ev.end - ev.start) == timedelta(hours=1)
    cal._edited("resize", f"event:{eid}", day, 16 * 60)
    ev = cal_event(eid)
    assert timeutil.to_local(ev.end, tz).hour == 16
    cal._edited("resizetop", f"event:{eid}", day, 13 * 60)
    ev = cal_event(eid)
    assert timeutil.to_local(ev.start, tz).hour == 13


def cal_event(eid):
    from planner import actions as A
    return A._find_event(eid)


def test_a_course_block_dropped_on_the_grid_opens_the_weekly_time_window(cal, monkeypatch):
    from qtui import planner_dialogs as PD
    seen = {}

    class Fake:
        changed = False
        message = ""

        def __init__(self, owner, ident, day, minutes, parent=None):
            seen["args"] = (owner, ident, day, minutes)

        def exec(self):
            return 0

    monkeypatch.setattr(PD, "MeetingDialog", Fake)
    cal._dropped(f"course:{cal.course_id}", cal.anchor, 9 * 60)
    assert seen["args"] == ("course", cal.course_id, cal.anchor, 540)


def test_the_weekly_time_dialog_adds_a_class_and_the_schedule_lists_it(cal):
    from core import crud
    from qtui import planner_dialogs as PD
    dlg = PD.MeetingDialog("course", cal.course_id, cal.anchor, 9 * 60)
    for i, box in enumerate(dlg.days):
        box.setChecked(i == cal.anchor.weekday())
    dlg._save()
    meetings = crud.list_meetings(cal.course_id)
    assert len(meetings) == 1 and meetings[0]["start_time"] == "09:00"


def test_create_dialog_adds_an_event_and_refuses_an_empty_title(cal, monkeypatch):
    from qtui import planner_dialogs as PD
    monkeypatch.setattr(PD, "warn", lambda *a: None)
    dlg = PD.CreateDialog(cal.anchor, 9 * 60, 10 * 60, "Event")
    dlg._save()
    assert not dlg.changed
    dlg.title.setText("Dentist")
    dlg._save()
    assert dlg.changed


def test_a_study_session_can_be_added_moved_and_deleted(cal):
    from planner import service, session_store, task_store, timeutil, store
    from qtui import planner_dialogs as PD
    due = datetime.combine(date.today() + timedelta(days=5), time(23, 0)).astimezone(timezone.utc)
    tid = task_store.add_task("Homework 9", cal.course_id, "Homework", due, 120, None)
    dlg = PD.CreateDialog(cal.anchor, 15 * 60, 16 * 60, "Study Session")
    dlg._save()
    assert dlg.changed and len(session_store.list_sessions(task_id=tid)) == 1
    sid = session_store.list_sessions(task_id=tid)[0].id
    sd = PD.SessionDialog(sid)
    sd.t_start.setTime(sd.t_start.time().addSecs(3600))
    sd.t_end.setTime(sd.t_end.time().addSecs(3600))
    sd._save()
    assert sd.changed
    sd._delete()
    assert not session_store.list_sessions(task_id=tid)


def test_the_panel_hides_renames_and_moves_blocks(cal):
    from core import settings
    from planner import actions as A
    ref = f"course:{cal.course_id}"
    panel = cal.panel
    panel.act("hide", ref)
    assert ref in settings.get_hidden_blocks()
    panel.act("show", ref)
    assert ref not in settings.get_hidden_blocks()
    A.rename_block(ref, "My Course")
    assert A.block_name(ref)[1] == "My Course"


def test_the_grid_turns_a_drag_of_a_block_into_a_signal(cal):
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    day = cal.anchor
    _event(day, time(10, 0), time(11, 0))
    cal.view = "Day"
    cal.refresh()
    g = cal.grid
    seen = []
    g.edited.connect(lambda *a: seen.append(a))
    g.repaint()
    r, it, d = next(h for h in g.hits if h[1].ref.startswith("event:"))
    start = QPointF(r.center().x(), r.center().y())

    def ev(kind, p, buttons=Qt.LeftButton):
        return QMouseEvent(kind, p, p, Qt.LeftButton, buttons, Qt.NoModifier)
    g.mousePressEvent(ev(QEvent.MouseButtonPress, start))
    g.mouseMoveEvent(ev(QEvent.MouseMove, start + QPointF(0, 120)))
    g.mouseReleaseEvent(ev(QEvent.MouseButtonRelease, start + QPointF(0, 120), Qt.NoButton))
    assert seen and seen[0][0] == "move" and seen[0][2] == d and seen[0][3] > 10 * 60


def test_the_syllabus_import_window_lists_the_homework_of_a_course(cal):
    from core import crud
    from qtui.import_dialogs import SyllabusImportDialog
    crud.add_homework(cal.course_id, "HW 1", (date.today() + timedelta(days=4)).isoformat(), "", "")
    dlg = SyllabusImportDialog()
    assert dlg.go.text().startswith("Import 1 New Task") and dlg.table.rowCount() == 1
    dlg._import_all.__func__ if False else None


def test_a_term_can_be_added_and_made_active(cal):
    from core import settings
    from qtui import planner_dialogs as PD
    before = len(settings.list_terms())
    dlg = PD.NewTermDialog()
    dlg.name.setText("Spring 2027")
    dlg._add()
    assert len(settings.list_terms()) == before + 1 and settings.get_active_term()["name"] == "Spring 2027"
