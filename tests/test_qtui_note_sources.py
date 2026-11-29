"""A slide number and an equation of a note lead to their source (lecture slides, lecture notes, textbook) in a Reference window of the Note Reader."""
import json
import os
import urllib.parse

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

NOTE = """<!doctype html><html><head><title>Lec 3 Notes</title></head><body><section id="s1"><h2>Intro</h2>
<div class="src"><span>Lec 3, slides 2-3</span><span class="vk">V&K III p. 5</span></div><div class="eqb"><span class="eqn">(1)</span></div>
<p>Compare with Lec 3 slide 2.</p></section></body></html>"""


def _pdf(path, texts):
    import pymupdf
    if path.exists():                                   # a window of an earlier test may still hold the file open (Windows)
        return
    doc = pymupdf.open()
    for t in texts:
        page = doc.new_page(width=612, height=792)
        page.insert_text((72, 100), t, fontsize=13)
    doc.save(str(path))


@pytest.fixture
def course(fresh_data):
    from core import crud
    from core.database import DATA_DIR
    folder = DATA_DIR / "pdfs"
    folder.mkdir(exist_ok=True)
    _pdf(folder / "slides3.pdf", ["slide one", "slide two", "slide three", "slide four"])
    _pdf(folder / "book.pdf", ["1", "2", "3", "4", "5", "6", "7"])
    (folder / "note3.html").write_text(NOTE, encoding="utf-8")
    cid = crud.add_course("AE 2", "Course", "Fall 2026", 0, "Active")
    ids = {}
    for key, title, name, kind, lecture in (("slides", "Lecture 3", "slides3.pdf", "Lecture Notes", "3"), ("book", "V&K Textbook", "book.pdf", "Textbook", ""), ("note", "Lec 3 Notes", "note3.html", "Notes", "3")):
        ids[key] = crud.add_book(title, None, None, "pdfs/" + name, 2, [cid], kind, None, lecture)
    return ids


def test_a_slide_number_finds_the_lecture_slides(course):
    from library import sourcelinks
    deck, page = sourcelinks.slide_target(f"slide:{course['note']}:3:2")
    assert deck["id"] == course["slides"] and page == 2
    deck, page = sourcelinks.slide_target(f"slide:{course['note']}::4")                    # no lecture named: the note's own
    assert deck["id"] == course["slides"] and page == 4
    assert sourcelinks.slide_target(f"slide:{course['note']}:9:1") is None                   # no slides of lecture 9


def test_an_equation_goes_to_its_lecture_slide_or_with_shift_to_the_textbook(course):
    from library import sourcelinks
    payload = {"note": course["note"], "src": "Lec 3, slides 2-3", "vk": "V&K III p. 5", "ctx": "slide three", "head": "Intro", "shift": False}
    deck, page = sourcelinks.equation_target(payload)
    assert deck["id"] == course["slides"] and page == 3                                       # the page of the range with the words of the equation
    book, page = sourcelinks.equation_target({**payload, "shift": True})
    assert book["id"] == course["book"]
    assert sourcelinks.equation_target({**payload, "src": "", "vk": ""}) is None


def test_the_note_page_carries_the_scripts_that_report_clicks(course):
    from core import crud
    from qtui import notehtml
    note = crud.get_book(course["note"])
    page = notehtml.note_html(note, NOTE)
    assert "sa-slide" in page and "sendEq" in page and "__saSend" in page and "lab_tab_sink" not in page.split("sendEq", 1)[1][:400]


def test_a_click_on_an_equation_opens_the_source_in_a_reference_window(qapp, course):
    from qtui.pages.notereader_page import NoteReaderPage
    page = NoteReaderPage()
    page.resize(1300, 800)
    page.show()
    notes = next(w for w in page.windows if w.win["type"] == "notes")
    before = len(page.windows)
    payload = {"note": course["note"], "src": "Lec 3, slides 2-3", "vk": "", "ctx": "slide three", "head": "Intro", "shift": False}
    notes._message("eq:" + urllib.parse.quote(json.dumps(payload)))
    refs = [w for w in page.windows if w.win["type"] == "reference" and w.win.get("book") == course["slides"]]
    assert len(refs) == 1 and len(page.windows) == min(before + 1, 3)
    assert refs[0].pdf.canvas.current + 1 == 3
    notes._message(f"slide:{course['note']}:3:2")                                              # the same window shows another page
    assert len([w for w in page.windows if w.win.get("book") == course["slides"]]) == 1 and refs[0].pdf.canvas.current + 1 == 2


def test_the_pages_carry_the_webchannel_script_themselves(course):
    """A page set with an https base address cannot load qrc: addresses, so a `src` tag left `QWebChannel` undefined and no click ever reached Python."""
    from core import crud
    from qtui import notehtml, panelhtml, quizhtml, theme, webchannel
    colors = theme.colors(system_dark=True)
    assert "QWebChannel" in webchannel.script_tag() and "qrc:///qtwebchannel" not in webchannel.script_tag()
    assert 'src="qrc:///qtwebchannel' not in notehtml.note_html(crud.get_book(course["note"]), NOTE)
    assert 'src="qrc:///qtwebchannel' not in panelhtml.wrap("x", colors)
    assert 'src="qrc:///qtwebchannel' not in quizhtml.page(colors, "")
