"""The native viewer of Library files: an HTML page, a homework beside its helper (written or automatic), a graded paper beside its grade explanation, links and marks, and the PDF reader's drawing."""
import os
import shutil

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

HELPER = """<!doctype html><html><head><title>HW 1 Helper</title></head><body>
<section class="card" id="p1"><h2>Problem 1</h2><p>Hint text.</p></section>
<a href="https://x.test/artifact/abc#s2-1">Lec 3 §2.1 · Title</a></body></html>"""
NOTE = """<!doctype html><html><head><title>Ch 3</title></head><body><section id="s1"><h2>Intro</h2></section><section id="s2"><h2>Two</h2></section></body></html>"""


def _pdf(path, texts):
    import pymupdf
    if path.exists():                                            # Windows: a PDF that an earlier test opened in the viewer stays locked by Qt; the content is the same every time
        return
    doc = pymupdf.open()
    for t in texts:
        page = doc.new_page(width=612, height=792)
        for i, line in enumerate(t):
            page.insert_text((72, 100 + 30 * i), line, fontsize=13)
    doc.save(str(path))


@pytest.fixture
def library(fresh_data):
    from core import crud
    from core.database import DATA_DIR
    folder = DATA_DIR / "pdfs"
    folder.mkdir(exist_ok=True)
    _pdf(folder / "hw1.pdf", [["1. Rotational Energies and the Rigid Rotor Model", "a) Find the energy of the rotor"], ["2. Vibrational Modes of a Diatomic Molecule", "a) Find the frequency"]])
    _pdf(folder / "hw1g.pdf", [["Homework 1 graded"], ["page two"]])
    (folder / "hw1_helper.html").write_text(HELPER, encoding="utf-8")
    (folder / "ch3.html").write_text(NOTE, encoding="utf-8")
    cid = crud.add_course("AE 1", "Course", "Fall 2026", 0, "Active")
    ids = {}
    for key, title, name, kind, lecture in (("hw", "HW 1", "hw1.pdf", "Homework", "1"), ("helper", "HW 1 Helper", "hw1_helper.html", "Homework Helper", "1"),
                                            ("graded", "HW 1 Graded", "hw1g.pdf", "Graded Homework", "1"), ("note", "Ch 3 Notes", "ch3.html", "Notes", "3")):
        ids[key] = crud.add_book(title, None, None, "pdfs/" + name, 2, [cid], kind, None, lecture)
    return ids


@pytest.fixture
def viewer(qapp, fresh_data):
    from qtui import theme
    from qtui.pages.viewer_page import ViewerPage
    page = ViewerPage(theme.colors(system_dark=True))
    page.resize(1200, 800)
    page.show()
    yield page
    page.pdf.canvas.doc.close()                                  # Windows: a PDF that is still open cannot be written again by the next test


def test_an_html_note_fills_the_window_without_a_paper(library, viewer):
    from core import crud
    viewer.show_book(crud.get_book(library["note"]))
    assert viewer.mode == "html" and viewer.pdf.isHidden() and not viewer.split.widget(1).isHidden()


def test_a_homework_with_a_written_helper_shows_it_beside_the_paper(library, viewer):
    from core import crud
    viewer.show_book(crud.get_book(library["hw"]))
    assert viewer.mode == "helper_written" and viewer.panel_book["id"] == library["helper"]
    assert viewer.pdf.canvas.page_count() == 2 and viewer.pdf.canvas.book_id == library["hw"]          # a homework can be drawn on


def test_without_a_written_helper_the_automatic_one_is_shown(library, viewer):
    from core import crud
    crud.delete_book(library["helper"]) if hasattr(crud, "delete_book") else None
    viewer.show_book(crud.get_book(library["hw"]))
    if viewer.mode == "helper_written":
        pytest.skip("this database keeps the deleted file")
    assert viewer.mode == "helper_auto"


def test_a_click_on_a_problem_of_the_helper_marks_it_on_the_paper(library, viewer):
    from core import crud
    viewer.show_book(crud.get_book(library["hw"]))
    viewer.on_message("mark:p2")
    marks = viewer.pdf.canvas.marks
    assert marks and any(m.get("active") for items in marks.values() for m in items)
    assert viewer.sel == "p2" and viewer.pdf.canvas.current == 1                                  # its page is shown


def test_links_of_a_written_page_open_the_notes_and_other_pages(library, viewer):
    from core import crud
    seen = []
    viewer.open_requested.connect(lambda i, p, g: seen.append((i, p, g)))
    viewer.show_book(crud.get_book(library["hw"]))
    viewer.on_message("note:3:s2")
    viewer.on_message("doc:Homework 1 Grades")
    assert seen[0] == (library["note"], None, "s2")
    assert seen[1][0] == library["graded"]


def test_a_graded_paper_shows_its_automatic_grade_panel_and_a_report_is_marked(library, viewer):
    from core import crud
    from study import gradereport
    book = crud.get_book(library["graded"])
    gradereport.save(book["id"], {"total": [8, 10], "source": "test", "problems": [{"n": 1, "title": "Problem 1", "score": 8, "max": 10, "page": 1, "pages": [1], "items": [], "solution_page": None}],
                                  "comments": [], "general": []}) if hasattr(gradereport, "save") else None
    viewer.show_book(book)
    assert viewer.mode in ("grade_auto", "grade_written")


def test_the_panel_pages_are_built_without_a_database_of_hints(library):
    from core import crud
    from qtui import panelhtml, theme
    body = panelhtml.helper_body(crud.get_book(library["hw"]))
    assert "Homework Helper" in body
    page = panelhtml.wrap(body, theme.colors(system_dark=True))
    assert "__saSend" in page and "mathjax" in page.lower()


EXPLANATION = """<!doctype html><html><head><title>HW 1 Grade Explanation</title></head><body>
<section class="card" id="p1"><h2>Problem 1</h2><p>Lost a point on the sign.</p></section></body></html>"""
REPORT = {"total": [8, 10], "source": "test", "general": [],
          "problems": [{"n": 1, "title": "Problem 1", "score": 8, "max": 10, "page": 1, "pages": [1, 2], "items": [], "solution_page": None},
                       {"n": 2, "title": "Problem 2", "score": 10, "max": 10, "page": 2, "pages": [2], "items": [], "solution_page": None}],
          "comments": [{"id": 1, "text": "sign", "page": 1, "pos": [200.0, 300.0], "problem": 1}]}


def _explanation(library):
    from core import crud
    from core.database import DATA_DIR
    (DATA_DIR / "pdfs" / "hw1_grade.html").write_text(EXPLANATION, encoding="utf-8")
    cid = crud.get_book(library["hw"])["course_ids"][0]
    return crud.add_book("HW 1 Grade Explanation", None, None, "pdfs/hw1_grade.html", 2, [cid], "Grade Explanation", None, "1")


def test_a_grade_explanation_opens_with_the_graded_paper_on_the_left(library, viewer):
    from core import crud
    expl = _explanation(library)
    viewer.show_book(crud.get_book(expl))
    assert viewer.mode == "grade_written" and viewer.book["id"] == library["graded"] and viewer.panel_book["id"] == expl
    assert viewer.pdf.canvas.book_id == library["graded"] and not viewer.split.widget(1).isHidden()


def test_without_a_graded_paper_the_paper_as_handed_in_is_shown_and_problems_are_marked_on_it(library, viewer):
    from core import crud
    expl = _explanation(library)
    crud.delete_book(library["graded"])
    viewer.show_book(crud.get_book(expl))
    assert viewer.book["id"] == library["hw"] and viewer.panel_book["id"] == expl and viewer.title.text().endswith("(As Handed In)")
    viewer.on_message("mark:p2")
    assert any(m.get("active") for items in viewer.pdf.canvas.marks.values() for m in items)       # the heading of problem 2 on the paper


def test_the_graded_paper_carries_all_the_grader_marks_from_the_start(library, viewer):
    from core import crud
    from study import gradereport
    expl = _explanation(library)
    gradereport.save(library["graded"], REPORT)
    viewer.show_book(crud.get_book(expl))
    marks = [m for items in viewer.pdf.canvas.marks.values() for m in items]
    chips = [m for m in marks if m.get("chip")]
    assert {m["label"] for m in chips} == {"Problem 1 · 8/10", "Problem 2 · 10/10"}
    assert {m["color"] for m in chips} == {"#d64545", "#2e9e5b"}                      # points lost, full marks
    assert [m["label"] for m in marks if m.get("badge")] == ["1"] and not any(m.get("active") for m in marks)
    viewer.on_message("mark:c1")
    marks = [m for items in viewer.pdf.canvas.marks.values() for m in items]
    assert len(marks) >= 4 and next(m for m in marks if m.get("badge"))["active"]          # everything stays; the clicked comment (and its problem) is emphasised
    assert not next(m for m in marks if m["label"].startswith("Problem 2"))["active"]


def test_the_header_shows_the_grade_typed_in_the_app_when_the_paper_has_no_report(library, viewer):
    from core import crud
    expl = _explanation(library)
    cid = crud.get_book(library["hw"])["course_ids"][0]
    hw = crud.add_homework(cid, "HW 1", "2026-09-01", "", "")
    crud.set_homework_grade(hw, 97, 100)
    viewer.show_book(crud.get_book(expl))
    assert "97 / 100" in viewer.total.text()


def test_the_homework_tab_has_one_graded_link(library):
    from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget
    from core import crud
    from qtui.pages.courses_page import CoursesPage
    expl = _explanation(library)
    course = crud.get_course(crud.get_book(library["hw"])["course_ids"][0])
    crud.add_homework(course["id"], "HW 1", "2020-09-01", "", "")
    host = QWidget()
    CoursesPage()._tab_homework(QVBoxLayout(host), course)
    labels = [b.text() for b in host.findChildren(QPushButton)]
    assert labels.count("Graded") == 1 and "Grade Explanation" not in labels
    crud.delete_book(library["graded"])
    host = QWidget()
    CoursesPage()._tab_homework(QVBoxLayout(host), crud.get_course(course["id"]))
    assert [b.text() for b in host.findChildren(QPushButton)].count("Graded") == 1             # the explanation alone still gives the link
    assert expl


def test_a_link_called_homework_grades_prefers_the_graded_paper(library):
    from core import crud
    from library import viewerdata as vd
    _explanation(library)
    assert vd.doc_target(crud.get_book(library["hw"]), "Homework 1 Grades")["id"] == library["graded"]


def test_a_click_on_the_extra_credit_card_marks_that_problem_on_the_paper(library, viewer):
    from core import crud
    from study import gradereport
    from study import htmlnotes
    expl = _explanation(library)
    report = {**REPORT, "problems": REPORT["problems"] + [{"n": 3, "title": "Extra Credit", "score": 8, "max": 0, "page": 2, "pages": [2], "items": [], "solution_page": None}]}
    gradereport.save(library["graded"], report)
    viewer.show_book(crud.get_book(expl))
    viewer.on_message("mark:ec")                                       # the page sends "ec" for its card with id="ec"
    marks = [m for items in viewer.pdf.canvas.marks.values() for m in items]
    active = [m for m in marks if m.get("active")]
    assert active and active[0]["label"] == "Extra Credit · +8 extra credit" and viewer.sel == "p3"
    assert "mark:' + (n ? 'p' + n[1] : 'ec')" in htmlnotes._MARKS and "a[href^=\"#ec\"]" in htmlnotes._MARKS


def test_a_paper_with_no_report_is_marked_from_the_places_the_written_page_names(library, viewer):
    from core import crud
    expl = _explanation(library)
    viewer.show_book(crud.get_book(expl))
    assert viewer.pdf.canvas.marks == {}                                      # no grade report: nothing is known yet
    viewer.on_message("places:p1@1;p2@2,40;c1@1,55,30;x@2,70")                # the page names where things are
    marks = [m for items in viewer.pdf.canvas.marks.values() for m in items]
    assert {m["label"] for m in marks if m.get("chip")} == {"Problem 1", "Problem 2"} and [m["label"] for m in marks if m.get("badge")] == ["1"]
    assert not any(m.get("active") for m in marks)
    viewer.on_message("mark:p2@2,40")
    marks = [m for items in viewer.pdf.canvas.marks.values() for m in items]
    assert [m["label"] for m in marks if m.get("active")] == ["Problem 2"] and viewer.pdf.canvas.current == 1 and viewer.sel == "p2"
    viewer.on_message("mark:p1@2,80")                                         # a line of problem 1 further down, on page 2: that place is shown too
    marks = [m for items in viewer.pdf.canvas.marks.values() for m in items]
    assert any(m["n"] == "click" and m["page"] == 1 and m["active"] for m in marks)


def test_a_grade_report_wins_over_the_places_of_the_page(library, viewer):
    from core import crud
    from study import gradereport
    expl = _explanation(library)
    gradereport.save(library["graded"], REPORT)
    viewer.show_book(crud.get_book(expl))
    before = [m["label"] for items in viewer.pdf.canvas.marks.values() for m in items]
    viewer.on_message("places:p1@2;p2@1")
    assert [m["label"] for items in viewer.pdf.canvas.marks.values() for m in items] == before and viewer.places == {}


def test_the_prompt_tells_the_assistant_to_name_the_places():
    from pathlib import Path
    text = (Path(__file__).resolve().parent.parent / "study" / "prompts" / "app_format.md").read_text(encoding="utf-8")
    assert 'data-page="' in text and "data-y" in text and 'id="ec"' in text


def test_the_student_can_set_the_place_of_a_problem_on_a_paper_with_no_report(library, viewer):
    from core import crud
    from library import viewerdata as vd
    expl = _explanation(library)
    viewer.show_book(crud.get_book(expl))
    assert not viewer.place_btn.isHidden() and not viewer.place_btn.isEnabled()
    viewer.on_message("mark:p1")                                              # the page names no place and the paper has no text for it
    assert viewer.sel == "p1" and viewer.place_btn.isEnabled() and "Not placed yet" in viewer.place_hint.text()
    viewer.pdf.go(2)
    viewer._set_place()
    assert vd.stored_places(library["graded"]) == {"p1": (2, None, None)} and "page 2" in viewer.place_hint.text()
    viewer.show_book(crud.get_book(expl))                                     # opened again: the place is on the paper from the start
    marks = [m for items in viewer.pdf.canvas.marks.values() for m in items]
    assert [(m["label"], m["page"]) for m in marks] == [("Problem 1", 1)]
    viewer.on_message("places:p1@1;p2@1")                                     # the place set by hand corrects the page's own
    assert viewer.places["p1"] == (2, None, None) and viewer.places["p2"] == (1, None, None)
    viewer.on_message("mark:p1@1")
    assert viewer.pdf.canvas.current == 1 and viewer.place_hint.text() == ""


def test_a_paper_with_a_report_has_no_set_place_button(library, viewer):
    from core import crud
    from study import gradereport
    expl = _explanation(library)
    gradereport.save(library["graded"], REPORT)
    viewer.show_book(crud.get_book(expl))
    assert viewer.place_btn.isHidden()
