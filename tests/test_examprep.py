"""What an exam covers and how far its review has come (study/examprep.py, pure), and Auto-Plan using it (study/quizeffort.task_factors)."""
from study import examprep as E
from study import quizeffort as Q
from study import studyfocus as F

CHAPTERS = [{"lecture": "1.1", "word": "Ch", "title": "A", "pct": 90}, {"lecture": "1.2", "word": "Ch", "title": "B", "pct": 50},
            {"lecture": "2.1", "word": "Ch", "title": "C", "pct": None}, {"lecture": "3", "word": "Ch", "title": "D", "pct": 70}]


def test_the_scope_text_is_written_from_what_was_ticked_and_read_back():
    text = E.scope_text(["HW 3", "HW 4"], ["Ch 1.1", "Ch 2.1"], [5, 6], "the material after Quiz I")
    assert text == "HW 3, HW 4; Ch 1.1, Ch 2.1; Lecture Slides 5, 6; the material after Quiz I"
    hw, ch, slides, everything, extra = E.picked(text, ["HW 2", "HW 3", "HW 4"], CHAPTERS, [4, 5, 6])
    assert hw == ["HW 3", "HW 4"] and ch == ["Ch 1.1", "Ch 2.1"] and slides == [5, 6] and not everything and extra == "the material after Quiz I"
    assert E.picked("HW 3, HW 4 and the material after Quiz I (see the Midterm 2 Preparation)", ["HW 3", "HW 4"], CHAPTERS)[4] == "the material after Quiz I (see the Midterm 2 Preparation)"
    assert E.picked("Everything so far", [], CHAPTERS)[3] is True


def test_a_chapter_named_part_by_part_covers_only_those_parts():
    assert F.scope_parts("Ch 1.1, Ch 2.1") == {"1.1", "2.1"}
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
