"""A course page lists a homework that only exists as a Library file or as a Homework task of the Calendar (a new device after Add Files, a calendar feed ...)."""
from datetime import datetime, timedelta, timezone

import pytest

from core import crud
from library import coursedata as cd
from planner import task_store as ts

pytestmark = pytest.mark.usefixtures("fresh_data")


def _course():
    return crud.get_course(crud.add_course("AE 1", "Course", "Fall 2026", 0, "Active"))


def test_library_homework_files_and_homework_tasks_get_their_rows():
    course = _course()
    cid = course["id"]
    crud.add_homework(cid, "HW 1", "2026-09-01", "", "")                                          # already there
    crud.add_book("Homework 1", None, None, "pdfs/a.pdf", 3, [cid], kind="Homework")              # the same homework as HW 1
    crud.add_book("HW 2", None, None, "pdfs/b.pdf", 3, [cid], kind="Homework")
    crud.add_book("Lecture 2", None, None, "pdfs/c.pdf", 3, [cid], kind="Lecture Notes")          # not homework
    ts.add_task("Homework 3", cid, "Homework", due=datetime.now(timezone.utc) + timedelta(days=4))
    ts.add_task("Quiz 1", cid, "Quiz", due=datetime.now(timezone.utc) + timedelta(days=4))
    assert cd.ensure_homework(course) == 2
    rows = {h["title"]: h for h in cd._homework_items(course)}
    assert sorted(rows) == ["HW 1", "HW 2", "Homework 3"] and rows["HW 2"]["problem_file"] == "pdfs/b.pdf"
    assert rows["Homework 3"]["due_date"] and rows["HW 2"]["due_date"] is None
    assert cd.ensure_homework(course) == 0                                                       # nothing twice


def test_a_deleted_homework_is_not_brought_back_and_a_done_task_makes_a_done_homework():
    course = _course()
    cid = course["id"]
    crud.add_book("HW 5", None, None, "pdfs/d.pdf", 3, [cid], kind="Homework")
    tid = ts.add_task("HW 6", cid, "Homework", due=datetime.now(timezone.utc) + timedelta(days=2))
    ts.set_done(tid, True)
    assert cd.ensure_homework(course) == 2
    rows = {h["title"]: h for h in crud.list_homework(cid)}
    assert rows["HW 6"]["status"] == "verified" and rows["HW 5"]["status"] != "verified"
    crud.delete_homework(rows["HW 5"]["id"])
    assert cd.ensure_homework(course) == 0 and [h["title"] for h in crud.list_homework(cid)] == ["HW 6"]
