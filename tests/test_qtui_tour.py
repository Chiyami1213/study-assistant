"""The native getting-started checklist and the guided tour."""
import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_the_checklist_shows_for_a_new_student_and_the_tour_walks_the_steps(qapp, fresh_data, monkeypatch):
    from core import settings
    from PySide6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)                         # the welcome window
    from qtui.window import MainWindow
    settings.set_tutorial(mode="active", welcomed=True)
    w = MainWindow()
    w.resize(1300, 800)
    w.show()
    w.show_page("Home")
    assert w.home.tut.isHidden()                                                     # the checklist is on, so the reopen button is not needed
    w.start_tutorial(None)
    assert w.tour.active and w.tour.card.title.text() == "Welcome to Study Assistant"
    titles = [s["title"] for s in w.tour.steps]
    assert "Add a Course" in titles and "Auto-Plan" in titles and titles[-1] == "You Are Ready"
    w.tour._next()
    assert w.tour.card.title.text() == "Add a Course" and w.page == "Courses"
    qapp.processEvents()                                                              # the new page is shown when the events have run
    w.tour._place()
    assert w.tour.spot.rect_target is not None                                        # the Add Course button is found
    w.tour.go(len(w.tour.steps) - 1)
    assert w.tour.card.next.text() == "Finish"
    w.tour._next()
    assert not w.tour.active


def test_skipping_the_tutorial_dismisses_it_and_the_course_tour_does_not(qapp, fresh_data, monkeypatch):
    from core import crud, settings
    from qtui.window import MainWindow
    settings.set_tutorial(mode="active", welcomed=True)
    w = MainWindow()
    w.show()
    w.start_tutorial(None)
    w.tour.card.skip.click()
    assert settings.get_tutorial()["mode"] == "dismissed" and not w.tour.active
    assert not w.home.tut.isHidden()                                                 # Show the Tutorial is there again
    cid = crud.add_course("AE 1", "Course", "Fall 2026", 0, "Active")
    w.tour.start(course=cid)
    assert w.tour.card.skip.text() == "Skip Tour" and w.page == "Courses"
    w.tour.card.skip.click()
    assert settings.get_tutorial()["mode"] == "dismissed"


def test_a_step_moves_on_by_itself_when_its_fact_grows(qapp, fresh_data):
    from core import crud, settings
    from qtui.window import MainWindow
    settings.set_tutorial(mode="active", welcomed=True)
    w = MainWindow()
    w.show()
    w.start_tutorial("courses")
    assert w.tour.card.title.text() == "Add a Course"
    crud.add_course("AE 1", "Course", "Fall 2026", 0, "Active")
    w.tour._poll()
    assert w.tour.card.title.text() != "Add a Course"
