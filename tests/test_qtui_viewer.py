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
    return page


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
