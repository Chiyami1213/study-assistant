"""The native (Qt) interface: its pure parts (colors, the eye rest logic) and a smoke test of the window drawn without a screen."""
import os

import pytest

from qtui import theme
from qtui.eyerest import EyeRest

CFG = {"rest_seconds": 20, "sound": False, "max_skips": 2, "required_minutes": 5}


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_the_palette_follows_the_appearance_and_the_color_theme():
    assert theme.resolve_mode("light", True) == "light" and theme.resolve_mode("dark", False) == "dark"
    assert theme.resolve_mode("device", True) == "dark" and theme.resolve_mode("device", False) == "light"
    dark, light = theme.colors("dark", "ocean"), theme.colors("light", "ocean")
    assert dark["mode"] == "dark" and light["mode"] == "light" and dark["bg"] != light["bg"]
    assert theme.colors("dark", "plum")["primary"] != theme.colors("dark", "forest")["primary"]
    sheet = theme.stylesheet(dark)
    assert dark["bg"] in sheet and dark["primary"] in sheet and "QPushButton#nav" in sheet


def test_the_eye_rest_asks_after_twenty_minutes_and_forces_a_rest_after_too_many_skips():
    clock = Clock()
    er = EyeRest(CFG, clock)
    assert er.tick() is None
    clock.t += 1199
    assert er.tick() is None
    clock.t += 2
    assert er.tick() == "ask" and er.tick() is None                  # one offer at a time
    assert er.refuse() is False                                       # first skip
    clock.t += 1201
    assert er.tick() == "ask"
    assert er.refuse() is True                                        # the second skip in a row: a warning
    clock.t += 1201
    assert er.tick() == "force" and er.forced_left() == 300           # the third reminder is a required rest
    clock.t += 301
    assert er.forced_left() == 0
    er.end_force()
    assert er.refused == 0 and er.tick() is None


def test_taking_a_rest_forgets_the_skips_and_restarts_the_twenty_minutes():
    clock = Clock()
    er = EyeRest(CFG, clock)
    clock.t += 1201
    assert er.tick() == "ask"
    er.refuse()
    clock.t += 600
    assert er.rest_now() is True                                      # Rest Now: counts as the eye rest
    assert er.refused == 0 and er.next == clock.t + 1200
    er.finished()
    clock.t += 1199
    assert er.tick() is None                                          # the 20 minutes started again at that moment
    clock.t += 2
    assert er.tick() == "ask"


def test_rest_now_cannot_replace_a_required_rest():
    clock = Clock()
    er = EyeRest({**CFG, "max_skips": 0}, clock)
    clock.t += 1201
    assert er.tick() == "force"
    assert er.rest_now() is False


@pytest.fixture(scope="module")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_the_window_has_the_menu_the_settings_page_and_rest_now(qapp, fresh_data):
    from core import crud, settings
    from qtui.window import MainWindow
    cid = crud.add_course("QT 1", "Native", "Fall 2026", 0, "Active")
    w = MainWindow()
    w.show()
    qapp.processEvents()
    assert set(w.sidebar.buttons) == {"Home", "Calendar", "Library", "Note Reader", "Quiz", "Courses", "Rest Now", "Settings"}
    w.choose_course(cid)
    assert w.page == "Courses" and w.course == cid and cid in w.sidebar.courses.course_buttons and not w.sidebar.courses.isVisibleTo(w.sidebar)      # the closed rail shows no list of courses
    w.sidebar._set_w(270)                                                                                                                                      # the open menu does
    assert w.sidebar.courses.isVisibleTo(w.sidebar)
    w.sidebar._set_w(76)
    w.show_page("Settings")
    assert w.stack.currentWidget() is w.settings_page
    # a change on the Settings page is saved
    from PySide6.QtWidgets import QSpinBox
    spins = w.settings_page.findChildren(QSpinBox)
    assert len(spins) == 3                                            # rest length, skips, required rest (the quiz and home settings open from the gear on those pages)
    from qtui import page_settings
    quiz_window = page_settings.QuizSettingsDialog({})                  # kept: its spin box lives as long as the window
    quiz_window.findChildren(QSpinBox)[0].setValue(9)
    assert settings.get_quiz()["speed_seconds"] == 9
    settings.set_quiz(speed_seconds=5)
    w.settings_page._set_theme("plum")
    assert settings.get_color_theme() == "plum"
    settings.set_color_theme("graphite")
    # Rest Now starts the rest card at once and the reminder starts again
    w.rest.rest_now()
    assert w.rest.mode == "rest" and w.rest.overlay.isVisibleTo(w) and w.rest.logic.refused == 0
    w.confirm_quit = False
    w.close()


def _books(n, kind="Homework", course=None):
    from core import crud
    from core.database import DATA_DIR, stored_path
    (DATA_DIR / "pdfs").mkdir(parents=True, exist_ok=True)
    ids = []
    for i in range(n):
        f = DATA_DIR / "pdfs" / f"qt_{kind}_{i}.html"
        f.write_text("<html><body>x</body></html>", encoding="utf-8")
        ids.append(crud.add_book(f"{kind} {i + 1}", "", "", stored_path(f), None, [course] if course else [], kind, "2026", str(i + 1)))
    return ids


def test_the_library_page_groups_searches_edits_and_removes(qapp, fresh_data, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    from core import crud
    from qtui.library_dialogs import EditBookDialog, RemoveDialog
    from qtui.pages.library_page import BookCard, LibraryPage
    cid = crud.add_course("QT 2", "Library", "Fall 2026", 0, "Active")
    hw = _books(3, "Homework", cid)
    notes = _books(2, "Notes", cid)
    page = LibraryPage()
    assert page.count.text().startswith("5 Titles")
    # the overview is a tile for each type; a click on a tile shows its files, grouped by course
    page._open_tile("Homework")
    cards = page.body.findChildren(BookCard)
    assert sorted(c.book["title"] for c in cards) == ["Homework 1", "Homework 2", "Homework 3"]
    page._set_view("Details")
    assert page.body.findChildren(__import__("PySide6.QtWidgets", fromlist=["QTableWidget"]).QTableWidget)
    # the search looks at titles, types, authors and courses, whatever is open
    page._search("notes 2")
    assert page.count.text().startswith("1 Title")
    page._search("")
    # edit: the details are saved, the courses too
    dlg = EditBookDialog(crud.get_book(hw[0]))
    dlg.title.setText("Problem Set One")
    dlg.kind.setCurrentText("Homework")
    dlg.lecture.setText("1")
    dlg._save()
    assert crud.get_book(hw[0])["title"] == "Problem Set One"
    # remove many: the rows, the stored copies
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.Yes)
    rm = RemoveDialog()
    rm.ticked = {hw[1], hw[2]}
    rm._remove()
    assert rm.removed == 2 and crud.get_book(hw[1]) is None and crud.get_book(hw[0]) is not None
    page.refresh()
    page._back()
    assert page.count.text().startswith("3 Titles")


def test_the_import_confirmation_returns_what_was_edited_and_ticked(qapp, fresh_data, tmp_path):
    from core import crud
    from qtui.library_dialogs import ImportDialog
    from library import importer as LI
    course = crud.add_course("QT 3", "Import", "Fall 2026", 0, "Active")
    files = []
    for name in ("QT3 Homework 4.html", "QT3 Lecture 2 Notes.html"):
        p = tmp_path / name
        p.write_text("<html><title>x</title><body>hello</body></html>", encoding="utf-8")
        st = p.stat()
        files.append((p.name, p.name, st.st_size, st.st_mtime, (lambda p=p: p.read_bytes())))
    candidates = LI.classify(files, {}, course)
    assert len(candidates) == 2 and all(c.status == "New" for c in candidates)
    dlg = ImportDialog(candidates)
    names = {c.name: r for r, c in enumerate(dlg.candidates)}
    r = names["QT3 Homework 4.html"]
    dlg.table.cellWidget(r, 4).setText("Homework Four")                 # the title is edited
    dlg.table.cellWidget(names["QT3 Lecture 2 Notes.html"], 0).setChecked(False)           # this one is not imported
    chosen = dlg.chosen()
    assert [c.name for c in chosen] == ["QT3 Homework 4.html"] and chosen[0].title == "Homework Four"
    added, replaced, problems = LI.import_all(chosen, False, course)
    assert (added, replaced, problems) == (1, 0, [])
    assert [b["title"] for b in crud.list_books() if course in b["course_ids"]] == ["Homework Four"]


def test_question_text_keeps_its_math_for_mathjax_and_cards_show_their_state():
    from qtui import quizhtml
    assert quizhtml.md("Find **x** if $a<b$ and `y`") == "Find <b>x</b> if $a&lt;b$ and <code>y</code>"
    assert quizhtml.md("one\n\ntwo") == "one<br><br>two"
    q = {"kind": "mc", "q": "What is $x$?", "o": ["one", "two"], "a": 1, "e": "Because.", "ofb": ["wrong because", ""]}
    run = {"qs": [q], "order": [0], "res": {0: {"chosen": 0}}, "mode": "each", "part": "concept"}
    locked = quizhtml.card_inner(run, 0)
    assert "opt wrong" in locked and "opt right" in locked and "Not correct." in locked and "wrong because" in locked and "Because." in locked and "disabled" in locked
    run["mode"], run["res"] = "end", {0: {"chosen": 1, "hint": True}}
    open_ = quizhtml.card_inner(run, 0)
    assert "opt chosen" in open_ and "Not correct" not in open_ and "Hint used" in open_ and "Check Notes" in open_
    run["part"] = "speed"
    assert "Check Notes" not in quizhtml.card_inner(run, 0)                      # no notes and no hint in a speed round
    page = quizhtml.page({"bg": "#000", "bg2": "#111", "text": "#fff", "border": "#333", "card": "#222", "accent": "#48f", "primary": "#f44", "input": "#222"}, "<p>x</p>")
    assert "QWebChannel" in page and "mathjax" in page


def test_the_quiz_page_takes_a_quiz_saves_it_for_later_and_records_the_attempt(qapp, fresh_data):
    from core import crud
    from core.database import DATA_DIR, stored_path
    from qtui import theme
    from qtui.pages.quiz_page import QuizPage
    cid = crud.add_course("QT 4", "Quiz", "Fall 2026", 0, "Active")
    f = DATA_DIR / "pdfs" / "qt_quiz_note.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text('<html><body><section id="s1"><h2>One</h2></section><script>const Q=[["What?",["a","b"],0,"because"],["Why?",["c","d"],1,"since"],["Who?",["e","f"],0,"so"]];</script></body></html>', encoding="utf-8")
    bid = crud.add_book("Chapter 1 Notes", "", "", stored_path(f), None, [cid], "Notes", "2026", "1")
    page = QuizPage(theme.colors("dark", "graphite"))
    page.set_course(cid)
    page.reload_courses(select=cid)
    assert page.course["id"] == cid
    chapters = page_chapters = __import__("study.quizrun", fromlist=["x"]).course_chapters(page.course)
    assert len(chapters) == 1 and len(chapters[0]["questions"]) == 3
    page.start(chapters[0], "concept")
    run = page.run
    assert run["phase"] == "run" and len(run["order"]) == 3
    page.on_act("pick", run["order"][0], 1)
    page.on_act("hint", run["order"][1], 0)
    assert run["res"][run["order"][0]]["chosen"] == 1 and run["res"][run["order"][1]]["hint"]
    page.save_for_later()                                                         # kept in the data folder, resumable
    assert page.run is None and page.stack.currentWidget() is page.scroll
    page.show_list()
    page.resume(chapters[0], "concept")
    assert page.run is not None and page.run["res"][page.run["order"][0]]["chosen"] == 1
    for qi in page.run["order"]:                                                  # answer everything, the right answer each time
        page.on_act("pick", qi, page.run["qs"][qi]["a"])
    page.finish()
    assert page.run["phase"] == "done" and page.run["correct"] == 3
    s = crud.quiz_stats(cid)[bid]
    assert (s["last_correct"], s["last_total"]) == (3, 3) and set(s["parts"]) == {"concept"}
    from study import quizrun
    assert quizrun.saved_progress(cid, bid, "concept") is None                    # the saved copy went when the resumed quiz was finished
    page.leave()
    page.view_attempts(chapters[0])
    assert page.run == {"phase": "view"}
    page.leave()
    page.view_attempts(chapters[0], "concept")                                    # one quiz of the chapter: its own View
    assert page.run == {"phase": "view"} and "Conceptual Questions" in page.run_title.text()
    page.leave()
    page.run = None
    page.view_attempts(chapters[0], "speed")                                      # no attempts of the speed round: nothing opens
    assert page.run is None
    page.show_list()
    from PySide6.QtWidgets import QPushButton
    assert [b for b in page.findChildren(QPushButton) if b.text().strip() == "View"]   # the View button sits on the quiz that has attempts


def test_the_courses_page_lists_filters_opens_a_course_and_edits_it(qapp, fresh_data):
    from core import crud
    from qtui.course_dialogs import AddCourseDialog, EditCourseDialog
    from PySide6.QtWidgets import QToolButton
    from qtui.pages.courses_page import CourseTile, CoursesPage
    a = crud.add_course("QT 10", "Alpha", "Fall 2026", 0, "Active")
    crud.add_course("QT 11", "Beta", "Fall 2026", 0, "Completed")
    page = CoursesPage()
    assert [t.course["id"] for t in page.findChildren(CourseTile)] == [a]                 # the Active tab is the usual one
    page._set_filter("All")
    assert len(page.findChildren(CourseTile)) == 2
    page._set_filter("Completed")
    assert [t.course["name"] for t in page.findChildren(CourseTile)] == ["Beta"]
    # the ⋯ menu of a tile has Status: the current one ticked; another moves the course to that tab
    tile = page.findChildren(CourseTile)[0]
    status = next(a.menu() for a in tile.findChild(QToolButton).menu().actions() if a.text() == "Status")
    assert [(x.text(), x.isChecked()) for x in status.actions()] == [("Active", False), ("Self-Study", False), ("Completed", True)]
    next(x for x in status.actions() if x.text() == "Active").trigger()
    assert crud.course_status(crud.get_course(tile.course["id"])) == "Active"
    qapp.processEvents()
    page._set_filter("Active")
    assert len(page.findChildren(CourseTile)) == 2
    crud.set_course_status(tile.course["id"], "Completed")
    # a course page with its six tabs; each is built when it is chosen
    page.open_course(a)
    assert [page.tabs.tabText(i) for i in range(page.tabs.count())] == ["Overview", "Homework", "Exams", "Outline", "Resources", "Quiz"]
    for i in range(page.tabs.count()):
        page.tabs.setCurrentIndex(i)
    crud.add_homework(a, "HW 1", "2099-12-01", "", "")
    page.tabs.setCurrentIndex(1)
    # adding and editing
    add = AddCourseDialog()
    add.name.setText("Gamma")
    add.code.setText("QT 12")
    add._save()
    assert crud.get_course(add.course_id)["name"] == "Gamma"
    edit = EditCourseDialog(crud.get_course(add.course_id))
    edit.name.setText("Gamma Two")
    edit.sem.setText("Spring 2027")
    edit._save()
    assert crud.get_course(add.course_id)["name"] == "Gamma Two" and crud.get_course(add.course_id)["semester"] == "Spring 2027"
    edit2 = EditCourseDialog(crud.get_course(add.course_id))
    edit2.status.setCurrentText("Self-Study")
    edit2._save()
    assert crud.course_status(crud.get_course(add.course_id)) == "Self-Study"
    page.show_grid()


def test_the_window_opens_a_course_from_the_menu_and_its_quiz(qapp, fresh_data):
    from core import crud
    from qtui.window import MainWindow
    cid = crud.add_course("QT 13", "Menu", "Fall 2026", 0, "Active")
    w = MainWindow()
    w.choose_course(cid)
    assert w.page == "Courses" and w.courses.course["id"] == cid and w.stack.currentWidget() is w.courses
    w.courses.quiz_requested.emit(cid)
    assert w.page == "Quiz" and w.quiz.course["id"] == cid


def test_home_lists_the_work_due_and_a_check_marks_it_done_and_undo_puts_it_back(qapp, fresh_data):
    from core import crud
    from library import homedata
    from qtui.pages.home_page import HomePage
    cid = crud.add_course("QT 20", "Home", "Fall 2026", 0, "Active")
    hid = crud.add_homework(cid, "HW 9", "2099-12-01", "", "")
    page = HomePage()
    courses = crud.list_courses(active_only=True)
    homework = {c["id"]: crud.list_homework(c["id"]) for c in courses}
    items = homedata.upcoming_items(courses, homework)
    assert [(i[2], i[3]) for i in items] == [("HW 9", "Homework")]
    assert homedata.progress(courses, homework)[0][1:] == (0, 1)
    assert "HW 9" in "".join(l.text() for l in page.findChildren(__import__("PySide6.QtWidgets", fromlist=["QLabel"]).QLabel))
    page._complete("Homework", hid)                                     # the check: done on Home, and in the Task List when it is the same work
    assert crud.list_homework(cid)[0]["status"] == "verified"
    homework = {c["id"]: crud.list_homework(c["id"]) for c in courses}
    assert homedata.upcoming_items(courses, homework) == [] and [r[1] for r in homedata.completed_items(courses, homework)] == ["HW 9"]
    page._undo("Homework", hid)
    assert crud.list_homework(cid)[0]["status"] == "todo"


def test_the_calendar_draws_week_day_and_month_and_the_task_list_works(qapp, fresh_data):
    from datetime import date, timedelta
    from core import crud
    from planner import task_store, timeutil, store as planner_store
    from qtui import theme
    from qtui.pages.calendar_page import CalendarPage
    from qtui.task_dialogs import TaskDialog
    cid = crud.add_course("QT 30", "Calendar", "Fall 2026", 0, "Active")
    tz = planner_store.get_term().zone
    due = timeutil.to_utc(date.today() + timedelta(days=3), __import__("datetime").time(23, 0), tz)
    tid = task_store.add_task("Read Chapter 2", cid, "Reading", due)
    page = CalendarPage(theme.colors("dark", "graphite"))
    page.refresh()
    assert page.grid.data is not None and len(page.grid.days) == 7                       # the week
    page._set_view("Day")
    assert len(page.grid.days) == 1
    page._set_view("Month")
    assert page.cstack.currentWidget() is page.mscroll and page.span.text()              # the month
    page._step(1)
    page._today()
    page._set_view("Week")
    page._step(-1)
    assert page.grid.days[0] < date.today()
    # the Task List: the task is listed with its time left and cushion, and a check marks it done
    page._set_page("Task List")
    assert page.stack.currentWidget() is page.tasks
    labels = "".join(l.text() for l in page.tasks.findChildren(__import__("PySide6.QtWidgets", fromlist=["QLabel"]).QLabel))
    assert "Read Chapter 2" in labels and "left" in labels
    page.tasks._done(task_store.get_task(tid), True)
    assert task_store.get_task(tid).is_done
    # add a task through the window
    dlg = TaskDialog(None, cid, False)
    dlg.title.setText("Lab Report")
    dlg.category.setCurrentText("Lab")
    dlg._save()
    assert [t.title for t in task_store.list_tasks() if t.category == "Lab"] == ["Lab Report"]
    edit = TaskDialog(task_store.list_tasks()[-1].id, None, False)
    edit.title.setText("Lab Report 1")
    edit.estimate.setValue(90)
    edit._save()
    assert task_store.list_tasks()[-1].title == "Lab Report 1" and task_store.list_tasks()[-1].estimate_minutes == 90


def test_a_note_for_the_native_reader_keeps_its_highlights_in_the_stored_page(qapp, fresh_data):
    import base64
    import json
    from core import crud
    from core.database import DATA_DIR, data_path, stored_path
    from qtui import notehtml
    f = DATA_DIR / "pdfs" / "qt_hl_note.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("<html><head><title>T</title></head><body><section id='s1'><h2>One</h2></section></body></html>", encoding="utf-8")
    cid = crud.add_course("QT 40", "Notes", "Fall 2026", 0, "Active")
    bid = crud.add_book("Guide", "", "", stored_path(f), None, [cid], "Notes", "2026", "1")
    book = crud.get_book(bid)
    page = notehtml.note_html(book, f.read_text(encoding="utf-8"), "s1")
    assert "QWebChannel" in page and "highlight(BOOK" in page and "RESTORED = null" in page          # nothing saved yet
    # the page reports a highlight: it is written into the stored page
    key = "sg:T:highlights"
    msg = base64.b64encode(json.dumps({"key": key, "value": "[1,2]"}).encode()).decode()
    notehtml.HighlightBridge().highlight(str(bid), msg)
    assert 'id="sa-highlights"' in data_path(book["pdf_path"]).read_text(encoding="utf-8")
    again = notehtml.note_html(crud.get_book(bid), data_path(book["pdf_path"]).read_text(encoding="utf-8"), "s1")
    assert '"value": "[1,2]"' in again and "sa-highlights" not in again.split("RESTORED")[0]          # handed back to the page, and the block is not shown twice


def test_the_note_reader_shows_notes_with_tabs_and_a_pdf_and_remembers_them(qapp, fresh_data):
    import pymupdf
    from core import crud, settings
    from core.database import DATA_DIR, stored_path
    from qtui.pages.notereader_page import NoteReaderPage
    cid = crud.add_course("QT 41", "Reader", "Fall 2026", 0, "Active")
    note = DATA_DIR / "pdfs" / "qt_reader_note.html"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text('<html><body><section id="s1"><h2>One</h2><p>text</p></section><section id="quiz"><h2>Quiz</h2></section>'
                    '<section id="errata"><h2>Errata</h2></section></body></html>', encoding="utf-8")
    nid = crud.add_book("Chapter 1 Notes", "", "", stored_path(note), None, [cid], "Notes", "2026", "1")
    pdf = DATA_DIR / "pdfs" / "qt_reader_book.pdf"
    doc = pymupdf.open()
    for i in range(3):
        doc.new_page().insert_text((72, 72), f"page {i + 1}")
    doc.save(str(pdf))
    doc.close()
    pid = crud.add_book("The Book", "", "", stored_path(pdf), 3, [cid], "Textbook", "2026")
    settings.set_lab({"windows": [{"id": "r1", "type": "reference", "book": pid}, {"id": "n1", "type": "notes"}], "course": cid})
    page = NoteReaderPage()
    kinds = {w.win["type"]: w for w in page.windows}
    nw, rw = kinds["notes"], kinds["reference"]
    assert [nw.tabs.tabText(i) for i in range(nw.tabs.count())] == ["Notes", "Quiz", "Errata"] and nw.book["id"] == nid
    nw.tabs.setCurrentIndex(2)
    assert settings.get_lab()["tabs"][str(nid)] == "Errata"                             # the tab the note was left on is remembered
    assert rw.book["id"] == pid and rw.pdf.doc.pageCount() == 3
    rw._remember_page(2)
    assert settings.get_lab()["pages"][str(pid)] == 2
    # windows: a third can be added, and the saved list follows
    page._add("reference")
    assert len(page.windows) == 3 and not page.add.isEnabled() and [w["id"] for w in settings.get_lab()["windows"]] == ["r1", "n1", "r2"]
    page._close("r2")
    assert len(page.windows) == 2 and page.add.isEnabled()


def test_each_section_of_the_menu_has_an_arrow_that_folds_its_courses(qapp, fresh_data):
    from PySide6.QtWidgets import QPushButton
    from core import crud, settings
    from qtui.sidebar import Sidebar
    crud.add_course("QT 70", "Menu Course", "Fall 2026", 0, "Active")
    crud.add_course("QT 71", "Self Course", "Fall 2026", 0, "Self-Study")
    bar = Sidebar()
    bar.refresh_courses()
    arrows = bar.courses.findChildren(QPushButton, "navarrow")
    assert len(arrows) == 2 and len(bar.courses.course_buttons) == 2
    arrows[0].click()                                                       # the first section (Active) is folded: its courses slide shut (at once while the menu is not on the screen)
    assert "Active" in settings.get_collapsed() and bar.courses.sections["Active"][0].isHidden() and not bar.courses.sections["Self-Study"][0].isHidden()
    bar.courses.findChildren(QPushButton, "navarrow")[0].click()            # and unfolded again
    assert "Active" not in settings.get_collapsed() and not bar.courses.sections["Active"][0].isHidden()


def test_the_grade_donut_gives_each_part_its_own_chart_color_and_a_share_of_the_circle(qapp):
    from qtui import theme
    from qtui.widgets import GradePie
    rows = [{"item": "Homework", "percent": 40}, {"item": "Midterms", "percent": 30}, {"item": "Final", "percent": 30}]
    c = theme.colors(system_dark=True)
    pie = GradePie(rows, "B", "85.3% now", c)
    spans = list(pie._spans())
    assert [round(s[2]) for s in spans] == [144, 108, 108] and abs(sum(s[2] for s in spans) - 360) < 1e-6
    assert pie.slice_color(0).name() == c["s1"] and pie.slice_color(1).name() == c["s2"] and pie.slice_color(8).name() == c["s1"]      # eight colors, then they repeat
    assert not pie.grab().isNull()


def test_f5_reads_the_open_page_again(qapp, fresh_data):
    from PySide6.QtGui import QShortcut
    from core import crud, settings
    from qtui.window import MainWindow
    settings.set_tutorial(mode="dismissed", welcomed=True)                       # no welcome window
    win = MainWindow()
    keys = {s.key().toString() for s in win.findChildren(QShortcut)}
    assert "F5" in keys and "Ctrl+F5" in keys
    win.show_page("Courses")
    before = len(win.sidebar.courses.course_buttons)
    crud.add_course("QT 80", "Added Elsewhere", "Fall 2026", 0, "Active")       # a change the window was not told about
    win.refresh_page()                                                           # what F5 does
    assert len(win.sidebar.courses.course_buttons) == before + 1
    for name in ("Home", "Calendar", "Library", "Note Reader", "Quiz", "Settings"):
        win.show_page(name)
        win.refresh_page()                                                       # every page can be refreshed


def test_a_task_is_renamed_by_clicking_its_name(qapp, fresh_data):
    from PySide6.QtWidgets import QLineEdit
    from planner import task_store
    from qtui.pages.tasklist_page import NameCell, TaskListPage
    task_id = task_store.add_task("Old Name", None, "Homework", None, 60, None, personal=True)
    page = TaskListPage()
    page.resize(1200, 700)
    page.show()
    page.refresh()
    cell = page.findChildren(NameCell)[0]
    cell.start()
    cell.edit.setText("New Name")
    cell.edit.editingFinished.emit()                                         # Enter, or leaving the box
    assert task_store.get_task(task_id).title == "New Name"
    page.refresh()
    cell = page.findChildren(NameCell)[0]
    cell.start()
    cell.edit.setText("   ")
    cell.edit.editingFinished.emit()                                         # an empty name is not saved
    assert task_store.get_task(task_id).title == "New Name"


def test_the_font_style_of_settings_changes_the_text_font_of_the_window(qapp, fresh_data):
    from PySide6.QtWidgets import QLabel
    from core import settings
    from qtui import theme
    from qtui.window import MainWindow
    settings.set_tutorial(mode="dismissed", welcomed=True)
    assert settings.get_font() == "quicksand" and theme.colors()["font"] == "Quicksand"              # the default
    win = MainWindow()
    for key, family in (("atkinson", "Atkinson Hyperlegible"), ("source", "Source Sans Pro"), ("quicksand", "Quicksand")):
        settings.set_font(key)
        win.apply_theme()
        label = win.home.findChildren(QLabel)[0]
        label.ensurePolished()
        assert label.font().family() == family, (key, label.font().family())                 # the family the style sheet asks for (the font files are loaded by the program, not by the tests)
    settings.set_font("nonsense")
    assert settings.get_font() == "quicksand"
    from qtui import webfont
    assert "font-face" in webfont.css() and "Quicksand" in webfont.css()


def test_the_quiz_main_page_has_a_tile_for_each_course_with_quizzes(qapp, fresh_data):
    from core import crud, settings
    from core.database import DATA_DIR, stored_path
    from qtui.pages.quiz_page import QuizTile
    from qtui.window import MainWindow
    settings.set_tutorial(mode="dismissed", welcomed=True)
    has = crud.add_course("QT 21", "Has Quizzes", "Fall 2026", 0, "Active")
    crud.add_course("QT 22", "No Quizzes", "Fall 2026", 0, "Active")
    f = DATA_DIR / "pdfs" / "qt_quiz_home.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text('<html><body><section id="s1"><h2>One</h2></section><script>const Q=[["What?",["a","b"],0,"because"]];</script></body></html>', encoding="utf-8")
    crud.add_book("Chapter 1 Notes", "", "", stored_path(f), None, [has], "Notes", "2026", "1")
    w = MainWindow()
    w.show_page("Quiz")                                                           # the menu: the main page, not a course
    assert w.quiz.at_home and w.quiz.stack.currentWidget() is w.quiz.home_scroll and not w.quiz.courses.isVisibleTo(w.quiz)
    tiles = w.quiz.home_body.findChildren(QuizTile)
    assert [t.course["id"] for t in tiles] == [has]                              # a course with no quiz has no tile
    tiles[0].clicked.emit(has)
    assert not w.quiz.at_home and w.quiz.course["id"] == has and w.quiz.stack.currentWidget() is w.quiz.scroll
    w.quiz.all_btn.click()
    assert w.quiz.at_home
    w.open_quiz(has)                                                              # the Quiz tab of a course goes straight to its quizzes
    assert w.page == "Quiz" and not w.quiz.at_home and w.quiz.course["id"] == has


def test_task_list_boxes_are_edited_where_they_stand(qapp, fresh_data):
    from datetime import datetime, timezone
    from core import crud, settings
    from planner import task_store, tasks as T, timeutil
    from qtui.pages.tasklist_page import EditCell, TaskListPage, parse_minutes
    settings.set_tutorial(mode="dismissed", welcomed=True)
    assert [parse_minutes(x) for x in ("2h 30m", "2 h 30 min", "1.5h", "90", "2:30", "abc", "")] == [150, 150, 90, 90, 150, None, None]
    cid = crud.add_course("QT 31", "Edit Cells", "Fall 2026", 0, "Active")
    tid = task_store.add_task("Read it", cid, "Homework", datetime(2026, 12, 20, 18, 0, tzinfo=timezone.utc), 120)
    page = TaskListPage()
    page.refresh()
    cells = page.findChildren(EditCell)
    assert len(cells) == 3                                                             # category, due date, time still needed
    category, due, need = cells
    category.start()
    category.editor.setCurrentText("Exam")
    category.close_editor(True)
    assert task_store.get_task(tid).category == "Exam"
    page.refresh()
    need = page.findChildren(EditCell)[2]
    need.start()
    need.editor.setText("3 h")
    need.close_editor(True)
    assert task_store.get_task(tid).estimate_minutes == 180
    page.refresh()
    due = page.findChildren(EditCell)[1]
    due.start()
    from PySide6.QtCore import QDate
    due.editor.setDate(QDate(2026, 12, 22))
    due.close_editor(True)
    assert timeutil.to_local(task_store.get_task(tid).due, timeutil.zone("America/New_York")).day == 22


def test_closing_the_window_asks_first_and_stay_keeps_the_app_open(qapp, fresh_data, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    from core import settings
    from qtui.window import MainWindow
    settings.set_tutorial(mode="dismissed", welcomed=True)
    w = MainWindow()
    w.show()
    answers = []

    def pick(yes):
        def run(box):
            answers.append(box.text())
            btn = box.button(QMessageBox.Yes if yes else QMessageBox.No)
            monkeypatch.setattr(QMessageBox, "clickedButton", lambda self: btn)
            return 0
        return run
    monkeypatch.setattr(QMessageBox, "exec", pick(False))
    assert w.close() is False and w.isVisible()                          # Stay
    assert answers and "quit" in answers[0].lower()
    monkeypatch.setattr(QMessageBox, "exec", pick(True))
    assert w.close() is True and not w.isVisible()                       # Quit


def test_every_combo_box_opens_the_same_menu_as_the_sort_boxes(qapp, fresh_data, monkeypatch):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QComboBox
    from qtui import combomenu
    combomenu.install(qapp)
    box = QComboBox()
    box.addItems(["Homework", "Exam", "Quiz"])
    box.setCurrentIndex(1)
    box.resize(160, 30)
    box.show()
    menu = combomenu.build_menu(box)
    assert [a.text() for a in menu.actions()] == ["Homework", "Exam", "Quiz"] and [a.text() for a in menu.actions() if a.isChecked()] == ["Exam"]       # the chosen item has the tick
    signals = []
    box.activated.connect(lambda i: signals.append(("activated", i)))
    box.currentIndexChanged.connect(lambda i: signals.append(("changed", i)))
    combomenu.choose(box, menu.actions()[2])                                                  # the student picks Quiz
    assert box.currentText() == "Quiz" and ("changed", 2) in signals and ("activated", 2) in signals
    # a click on the box shows that menu (not the toolkit's own list); a box you type in keeps its own list
    shown = []
    monkeypatch.setattr(combomenu, "show_menu", lambda c: shown.append(c))
    QTest.mouseClick(box, Qt.LeftButton, Qt.NoModifier, QPoint(20, 10))
    qapp.processEvents()
    assert shown == [box]
    ed = QComboBox()
    ed.setEditable(True)
    ed.addItems(["a", "b"])
    ed.show()
    QTest.mouseClick(ed, Qt.LeftButton, Qt.NoModifier, QPoint(ed.width() - 8, 10))
    qapp.processEvents()
    assert shown == [box]


def test_the_planner_settings_window_edits_the_personal_time_and_the_class_travel(qapp, fresh_data):
    from core import settings
    from qtui.planner_settings import PlannerSettingsDialog
    dlg = PlannerSettingsDialog({})
    assert dlg.personal_rows == [] and (dlg.travel_before.value(), dlg.travel_after.value()) == (0, 0)         # the tests start with none
    dlg.personal_rows and None
    dlg._personal_row({"name": "Shower", "start": "22:00", "minutes": 30, "on": True})
    dlg._personal_row({"name": "Dinner", "start": "20:00", "minutes": 90, "on": True})
    dlg.travel_before.setValue(10)
    dlg.travel_after.setValue(15)
    dlg._save_planner()
    assert [(i["name"], i["start"], i["minutes"]) for i in settings.get_personal_time()] == [("Shower", "22:00", 30), ("Dinner", "20:00", 90)]
    assert settings.get_class_commute() == (10, 15)
    dlg.personal_rows[0][2].setText("")                                        # a row without a name is refused, nothing else is saved
    dlg.travel_before.setValue(20)
    dlg._save_planner()
    assert "name" in dlg.planner_msg.text().lower() and settings.get_class_commute() == (10, 15)
    dlg._personal_remove(dlg.personal_rows[0][0])
    dlg._save_planner()
    assert [i["name"] for i in settings.get_personal_time()] == ["Dinner"]
    dlg2 = PlannerSettingsDialog({})
    assert [r[2].text() for r in dlg2.personal_rows] == ["Dinner"]               # and it comes back when the window opens again


def test_library_cards_and_tiles_are_all_the_same_size_and_long_titles_end_in_dots(qapp, fresh_data):
    from qtui.covers import CoverCache
    from qtui.pages.library_page import BookCard
    from qtui.widgets import ElidedLabel
    cache = CoverCache()

    def book(i, title, author):
        return {"id": 900 + i, "title": title, "kind": "Lecture Notes", "lecture": str(i), "course_ids": [], "edition": "", "year": "", "author": author, "added_at": "2026-01-01", "pdf_path": "", "cover_path": None}
    books = [book(1, "Short", ""), book(2, "A Very Long Title " * 8, "A Very Long Author Name, Another Very Long Author Name"), book(3, "Vorticity_Transport_Equation_Supplements_Lecture_14_Final_Version_v2.html", "X")]
    for tile in (False, True):
        cards = [BookCard(b, {}, cache, tile=tile) for b in books]
        assert len({(c.width(), c.height()) for c in cards}) == 1
    label = ElidedLabel("word " * 60, 2, 150)
    label.resize(150, label.height())
    assert label.text().count("\n") == 1 and label.text().endswith("…")


def test_the_loading_bar_fills_evenly_over_a_second_and_never_gets_ahead_of_the_work():
    from qtui.splash import MIN_SPLASH, progress
    assert progress(0, 100) == 0 and progress(MIN_SPLASH / 2, 100) == 50 and progress(5, 100) == 100
    assert progress(MIN_SPLASH, 40) == 40 and progress(0.2, 90) == 20                  # held back by the work, or by the even fill


def test_the_loading_screen_draws_and_runs_to_a_hundred_percent(qapp):
    from qtui.splash import Splash
    s = Splash()
    s.show()
    s.stage(30)
    s.finish()
    assert s.shown_value == 100 and not s.grab().isNull()
    s.close()


def test_a_drop_down_box_with_a_fixed_width_is_widened_to_its_longest_item(qapp):
    from PySide6.QtWidgets import QComboBox
    from qtui import combomenu
    box = QComboBox()
    box.addItems(["AE 6451", "MA 161 / 162 / 261 Calculus"])
    box.setFixedWidth(60)
    combomenu.fit_text(box)
    assert box.maximumWidth() > 60 and box.minimumWidth() == box.maximumWidth()
    free = QComboBox()
    free.addItem("a long title that may shrink with the window")
    combomenu.fit_text(free)
    assert free.maximumWidth() >= 16777215                          # a box of long titles with no maximum is left alone


def test_the_rested_card_closes_by_itself_after_three_seconds(qapp, monkeypatch):
    from PySide6.QtCore import QEventLoop, QTimer
    from PySide6.QtWidgets import QWidget
    from qtui import eyerest
    monkeypatch.setattr(eyerest, "DONE_CLOSE_MS", 300)
    win = QWidget(); win.resize(800, 600); win.show()
    ctrl = eyerest.EyeRestController(win, lambda: {**CFG, "sound": False})
    ctrl.timer.stop()
    clock = Clock()
    ctrl.logic.clock = clock

    def wait(ms):
        loop = QEventLoop(); QTimer.singleShot(ms, loop.quit); loop.exec()
    ctrl.start_rest()
    clock.t += CFG["rest_seconds"] + 1
    ctrl._update_rest()
    assert ctrl.mode == "done" and ctrl.overlay.isVisible()
    wait(500)
    assert not ctrl.overlay.isVisible() and ctrl.mode is None
    ctrl.force()                                                           # a required rest: back to studying by itself when it is over
    clock.t += CFG["required_minutes"] * 60 + 1
    ctrl._update_force()
    assert ctrl.overlay.go.isEnabled()
    wait(500)
    assert not ctrl.overlay.isVisible() and ctrl.mode is None
    win.close()


def test_the_photo_buttons_of_edit_course_keep_their_text_when_the_photo_note_grows(qapp, fresh_data, monkeypatch):
    from core import crud
    from library import photos
    from qtui.course_dialogs import EditCourseDialog
    cid = crud.add_course("QT 20", "Orbital Mechanics", "Fall 2024", 0, "Active")
    monkeypatch.setattr(photos, "photo_path", lambda _id: "photo.png")      # a photo is set: Choose Photo and Remove Photo
    d = EditCourseDialog(crud.get_course(cid))
    d.show()
    qapp.processEvents()
    d._remove_photo()                                                        # "The photo will be removed": the note wraps, the buttons keep their width
    d.photo_label.setText("a very long photo file name that would never fit on the line beside the buttons.png")
    qapp.processEvents()
    assert len(d.photo_buttons) == 2
    for b in d.photo_buttons:
        assert b.width() >= b.sizeHint().width(), b.text()
    d.close()


def test_a_course_gets_an_icon_chosen_by_search_or_field_or_suggested_from_its_name(qapp, fresh_data):
    from core import crud
    from library import courseicons
    from qtui.course_dialogs import AddCourseDialog, EditCourseDialog, IconPicker
    names = [n for _, ns in courseicons.FIELDS for n in ns]
    assert len(names) >= 100 and len(set(names)) == len(names)
    assert all(courseicons.svg_text(courseicons.value(n)) for n in names)                 # every icon offered has a drawing
    assert courseicons.suggest("Orbital Mechanics", "AAE 532") == "svg:orbit_transfer"
    assert courseicons.suggest("Organic Chemistry") == "svg:benzene"
    pick = IconPicker()
    pick.search.setText("orbital")                                                          # a subject finds the icon it suggests
    assert "orbit_transfer" in pick.buttons
    pick.search.setText("rocket")
    assert set(pick.buttons) >= {"rocket", "rocket_engine"} and "dna" not in pick.buttons
    pick.search.clear()
    pick.field.setCurrentText("Biology and Medicine")
    assert "dna" in pick.buttons and "rocket" not in pick.buttons
    pick.search.setText("zzzz")
    assert not pick.buttons and not pick.empty.isHidden()
    add = AddCourseDialog()
    add.name.setText("Orbital Mechanics")
    add.code.setText("AAE 532")
    add.school.setText("Purdue University")
    add._save()
    c = crud.get_course(add.course_id)
    assert c["icon"] == "svg:orbit_transfer" and c["school"] == "Purdue University"
    edit = EditCourseDialog(c)
    edit.icon = "svg:satellite"                                                             # what Choose Icon sets
    edit._save()
    assert crud.get_course(add.course_id)["icon"] == "svg:satellite"


def test_the_school_box_offers_us_schools_by_full_name_and_finds_them_by_any_part(qapp, fresh_data):
    from library import schools
    from qtui.course_dialogs import SchoolBox
    assert len(schools.SCHOOLS) >= 200
    assert {"Georgia Institute of Technology", "Purdue University", "Massachusetts Institute of Technology"} <= set(schools.SCHOOLS)
    box = SchoolBox("My Own College")
    assert box.text() == "My Own College"                                                   # a school not in the list is kept as typed
    done = box.completer()
    done.setCompletionPrefix("purdue")
    assert done.completionCount() >= 1 and "Purdue University" in [done.completionModel().index(i, 0).data() for i in range(done.completionCount())]


def test_the_quiz_box_names_a_course_that_got_its_quizzes_after_the_page_was_built(qapp, fresh_data, monkeypatch):
    from core import crud
    from study import quizrun
    from qtui.pages.quiz_page import QuizPage
    a = crud.add_course("QZ 1", "First", "Fall 2026", 0, "Active")
    from qtui import theme
    b = crud.add_course("QZ 2", "Second", "Fall 2026", 0, "Active")
    has = {a}
    monkeypatch.setattr(quizrun, "course_chapters", lambda c, books=None: [{"x": 1}] if c["id"] in has else [])
    monkeypatch.setattr(QuizPage, "show_list", lambda self: None)                           # only the course box is looked at
    monkeypatch.setattr(QuizPage, "show_home", lambda self: None)
    page = QuizPage(theme.colors("dark", "graphite"))
    assert page.courses.findData(b) < 0
    has.add(b)                                                                              # its guides were imported later
    page.open_course(b)
    assert page.courses.currentData() == b and page.course["id"] == b


def test_an_html_page_in_the_viewer_is_saved_as_a_pdf(qapp, fresh_data, tmp_path, monkeypatch):
    from PySide6.QtCore import QEventLoop, QTimer
    from PySide6.QtWidgets import QFileDialog, QMessageBox, QProgressBar
    from core import crud
    from core.database import PDF_DIR, stored_path
    from qtui import theme
    from qtui.pages.viewer_page import ViewerPage
    cid = crud.add_course("PDF 1", "Sheets", "Fall 2026", 0, "Active")
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    page = PDF_DIR / "book_sheet.html"
    page.write_text("<!doctype html><html><body><h1>Midterm 1 Equation Sheet</h1><p>F = ma</p></body></html>", encoding="utf-8")
    bid = crud.add_book("Midterm 1: Equation Sheet", "", "", stored_path(page), 1, [cid], "Equation Sheet", "2026", "")
    view = ViewerPage(theme.colors("dark", "graphite"))
    view.resize(900, 700)
    view.show()
    loaded = QEventLoop()
    view.web.loadFinished.connect(lambda *_: loaded.quit())
    view.show_book(crud.get_book(bid))
    QTimer.singleShot(15000, loaded.quit)
    loaded.exec()
    assert not view.pdf_btn.isHidden() and view.pdf_name() == "Midterm 1 Equation Sheet.pdf"      # a ':' cannot be in a Windows file name
    out = tmp_path / "sheet.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(out), "PDF (*.pdf)"))
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    done = QEventLoop()
    result = []
    view.web.page().pdfPrintingFinished.connect(lambda path, ok: (result.append(ok), done.quit()))
    from qtui.pages import viewer_page
    from core import settings
    ask = viewer_page.PdfLayoutDialog(view)
    assert [ask.box.itemText(i) for i in range(ask.box.count())] == ["Portrait", "Landscape", "Landscape, Two Pages Side by Side"] and ask.value() == "portrait"
    monkeypatch.setattr(viewer_page.PdfLayoutDialog, "exec", lambda self: 0)
    view.save_pdf()
    assert view._progress is None                                                   # cancelled at the layout question: nothing is written
    monkeypatch.setattr(viewer_page.PdfLayoutDialog, "exec", lambda self: (self.box.setCurrentIndex(2), 1)[1])
    view.save_pdf()
    assert settings.get_pdf_layout() == "side"                                      # the choice is offered again the next time
    assert view._progress is not None and not view.pdf_btn.isEnabled()            # a progress window while the PDF is written
    assert not view._progress.findChild(QProgressBar).isTextVisible() and view._progress.labelText().endswith("%")   # the percent is in the line above the bar, not over it
    view.save_pdf()                                                                 # a second press waits for the first PDF
    QTimer.singleShot(20000, done.quit)
    done.exec()
    assert result == [True] and out.read_bytes()[:4] == b"%PDF"
    import pymupdf
    with pymupdf.open(str(out)) as doc:                                             # two pages side by side: a sheet on its side, twice as wide as a page
        assert round(doc[0].rect.width) == 792 and round(doc[0].rect.height) == 612
    assert not (tmp_path / "sheet.pdf.pages").exists()                              # the file of single pages was only a step
    assert view._progress is None and view.pdf_btn.isEnabled()                      # the window closes when it is written
    view.close()
