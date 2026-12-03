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


def test_a_source_line_is_read_in_its_many_forms():
    from library import sourcelinks as S
    assert S._page_list("2–9, 13") == [2, 3, 4, 5, 6, 7, 8, 9, 13] and S._page_list("pp. 2 to 4") == [2, 3, 4] and S._page_list("12–13 and 75") == [12, 13, 75]
    assert S._title_and_pages("Vorticity slides 2–4") == ("vorticity", [2, 3, 4]) and S._title_and_pages("slides pp. 2–3") == ("", [2, 3])
    assert S._title_and_pages("Perfect Gases 1-2") == ("perfect gases", [1, 2])


def test_lecture_options_name_the_deck_and_its_pages(course):
    from core import crud
    from library import sourcelinks as S
    note = crud.get_book(course["note"])
    for line, pages in (("Lec 3, slides 2-3", [2, 3]), ("Handwritten notes p. 9 · Lec 3 Intro slides 2–4", [2, 3, 4]), ("Lec 3 slides pp. 1–2", [1, 2]), ("Lecture slides pp. 3 to 4", [3, 4])):
        got = S.lecture_options(note, line)
        assert got and got[0][0]["id"] == course["slides"] and got[0][1] == pages, line
    assert S.lecture_options(note, "AAE 301 Lec 3, slides 1–2") == []                         # the lecture of another course
    assert S.lecture_source(note, "Lec 3, slides 2-3", "slide three")[1] == 3


def test_an_equation_is_found_on_the_page_and_boxed(course, tmp_path):
    import pymupdf
    from library import sourcelinks as S
    bag = S.tex_symbols(r"\[\class{v-F}{F} = \vr{K}{K}\,\frac{\Delta l}{L}\]")
    assert bag["F"] == 1 and bag["K"] == 1 and bag["Δ"] == 1 and bag["="] == 1 and "v" not in bag     # the names of \class and \vr are not part of the equation
    path = tmp_path / "deck.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 100), "Hooke's law states that stress is proportional to strain", fontsize=12)
    page.insert_text((90, 300), "F = K d l / L", fontsize=14)
    page.insert_text((72, 500), "where the spring constant depends on the material", fontsize=12)
    doc.save(str(path))
    rect, size, score = S.equation_rect(path, 1, r"F = K\,\frac{d\,l}{L}")
    assert 270 < rect[1] < 300 < rect[3] < 320 and size == (612.0, 792.0) and score > 0.6       # the line of the equation, not the text around it
    assert S.equation_rect(path, 1, r"\omega_z = \frac{\partial v}{\partial x}") is None          # an equation that is not on the page gets no box


def test_shift_click_on_an_equation_opens_its_page_with_a_box(qapp, course):
    import pymupdf
    from core.database import DATA_DIR
    from qtui.pages.notereader_page import NoteReaderPage
    path = DATA_DIR / "pdfs" / "slides3.pdf"
    doc = pymupdf.open(str(path))
    doc[1].insert_text((90, 300), "F = K d l / L", fontsize=14)                                # the equation is on slide 2
    doc.saveIncr()
    doc.close()
    page = NoteReaderPage()
    page.resize(1300, 800)
    page.show()
    notes = next(w for w in page.windows if w.win["type"] == "notes")
    payload = {"note": course["note"], "src": "Lec 3, slides 2-3", "vk": "", "ctx": "slide three", "head": "Intro", "eq": "(1)", "tex": r"F = K\,\frac{d\,l}{L}"}
    notes._message("eq:" + urllib.parse.quote(json.dumps(payload)))
    ref = next(w for w in page.windows if w.win["type"] == "reference" and w.win.get("book") == course["slides"])
    marks = ref.pdf.canvas.marks
    assert ref.pdf.canvas.current + 1 == 2 and list(marks) == [1] and marks[1][0]["label"] == "Equation (1)"     # the page the equation is on (not the one the words fit), boxed
    notes._message("eq:" + urllib.parse.quote(json.dumps({**payload, "tex": r"\omega = 2\pi f"})))
    assert ref.pdf.canvas.marks == {}                                                          # not found on its pages: the page opens without a box
