"""Home suggests marking a course Completed when its term is over or when all its work is done; Not Yet is remembered for that reason."""
import os
from datetime import date

import pytest

from core import crud, settings
from library import coursedata as cd
from library import homedata as hd


def test_a_course_is_suggested_when_all_its_work_is_done_or_its_term_is_over(fresh_data):
    terms = [{"id": 1, "name": "Fall 2026", "start": "2026-08-24", "end": "2026-12-08", "exam_end": "2026-12-18"}]
    cid = crud.add_course("AE 70", "Flow", "Fall 2026", 0, "Active")
    course = crud.get_course(cid)
    day = date(2026, 12, 10)
    assert cd.completion_reason(course, day, terms) is None                                  # nothing in it yet: not finished
    hw = crud.add_homework(cid, "HW 1", "2026-12-01", "", "")
    eid = crud.add_event("Final Exam", "2026-12-15", cid)
    assert cd.completion_reason(course, day, terms) is None                                  # work still open
    crud.set_homework_status(hw, "verified")
    crud.set_event_done(eid)
    assert cd.completion_reason(course, day, terms) is None                                  # done, but the grades are not in yet
    crud.set_homework_grade(hw, 9, 10, "")
    assert cd.completion_reason(course, day, terms) is None                                  # the final has no grade yet
    crud.set_event_grade(eid, 80, 100, "")
    assert cd.completion_reason(course, day, terms) == "work"                                # everything graded
    crud.set_event_grade(eid, None, None, "")
    assert cd.completion_reason(course, date(2026, 12, 19), terms) == "term"                 # past the last day of the term, exams included
    assert cd.completion_reason(course, date(2026, 12, 18), terms) is None
    crud.set_course_status(cid, "Completed")
    assert cd.completion_reason(crud.get_course(cid), date(2026, 12, 19), terms) is None     # only active courses are asked about


def test_home_lists_the_suggestions_and_not_yet_hides_one_reason(fresh_data):
    cid = crud.add_course("AE 71", "Done", "Fall 2026", 0, "Active")
    hw = crud.add_homework(cid, "HW 1", "2026-12-01", "", "")
    crud.set_homework_grade(hw, 10, 10, "")
    rows = hd.completion_suggestions(crud.list_courses(active_only=True), date(2026, 12, 10))
    assert [(c["id"], r) for c, r, _t in rows] == [(cid, "work")]
    settings.dismiss_completion(cid, "work")
    assert hd.completion_suggestions(crud.list_courses(active_only=True), date(2026, 12, 10)) == []


@pytest.fixture(scope="module")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_the_home_card_marks_a_course_completed(qapp, fresh_data):
    from PySide6.QtWidgets import QPushButton
    from qtui.pages.home_page import HomePage
    cid = crud.add_course("AE 72", "Over", "Fall 2026", 0, "Active")
    hw = crud.add_homework(cid, "HW 1", "2026-12-01", "", "")
    crud.set_homework_grade(hw, 10, 10, "")
    page = HomePage()
    button = next(b for b in page.findChildren(QPushButton) if b.text() == "Mark Completed")
    button.click()
    assert crud.course_status(crud.get_course(cid)) == "Completed"
    qapp.processEvents()
    assert not [b for b in page.findChildren(QPushButton) if b.text() == "Mark Completed" and b.isVisible()]
