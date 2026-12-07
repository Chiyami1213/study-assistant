"""What a study session is for and how long a block is (study/studyfocus.py, pure)."""
from study import studyfocus as F

CHAPTERS = [{"lecture": "1", "title": "Intro", "pct": 90}, {"lecture": "2", "title": "Two", "pct": None}, {"lecture": "3", "title": "Three", "pct": 45},
            {"lecture": "4-5", "title": "Four and Five", "pct": 70}, {"lecture": "6", "title": "Six", "pct": None}]
HOMEWORK = [{"title": "HW 3", "score": 35, "points": 50}, {"title": "HW 4", "score": 48, "points": 50}, {"title": "HW 5", "score": None, "points": None}]


def test_the_scope_of_an_exam_is_read_from_its_covers_text():
    assert F.scope("") == (None, None) and F.scope("Cumulative: everything so far") == (None, None)
    assert F.scope("HW 4, HW 5; Chapters IV, V, VI") == ({4, 5, 6}, {4, 5})
    assert F.scope("HW 3, HW 4 and the material after Quiz I") == (set(), {3, 4})
    assert F.scope("Lectures 3 to 7 and homework 2-4") == ({3, 4, 5, 6, 7}, {2, 3, 4})
    assert F.scope("the last third of the notes") == (None, None)                    # nothing it can read: everything


def test_only_the_chapters_and_homework_an_exam_covers_are_listed_and_a_lecture_range_counts():
    assert [i[0] for i in F.chapter_items(CHAPTERS, {5, 6})] == ["Lec 4-5", "Lec 6"]
    assert [i[0] for i in F.chapter_items(CHAPTERS)] == ["Lec 1", "Lec 2", "Lec 3", "Lec 4-5", "Lec 6"]
    assert [(i[0], i[1]) for i in F.homework_items(HOMEWORK, {3, 5})] == [("HW 3", 70), ("HW 5", None)]
    assert [i[0] for i in F.homework_items(HOMEWORK)] == ["HW 3"]                     # no list: only the graded ones that went badly


def test_the_weakest_comes_first_and_comes_back_more_often():
    items = F.order(F.chapter_items(CHAPTERS))
    assert [i[0] for i in items] == ["Lec 3", "Lec 2", "Lec 6", "Lec 4-5", "Lec 1"]   # failed, never quizzed, passed, strong
    groups = F.spread_items(items, 4)
    assert len(groups) == 4 and groups[-1] == []                                      # the last of three or more is the review of everything
    seen = [i[0] for g in groups for i in g]
    assert seen.count("Lec 3") == 3 and seen.count("Lec 1") == 1 and seen[0] == "Lec 3"


def test_each_session_of_an_exam_says_what_to_review_and_the_last_is_the_final_review():
    lines = F.session_focus("Exam", 4, F.chapter_items(CHAPTERS, {3, 4}), F.homework_items(HOMEWORK, {3}))
    assert len(lines) == 4 and lines[0].startswith("Review Lec 3 (45 %)") and lines[-1].startswith("Final Review: Lec 3 (45 %)")
    assert all("Lec 1" not in x and "Lec 6" not in x for x in lines) and any("HW 3 (70 %)" in x for x in lines)
    assert F.session_focus("Exam", 2, [], []) == ["", ""] and F.session_focus("Homework", 2, F.chapter_items(CHAPTERS), []) == ["", ""]
    quiz = F.session_focus("Quiz", 2, F.chapter_items(CHAPTERS), [])
    assert quiz[0].startswith("Quiz Lec 3 (45 %)") and "Lec 1" not in " ".join(quiz) and "Lec 4-5" not in " ".join(quiz)
    assert len(F.session_focus("Exam", 1, F.chapter_items(CHAPTERS), [])) == 1


def test_the_block_length_follows_the_kind_of_work_the_quizzes_and_the_days_left():
    assert F.block_minutes("Homework", 120) == 120 and F.block_minutes("Project", 150) == 150
    assert F.block_minutes("Exam", 120) == 90 and F.block_minutes("Exam", 120, average=45) == 75 and F.block_minutes("Exam", 120, average=85) == 90
    assert F.block_minutes("Reading", 120) == 60 and F.block_minutes("Exam", 60) == 60          # never longer than the preferred block ...
    assert F.block_minutes("Exam", 120, need=600, days=4) == 150                              # ... except when few days are left
    assert F.block_minutes("Exam", 120, need=600, days=1) == 180 and F.block_minutes("Exam", 120, need=600, days=10) == 90


def test_a_chapter_part_number_is_one_chapter_not_a_range():
    from study import studyfocus as F
    assert F._lecture_numbers("1.2") == {1}
    assert F._lecture_numbers("6.1") == {6}
    assert F._lecture_numbers("4-5") == {4, 5}
    assert F._lecture_numbers("3") == {3}
    chapters = [{"lecture": "6.1", "word": "Ch", "title": "T", "pct": None}, {"lecture": "2.3", "word": "Ch", "title": "U", "pct": None}]
    assert [c[0] for c in F.chapter_items(chapters, wanted={6})] == ["Ch 6.1"]
    assert [c[0] for c in F.chapter_items([{"lecture": "4", "title": "T", "pct": None}])] == ["Lec 4"]


def test_only_the_study_guides_count_as_chapters_not_a_pdf_of_handwritten_notes(fresh_data):
    from core import crud
    from study import studyfocus as F
    cid = crud.add_course("AE 1", "Course", "Fall 2026", 0, "Active")
    crud.add_book("Lec 1 Guide", None, None, "pdfs/g1.html", 1, [cid], kind="Notes", lecture="1")
    crud.add_book("Handwritten Notes 1", None, None, "pdfs/h1.pdf", 3, [cid], kind="Notes", lecture="1")       # no quiz: never a chapter to review
    crud.add_book("Lec 2 Guide", None, None, "pdfs/g2.htm", 1, [cid], kind="Lecture Notes", lecture="2")
    chapters, _hw = F.course_material(cid)
    assert [(c["lecture"], c["title"]) for c in chapters] == [("1", "Lec 1 Guide"), ("2", "Lec 2 Guide")]
