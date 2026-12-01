"""The menu: the mouse on Courses opens its list of courses (also on another page); on any other item it closes again."""
import os

import pytest

pytestmark = pytest.mark.usefixtures("fresh_data")


def test_hovering_courses_opens_the_list_on_any_page():
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from core import crud
    from qtui import anim
    from qtui.sidebar import Sidebar
    crud.add_course("AE 1", "Course", "Fall 2026", 0, "Active")
    bar = Sidebar()
    bar.set_current("Home", None)
    bar._set_w(270)                                            # the menu is open
    assert bar.courses.isHidden()
    bar._hover(True)                                           # the mouse on Courses
    assert not bar.courses.isHidden() and bar.courses.course_buttons and anim.is_open(bar.courses)
    bar._hover(False)                                          # the mouse on another item
    assert not anim.is_open(bar.courses)
    bar.set_current("Courses", None)                           # on the Courses page the list stays whatever the mouse does
    bar._hover(False)
    assert not bar.courses.isHidden()


def test_a_list_asked_for_while_the_menu_opens_shows_when_it_is_open():
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from qtui.sidebar import Sidebar
    bar = Sidebar()
    bar.set_current("Home", None)
    bar._hover(True)                                           # still a rail: nothing to show yet
    assert bar.courses.isHidden()
    bar._set_w(270)
    assert not bar.courses.isHidden()


def test_hovering_a_folded_section_opens_it_until_the_mouse_leaves_the_menu():
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from core import crud, settings
    from qtui import anim
    from qtui.sidebar import Sidebar
    crud.add_course("AE 1", "Course", "Fall 2026", 0, "Active")
    crud.add_course("SS 1", "Course", "Fall 2026", 0, "Self-Study")
    settings.set_collapsed({"Active", "Self-Study"})
    bar = Sidebar()
    bar._set_w(270)
    bar.set_current("Courses", None)
    body = bar.courses.sections["Self-Study"][0]
    assert not anim.is_open(body)
    bar.courses.hover_open("Self-Study")                       # the mouse on its name
    assert anim.is_open(body) and set(settings.get_collapsed()) == {"Active", "Self-Study"}     # the saved fold state is untouched
    bar.courses.release_hover()                                # the mouse leaves the menu
    assert not anim.is_open(body)
    bar.courses.hover_open("Active")
    settings.set_collapsed({"Self-Study"})                     # a click kept it open
    bar.courses.release_hover()
    assert anim.is_open(bar.courses.sections["Active"][0])
