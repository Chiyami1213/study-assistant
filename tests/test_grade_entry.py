"""Adding a score to a homework or an exam in the app: the pure reading of what was typed, the window, and the buttons of the Homework and Exams tabs."""
import os
from datetime import date, timedelta

import pytest

from core import crud
from library import coursedata as cd

pytestmark = pytest.mark.usefixtures("fresh_data")
TODAY = date.today()


def test_parse_grade():
    assert cd.parse_grade("97", "100") == (97.0, 100.0)
    assert cd.parse_grade("48,6", "50") == (48.6, 50.0)
    assert cd.parse_grade(" 18 ", "") == (18.0, 100.0)                      # no total typed: out of 100
    assert cd.parse_grade("", "50") == (None, None)                         # empty score = not graded
    assert cd.parse_grade("110", "100") == (110.0, 100.0)                   # extra credit is allowed
    for bad in (("abc", "100"), ("-1", "100"), ("5", "0"), ("5", "x"), ("nan", "100"), ("inf", "100")):
        with pytest.raises(ValueError):
            cd.parse_grade(*bad)


def _course():
    cid = crud.add_course("PHYS 1", "Physics", "Fall 2026", 0, "Active")
    hw = crud.add_homework(cid, "HW 1", (TODAY - timedelta(days=5)).isoformat(), "", "")
    crud.set_homework_status(hw, "verified")
    ev = crud.add_event("Midterm 1", (TODAY - timedelta(days=2)).isoformat(), cid)
    return crud.get_course(cid), hw, ev


def _qt():
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_the_window_saves_edits_and_clears_a_homework_grade():
    _qt()
    from PySide6.QtWidgets import QDialogButtonBox
    from qtui.course_dialogs import GradeDialog
    _course_, hw, _ev = _course()
    item = next(h for h in crud.list_homework(_course_["id"]))
    dlg = GradeDialog("homework", item)
    assert dlg.windowTitle() == "Add Grade" and not dlg.clear_btn.isEnabled()
    dlg.score.setText("97")
    dlg.note.setPlainText("late penalty")
    dlg._save()
    got = crud.list_homework(_course_["id"])[0]
    assert (got["score"], got["points"], got["grade_note"]) == (97.0, 100.0, "late penalty")
    again = GradeDialog("homework", got)                                      # opens with what is saved
    assert again.windowTitle() == "Edit Grade" and again.score.text() == "97" and again.note.toPlainText() == "late penalty" and again.clear_btn.isEnabled()
    again.score.setText("x")
    assert not again.buttons.button(QDialogButtonBox.Save).isEnabled()
    again._clear()
    got = crud.list_homework(_course_["id"])[0]
    assert got["score"] is None and got["points"] is None and got["grade_note"] is None


def test_the_window_saves_an_exam_grade():
    _qt()
    from qtui.course_dialogs import GradeDialog
    course, _hw, ev = _course()
    event = next(e for e in cd._exam_items(course))
    dlg = GradeDialog("exam", event)
    dlg.score.setText("71.5")
    dlg.points.setText("80")
    dlg._save()
    got = next(e for e in cd._exam_items(course))
    assert (got["score"], got["points"]) == (71.5, 80.0)


def _buttons(widget):
    from PySide6.QtWidgets import QPushButton
    return [b.text() for b in widget.findChildren(QPushButton) if b.text() == "Edit"]


def test_every_homework_and_exam_has_its_edit_button_and_the_window_saves_notes_and_scope():
    _qt()
    from PySide6.QtWidgets import QVBoxLayout, QWidget
    from qtui.course_dialogs import InfoDialog
    from qtui.pages.courses_page import CoursesPage
    course, hw, ev = _course()
    page = CoursesPage()
    page.course = course
    for tab, label in ((page._tab_homework, "Edit"), (page._tab_exams, "Edit")):
        host = QWidget()
        tab(QVBoxLayout(host), course)
        assert _buttons(host) == [label]
    upcoming = crud.add_homework(course["id"], "HW 2", (TODAY + timedelta(days=5)).isoformat(), "", "")
    host = QWidget()
    page._tab_homework(QVBoxLayout(host), course)
    assert _buttons(host) == ["Edit", "Edit"]                 # a homework not due yet can be edited too (its notes)
    h = next(x for x in crud.list_homework(course["id"]) if x["id"] == upcoming)
    dlg = InfoDialog("homework", h, course)
    dlg.notes.setPlaceholderText("")
    dlg.notes.setPlainText("Hand in a pdf report")
    dlg._save()
    assert next(x for x in crud.list_homework(course["id"]) if x["id"] == upcoming)["problem_md"] == "Hand in a pdf report"
    event = next(e for e in cd._exam_items(course))
    dlg = InfoDialog("exam", event, course)
    dlg.notes.setPlainText("One page of notes allowed")
    dlg.extra.setText("the material after Quiz I")
    dlg.checks["Homework"].set_all(True)
    dlg.score.setText("")
    dlg._save()
    got = next(e for e in cd._exam_items(course))
    assert got["notes"] == "One page of notes allowed" and "the material after Quiz I" in got["covers"] and "HW 1" in got["covers"]


def test_the_buttons_of_the_rows_line_up_whatever_the_dates():
    _qt()
    from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget
    from qtui.pages.courses_page import Row
    host = QWidget()
    lay = QVBoxLayout(host)
    for when, status in (("Thu, Nov 12 · 11:00", "Done"), ("Thu, Oct 1 · 11:00", "Open"), ("Wed, Sep 30 · 11:59 PM", "Upcoming")):
        lay.addWidget(Row("HW", when, status, "done", "", (), "Grade 9/10 (90%)", can_grade=True, edit_text="Edit"))
    host.resize(900, 300)
    host.show()
    from PySide6.QtWidgets import QApplication
    QApplication.processEvents()
    lefts = {b.mapTo(host, b.rect().topLeft()).x() for b in host.findChildren(QPushButton) if b.text() == "Edit"}
    rights = {b.mapTo(host, b.rect().topRight()).x() for b in host.findChildren(QPushButton) if b.text() == "Edit"}
    assert len(lefts) == 1 and len(rights) == 1


def test_a_course_with_only_a_final_ahead_has_no_past_exams_section():
    _qt()
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget
    from qtui.pages.courses_page import CoursesPage
    cid = crud.add_course("AE 2", "Course", "Fall 2026", 0, "Active")
    crud.add_event("Final Exam", (TODAY + timedelta(days=20)).isoformat(), cid)
    host = QWidget()
    CoursesPage()._tab_exams(QVBoxLayout(host), crud.get_course(cid))
    heads = [l.text() for l in host.findChildren(QLabel)]
    assert any(t.startswith("Upcoming Exams (1)") for t in heads) and not any(t.startswith("Past Exams") for t in heads)


def test_a_date_of_another_year_is_not_cut_off():
    _qt()
    from PySide6.QtWidgets import QApplication
    from qtui.pages.courses_page import Row
    row = Row("AE 6451 Exam", "Mon, Dec 15, 2025 · 09:00", "Done", "done", "", (), "Not graded", can_grade=True)
    row.resize(900, 60)
    row.show()
    QApplication.processEvents()
    assert row._date.width() >= row._date.sizeHint().width()
    assert row._grade_btn.geometry().right() < row._date.geometry().left()


def test_the_links_of_every_row_start_at_the_left_in_their_order():
    _qt()
    from PySide6.QtWidgets import QApplication, QPushButton, QVBoxLayout, QWidget
    from qtui.pages.courses_page import HOMEWORK_SLOTS, Row
    host = QWidget()
    lay = QVBoxLayout(host)
    rows = (("HW 10", [("Problem", 1, True), ("Helper", 2, False)]), ("HW 5", [("Problem", 1, True), ("Solution", 3, False), ("Graded", 4, False), ("Helper", 2, False)]),
            ("HW 7", [("Problem", 1, True), ("Graded", 4, False), ("Helper", 2, False)]))
    for title, links in rows:
        lay.addWidget(Row(title, "Mon, Nov 2 \u00b7 23:59", "Done", "done", "", links, "x", slots=HOMEWORK_SLOTS, widest_title="HW 10"))
    host.resize(1000, 400)
    host.show()
    QApplication.processEvents()
    firsts, orders = set(), []
    for r in host.findChildren(Row):
        links = sorted((b for b in r.findChildren(QPushButton) if b.text() in HOMEWORK_SLOTS), key=lambda b: b.mapTo(host, b.rect().topLeft()).x())
        firsts.add(links[0].mapTo(host, links[0].rect().topLeft()).x())
        orders.append([b.text() for b in links])
    assert len(firsts) == 1                                                               # the first link of every row starts in one place: no gap for a missing one
    assert ["Problem", "Helper"] in orders and ["Problem", "Graded", "Helper"] in orders


def test_the_status_pill_and_the_button_keep_their_own_height_in_a_tall_row():
    _qt()
    from PySide6.QtWidgets import QApplication
    from qtui.pages.courses_page import Row
    row = Row("HW 1", "Mon, Nov 9 \u00b7 22:00", "Done", "done", "", (), "Grade 9/10\nline one\nline two\nline three\nline four", can_grade=True)
    row.resize(900, 200)
    row.show()
    QApplication.processEvents()
    assert row._pill.height() < 45 and row._grade_btn.height() < 50 and row.height() > 90      # the row is tall, they are not


def test_the_edit_window_deletes_a_homework_or_an_exam_after_asking(monkeypatch):
    pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication([])
    from core import settings
    from qtui.course_dialogs import InfoDialog
    course, hw, ev = _course()
    row = [h for h in crud.list_homework(course["id"]) if h["id"] == hw][0]
    d = InfoDialog("homework", row, course)
    assert d.delete_btn.text() == "Delete Homework"
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.No))
    d._delete()
    assert crud.list_homework(course["id"]) and not d.deleted                         # said no: nothing is deleted
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.Yes))
    d._delete()
    assert d.deleted and crud.list_homework(course["id"]) == []
    assert crud.homework_key("HW 1") in settings.get_homework_removed()[str(course["id"])]     # not brought back by a file or a task
    event = [e for e in crud.list_events("2000-01-01", "2100-12-31") if e["id"] == ev][0]
    x = InfoDialog("exam", event, course)
    assert x.delete_btn.text() == "Delete Exam"
    x._delete()
    assert x.deleted and not [e for e in crud.list_events("2000-01-01", "2100-12-31") if e["id"] == ev]
    assert app is not None


def test_a_project_named_by_a_syllabus_row_is_graded_work_and_counts_for_the_grade(fresh_data):
    from library import syllabus
    cid = crud.add_course("AE 100", "Projects", "Fall 2026", 0, "Active")
    course = crud.get_course(cid)
    pid = crud.add_event("Project", "2026-12-14", cid)
    crud.add_event("Office Hours", "2026-12-01", cid)
    assert cd._exam_items(course) == []                                   # not an exam by its name, and no grading row names it
    syllabus.save(cid, {"rows": [{"item": "Project", "percent": 55, "kind": "event:Project"}, {"item": "HW sets", "percent": 45, "kind": "homework"}]})
    assert [e["title"] for e in cd._exam_items(course)] == ["Project"]
    crud.set_event_grade(pid, 100, 100)
    percent, share = syllabus.standing(syllabus.load(cid), [], cd._exam_items(course))
    assert round(percent) == 100 and round(share, 2) == 0.55
    final = crud.add_event("Final Exam", "2026-12-15", cid)
    rows = [{"item": "Project", "percent": 20, "kind": "Project"}, {"item": "Final Exam", "percent": 55, "kind": "Exam"}]
    assert syllabus.score("Exam", [], cd._exam_items(course)) is None and round(syllabus.standing({"rows": rows}, [], cd._exam_items(course))[1], 2) == 0.27   # the project is not an exam: the final is not graded yet
    crud.set_event_grade(final, 80, 100)
    typed = {"rows": [{"item": "Homework", "percent": 25, "kind": "Homework"}, {"item": "Project", "percent": 20, "kind": "Project"}, {"item": "Final Exam", "percent": 55, "kind": "Exam"}]}
    syllabus.save(cid, typed)                                             # Counts From as a student types it: capitals, "Exam", a plain title
    assert [syllabus.kind_key(r["kind"]) for r in typed["rows"]] == ["homework", "event:Project", "exams"] and syllabus.kind_key("event: Midterm 1") == "event:Midterm 1"
    assert [e["title"] for e in cd._exam_items(course)] == ["Project", "Final Exam"]
    percent, share = syllabus.standing(typed, [{"score": 9, "points": 10}], cd._exam_items(course))
    assert round(percent, 1) == round((25 * 0.9 + 20 * 1.0 + 55 * 0.8) / 100 * 100, 1) and share == 1     # Exam = the final alone, the project counts in its own row
