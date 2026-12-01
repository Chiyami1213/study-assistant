"""Clearing recorded quiz attempts: all of a course, one chapter, or one quiz of a chapter (its own trash can)."""
import os

import pytest

from core import crud

pytestmark = pytest.mark.usefixtures("fresh_data")


def _attempts():
    cid = crud.add_course("AE 1", "Course", "Fall 2026", 0, "Active")
    a = crud.add_book("Lec 1 Notes", None, None, "pdfs/a.html", 1, [cid], "Notes", None, "1")
    b = crud.add_book("Lec 2 Notes", None, None, "pdfs/b.html", 1, [cid], "Notes", None, "2")
    for book, part in ((a, "concept"), (a, "concept"), (a, "speed"), (a, "guided"), (b, "concept"), (b, "speed")):
        crud.add_quiz_attempt(cid, book, 5, 10, part=part)
    return cid, a, b


def test_one_quiz_of_a_chapter_can_be_cleared_alone():
    cid, a, b = _attempts()
    crud.clear_quiz_attempts(cid, a, "concept")
    assert sorted(x["part"] for x in crud.quiz_attempts(cid, a)) == ["guided", "speed"]           # the other quizzes of the chapter keep theirs
    assert len(crud.quiz_attempts(cid, b)) == 2                                                       # other chapters too
    assert "concept" not in crud.quiz_stats(cid)[a]["parts"]


def test_an_attempt_with_no_part_counts_as_conceptual():
    cid, a, _b = _attempts()
    crud._exec("UPDATE quiz_attempts SET part='' WHERE book_id=? AND part='concept'", (a,))
    crud.clear_quiz_attempts(cid, a, "concept")
    assert sorted(x["part"] for x in crud.quiz_attempts(cid, a)) == ["guided", "speed"]


def test_a_chapter_and_a_whole_course_can_still_be_cleared():
    cid, a, b = _attempts()
    crud.clear_quiz_attempts(cid, a)
    assert crud.quiz_attempts(cid, a) == [] and len(crud.quiz_attempts(cid, b)) == 2
    crud.clear_quiz_attempts(cid)
    assert crud.quiz_attempts(cid, b) == []


def test_the_quiz_list_has_a_trash_can_for_each_quiz_and_the_clear_all_button_at_the_top(qapp, monkeypatch):
    from PySide6.QtWidgets import QPushButton
    from qtui import theme
    from qtui.pages import quiz_page
    from study import quizrun
    cid, a, _b = _attempts()
    chapter = {"name": "Lec 1", "book": crud.get_book(a), "path": "x", "questions": [], "speed": {"n": 1, "limit": 60}}
    monkeypatch.setattr(quizrun, "course_chapters", lambda course, books=None: [chapter])
    monkeypatch.setattr(quizrun, "chapter_parts", lambda ch: {"concept": [{}], "speed": [{}], "guided": [{}]})
    monkeypatch.setattr(quizrun, "_count", lambda ch, part, qs: 1)
    page = quiz_page.QuizPage(theme.colors(system_dark=True))
    page.course = crud.get_course(cid)
    page.show_list()
    trashes = [b for b in page.findChildren(QPushButton) if b.objectName() == "trash"]
    assert len(trashes) == 3                                              # concept, speed and guided of the chapter have attempts
    assert not page.clear_all.isHidden() and page.clear_all.text().strip() == "Clear Attempt History" and not page.clear_all.icon().isNull()
    page.show_home()
    assert page.clear_all.isHidden()                                      # only the list of a course's quizzes has it
