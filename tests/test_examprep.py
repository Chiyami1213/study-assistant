"""What an exam covers and how far its review has come (study/examprep.py, pure), and Auto-Plan using it (study/quizeffort.task_factors)."""
from study import examprep as E
from study import quizeffort as Q
from study import studyfocus as F

CHAPTERS = [{"lecture": "1.1", "word": "Ch", "title": "A", "pct": 90}, {"lecture": "1.2", "word": "Ch", "title": "B", "pct": 50},
            {"lecture": "2.1", "word": "Ch", "title": "C", "pct": None}, {"lecture": "3", "word": "Ch", "title": "D", "pct": 70}]


def test_the_scope_text_is_written_from_what_was_ticked_and_read_back():
    text = E.scope_text(["HW 3", "HW 4"], ["Ch 1.1", "Ch 2.1"], [5, 6], "the material after Quiz I")
    assert text == "HW 3-4; Ch 1.1, Ch 2.1; Lecture Slides 5-6; the material after Quiz I"
    hw, ch, slides, everything, extra = E.picked(text, ["HW 2", "HW 3", "HW 4"], CHAPTERS, [4, 5, 6])
    assert hw == ["HW 3", "HW 4"] and ch == ["Ch 1.1", "Ch 2.1"] and slides == [5, 6] and not everything and extra == "the material after Quiz I"
    assert E.picked("HW 3, HW 4 and the material after Quiz I (see the Midterm 2 Preparation)", ["HW 3", "HW 4"], CHAPTERS)[4] == "the material after Quiz I (see the Midterm 2 Preparation)"
    assert E.picked("Everything so far", [], CHAPTERS)[3] is True


def test_a_chapter_named_part_by_part_covers_only_those_parts():
    assert F.scope_parts("Ch 1.1, Ch 2.1") == {((1, 1), (1, 1)), ((2, 1), (2, 1))}
    wanted, _hw = F.scope("Ch 1.1, Ch 3")
    assert [c[0] for c in F.chapter_items(CHAPTERS, wanted, F.scope_parts("Ch 1.1, Ch 3"))] == ["Ch 1.1", "Ch 3"]
    assert [c[0] for c in F.chapter_items(CHAPTERS, F.scope("Ch 1")[0])] == ["Ch 1.1", "Ch 1.2"]          # the whole chapter: every part


def test_the_review_status_counts_the_quizzes_of_what_the_exam_covers():
    assert E.status("", CHAPTERS) is None
    st = E.status("Ch 1.1, Ch 1.2, Ch 2.1", CHAPTERS)
    assert (st["taken"], st["total"], st["average"], st["ready"], st["level"]) == (2, 3, 70, 47, "Needs Work")
    assert E.weakest(st) == ["Ch 2.1 (not taken)", "Ch 1.2 (50%)"]
    assert E.status("Ch 2.1", CHAPTERS)["level"] == "Not Started" and E.status("Ch 1.1", CHAPTERS)["level"] == "Ready"
    assert E.status("Everything so far", CHAPTERS)["total"] == 4
    assert E.status("HW 3, HW 4", CHAPTERS)["total"] == 0                       # only homework: no study guide to quiz


def test_auto_plan_follows_the_quizzes_of_what_the_exam_covers():
    assert E.plan_factor(E.status("Ch 2.1", CHAPTERS)) is None                  # nothing quizzed: the course's own factor
    assert E.plan_factor(E.status("Ch 1.1", CHAPTERS)) == 0.9
    assert E.plan_factor(E.status("Ch 1.1, Ch 1.2, Ch 2.1", CHAPTERS)) == round((0.9 + 1.25 + 1.0) / 3, 3)

    class T:
        id, course_id, category, title = 7, 1, "Exam", "Midterm 2"
    events = [{"course_id": 1, "title": "Midterm 2", "date": "2026-12-08", "covers": "Ch 1.2"}]
    import datetime
    day = lambda t: datetime.date(2026, 12, 8)
    assert Q.task_factors([T()], events, {1: (0.9, 85)}, day) == {7: 0.45}                      # the course's factor x a part of the course
    assert Q.task_factors([T()], events, {1: (0.9, 85)}, day, lambda ev: E.plan_factor(E.status(ev["covers"], CHAPTERS))) == {7: 0.625}


PREP = """<html><body><section id="coverage"><h2>Coverage Map</h2><table>
<tr><th>Chapter</th><th>HW</th><th>Priority</th></tr>
<tr><td>CH 4.1 Boundary layers</td><td>HW 3</td><td>High</td></tr>
<tr><td>CH 2.1 Parallel flows</td><td>HW 5</td><td>Low</td></tr>
<tr><td>Ch 3 Couette flow</td><td>-</td><td>Medium</td></tr>
<tr><td>Ch 1 3D oscillator</td><td>Not on exam</td><td>Skip</td></tr></table></section></body></html>"""


def test_the_scope_is_filled_from_the_coverage_map_of_a_preparation_page():
    homework = ["HW 1", "HW 3", "HW 5"]
    rows = E.coverage_rows(PREP)
    assert len(rows) == 5 and E.from_rows(rows, homework, CHAPTERS) == (["HW 3"], ["Ch 3"], False)     # Low and Skip rows are left out
    chapters = CHAPTERS + [{"lecture": "4.1", "word": "Ch", "title": "E", "pct": None}]
    assert E.from_preparation(PREP, homework, chapters, "the material after Quiz I") == "HW 3; Ch 3, Ch 4.1; the material after Quiz I"          # a whole chapter and a part are not one range
    every = PREP.replace("Low", "High").replace("Skip", "High").replace("Not on exam", "")
    assert E.from_preparation(every, homework, chapters).startswith("Everything so far")          # every guide named: the exam is cumulative
    assert E.from_preparation("<section id='x'><h2>Mock Exam</h2></section>", homework, chapters) is None
    assert E._left_over("HW 6 (problems 1 and 2, not 3); the notes through this week") == "the notes through this week"


def test_neighbours_are_written_as_a_range_and_read_back():
    chapters = [{"lecture": l, "word": "Ch", "title": "t", "pct": None} for l in ["1.1", "1.2", "1.3", "2.1", "2.2", "3.1", "3.2", "4.1"]]
    homework = ["HW 1", "HW 2", "HW 3", "HW 4", "HW 5", "HW 6"]
    text = E.scope_text(["HW 3", "HW 4", "HW 6"], ["Ch 1.2", "Ch 1.3", "Ch 2.1", "Ch 2.2", "Ch 3.2", "Ch 4.1"], [1, 2, 3, 5], all_homework=homework, chapters=chapters)
    assert text == "HW 3-4, HW 6; Ch 1.2-2.2, Ch 3.2-4.1; Lecture Slides 1-3, 5"
    hw, ch, slides, _every, _extra = E.picked(text, homework, chapters, [1, 2, 3, 4, 5])
    assert hw == ["HW 3", "HW 4", "HW 6"] and ch == ["Ch 1.2", "Ch 1.3", "Ch 2.1", "Ch 2.2", "Ch 3.2", "Ch 4.1"] and slides == [1, 2, 3, 5]
    assert not E.in_exam(text, "1.1") and not E.in_exam(text, "3.1") and E.in_exam(text, "2.1")
    lec = [{"lecture": l, "word": "Lec", "title": "t"} for l in ["1-2", "3", "4-5", "6", "8-10"]]
    assert E.scope_text([], ["Lec 1-2", "Lec 3", "Lec 4-5", "Lec 8-10"], chapters=lec) == "Lec 1-5, Lec 8-10"


def test_home_shows_the_preparation_of_each_exam_of_the_countdown():
    from library import homedata as hd
    assert hd.prep_line(None) == ("Scope not set", 0, "Not Started")
    every = [{"lecture": l, "word": "Ch", "title": "t", "pct": p} for l, p in (("1.1", 100), ("1.2", 84), ("1.3", 95))]
    assert hd.prep_line(E.status("Ch 1", every))[1] == 100                           # every quiz done: a full bar, whatever the scores
    assert hd.prep_line(E.status("HW 3", CHAPTERS))[0] == "No study guide in its scope"
    assert hd.prep_line(E.status("Ch 1.1, Ch 1.2, Ch 2.1", CHAPTERS)) == ("Needs Work · 2/3 quizzes done · 70% average", 67, "Needs Work")   # the bar: quizzes done (2 of 3), not the score


def test_the_progress_bars_of_home_are_colored_by_their_percent():
    from library import homedata as hd
    c = hd.progress_color
    assert c(0) == c(24) == "#e5484d" and c(25) == c(49) == "#f08a24" and c(50) == c(74) == "#e9b824" and c(75) == c(99) == "#9bc53d" and c(100) == "#2e9e5b" and c(None) == c(0)


def test_the_notes_of_an_equation_sheet_are_written_as_ranges_too():
    order = [{"lecture": l, "word": "Ch", "title": "t"} for l in ["1.1", "1.2", "2.1", "2.2", "3", "4", "5.1"]]
    labels = [E.label(o) for o in order]
    assert E.guide_ranges(labels[:4], order) == "Ch 1.1-2.2"
    assert E.guide_ranges([labels[0], labels[1], labels[4], labels[5], labels[6]], order) == "Ch 1.1-1.2, Ch 3-4, Ch 5.1"
    assert E.guide_ranges([labels[0], labels[2]], order) == "Ch 1.1, Ch 2.1"                       # not neighbours: each one


def test_a_study_guide_counts_as_one_quiz_done_once_any_of_its_quizzes_is_taken():
    chapters = [{"lecture": "1", "word": "Lec", "title": "A", "pct": 90, "quizzes": [("concept", None), ("speed", 90), ("guided", None)]},     # only the speed round: done
                {"lecture": "2", "word": "Lec", "title": "B", "pct": None, "quizzes": [("concept", None), ("speed", None)]},
                {"lecture": "3", "word": "Lec", "title": "C", "pct": None, "quizzes": []}]                     # a guide with no quiz is left out
    st = E.status("Everything so far", chapters)
    assert (st["taken"], st["total"], st["ready"]) == (1, 2, 45)
    assert E.weakest(st) == ["Lec 2 (not taken)"]
    from library import homedata as hd
    assert hd.prep_line(st)[0] == "Needs Work · 1/2 quizzes done · 90% average"


def test_the_quiz_types_that_count_for_the_review_are_a_setting(fresh_data):
    from core import settings
    assert settings.get_quiz()["review_parts"] == ["concept", "speed"]                   # the usual: conceptual questions and speed round
    chapters = [{"lecture": "1", "word": "Lec", "title": "A", "pct": 70, "quizzes": [("concept", None), ("speed", None), ("guided", 70)]},
                {"lecture": "2", "word": "Lec", "title": "B", "pct": 80, "quizzes": [("concept", 80), ("guided", None)]},
                {"lecture": "3", "word": "Lec", "title": "C", "pct": None, "quizzes": [("guided", None)]}]
    st = E.status("Everything so far", chapters, settings.get_quiz()["review_parts"])
    assert (st["taken"], st["total"]) == (1, 2)                                           # only guided practice taken in A: not counted; C has no counted quiz
    settings.set_quiz(review_parts=["guided"])
    st = E.status("Everything so far", chapters, settings.get_quiz()["review_parts"])
    assert (st["taken"], st["total"], st["ready"]) == (1, 3, 23)
    settings.set_quiz(review_parts=[])
    assert settings.get_quiz()["review_parts"] == ["concept", "speed"]                   # never none: back to the usual


def test_quiz_settings_keep_at_least_one_quiz_type_ticked(fresh_data, monkeypatch):
    import pytest
    pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from core import settings
    from qtui.page_settings import QuizSettingsDialog
    from qtui import theme
    page = QuizSettingsDialog(theme.colors())
    boxes = page.review_boxes
    assert [k for k, b in boxes.items() if b.isChecked()] == ["concept", "speed"]
    boxes["guided"].setChecked(True)
    boxes["concept"].setChecked(False)
    assert settings.get_quiz()["review_parts"] == ["speed", "guided"]
    boxes["speed"].setChecked(False)
    boxes["guided"].setChecked(False)                                                    # the last one cannot be unticked
    assert boxes["guided"].isChecked() and settings.get_quiz()["review_parts"] == ["guided"]
    assert app is not None


def test_the_quiz_and_home_settings_open_from_a_gear_on_their_pages(fresh_data, monkeypatch):
    import pytest
    pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QDialog
    app = QApplication.instance() or QApplication([])
    from core import settings
    from qtui import page_settings
    from qtui.pages.settings_page import OWN_SECTIONS
    from qtui.window import MainWindow
    assert "Quizzes" not in OWN_SECTIONS and "Home" not in OWN_SECTIONS                 # no longer on the Settings page
    settings.set_tutorial(mode="dismissed", welcomed=True)
    w = MainWindow()
    opened = []
    monkeypatch.setattr(QDialog, "exec", lambda self: opened.append(type(self).__name__) or 0)
    w.home.gear.click()
    w.pages["Quiz"].gear.click()
    assert opened == ["HomeSettingsDialog", "QuizSettingsDialog"]
    d = page_settings.HomeSettingsDialog({})
    d.midterm.setValue(10)
    assert settings.get_home()["midterm_days"] == 10
    assert app is not None


def test_an_exam_marked_done_is_no_longer_coming_up_on_the_course_page(fresh_data):
    from datetime import date
    from core import crud
    from library import coursedata as cd
    cid = crud.add_course("AE 77", "Flow", "Fall 2026", 0, "Active")
    eid = crud.add_event("Midterm 2", "2026-12-08", cid, "17:00")
    course = crud.get_course(cid)
    assert [r[2] for r in cd.coming_up(course, today=date(2026, 12, 8))] == ["Midterm 2"]
    crud.set_event_done(eid)                                                  # checked off on Home or in the Task List
    assert cd.coming_up(course, today=date(2026, 12, 8)) == []
