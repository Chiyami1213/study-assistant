"""The Library's naming forms are the defaults of an imported file (the real examples are from the Library)."""
import pytest

from library import naming as N


@pytest.mark.parametrize("kind, name, expected", [
    ("Homework", "AE6009 Homework 5.pdf", ("HW 5", "5")),
    ("Homework", "hw4.pdf", ("HW 4", "4")),
    ("Homework", "Chapter_06_Problem_Set.pdf", ("HW 06", "06")),
    ("Homework Solution", "PHYS6105 Homework 5 Solution.pdf", ("HW 5 Solution", "5")),
    ("Graded Homework", "AE6765 Homework 5 elee478.pdf", ("HW 5 Graded", "5")),
    ("Homework Helper", "AE6765 Homework 6 Helper.html", ("HW 6 Helper", "6")),
    ("Grade Explanation", "AE6765 Homework 5 Grades.html", ("HW 5 Grade Explanation", "5")),
    ("Exam", "AE6765 Midterm 1.pdf", ("Midterm 1", "")),
    ("Exam", "Final Exam.pdf", ("Final Exam", "")),
    ("Exam", "AE6765 Final.pdf", ("Final Exam", "")),
    ("Practice Exam", "AE6765 Midterm 2 Practice.pdf", ("Midterm 2 Practice", "")),
    ("Exam Solution", "PHYS6105 Midterm 2 Solution.pdf", ("Midterm 2 Solution", "")),
    ("Exam Solution", "PHYS6105 Midterm 1 Practice Solution.pdf", ("Midterm 1 Practice Solution", "")),
    ("Graded Exam", "AE6765 Midterm 1 Graded.pdf", ("Midterm 1 Graded", "")),
    ("Exam Helper", "PHYS6105 Midterm 2 Practice Helper.html", ("Midterm 2 Practice Helper", "")),
    ("Exam Grade Explanation", "AE6765 Midterm 1 Grades.html", ("Midterm 1 Grade Explanation", "")),
    ("Exam Preparation", "PHYS6105 Midterm 1 Preparation.html", ("Midterm 1 Preparation", "")),
    ("Exam Reflection", "AE6765 Midterm 1 Reflection.html", ("Midterm 1 Reflection", "")),
    ("Exam Reflection", "AE6765 Midterm 1 Stats.pdf", ("Midterm 1 Statistics", "")),
    ("Equation Sheet", "AE6765 Final Exam Equation Sheet.html", ("Final Exam Equation Sheet", "")),
    ("Equation Sheet", "Midterm 1 Equation Sheet.pdf", ("Midterm 1 Equation Sheet", "")),
    ("Syllabus", "AE6009 Syllabus Fall 2026.pdf", ("Syllabus", "")),
    ("Notes", "AE6009 Ch17 - Illingworth-Levy Similarity (Lec 20).html", ("Illingworth-Levy Similarity", "17")),
    ("Notes", "AE6009 Ch15 - Thermal Boundary Layer (Lec 18).html", ("Thermal Boundary Layer", "15")),
    ("Lecture Notes", "PHYS6105 Week 12 Lecture.pdf", ("Week 12 Lecture", "12")),
    ("Lecture Notes", "AE6009 Lec 15 Reynolds Analogy.pdf", ("Reynolds Analogy", "15")),
    ("Lecture Notes", "Lec 3 Thermal Boundary Layer.html", ("Thermal Boundary Layer", "3")),
])
def test_the_default_title_and_lecture_follow_the_library_forms(kind, name, expected):
    assert N.default_title(kind, name) == expected


def test_a_kind_with_no_form_or_a_file_without_the_number_is_left_to_the_caller():
    assert N.default_title("Textbook", "Fundamentals of Aerodynamics.pdf") == (None, "")
    assert N.default_title("Homework", "just homework.pdf") == (None, "")
    assert N.default_title("Exam", "something.pdf") == (None, "")


def test_the_number_can_come_from_the_title_inside_the_file():
    assert N.default_title("Homework", "scan0001.pdf", "Homework 7") == ("HW 7", "7")
    assert N.default_title("Exam", "scan0002.pdf", "Midterm 2") == ("Midterm 2", "")


def test_clean_stem_drops_the_extension_the_course_number_and_underscores():
    assert N.clean_stem("AE6009_Lec_17.html") == "Lec 17" and N.clean_stem("PHYS 6105 Week 3.pdf") == "Week 3" and N.clean_stem("plain name.PDF") == "plain name"


@pytest.mark.parametrize("orig_name, title, word", [
    ("AE6009 CH 1.1 Notes.html", "Fundamental Concepts", "Ch"),                  # the file name numbers it as a chapter
    ("AE6765 Chapter 3 Notes.html", "Chapter 3 Notes", "Ch"),
    ("AE6009 Lec 21 Notes.html", "Shear-Flow Instability", "Lec"),
    ("AE6009 Lecture 4-5 Notes.html", "Nondimensionalization", "Lec"),
    ("Ch 2 Lec 5 Notes.html", "x", "Ch"),                                         # both words: the first one
    ("Lec 5 and Ch 2.html", "x", "Lec"),
    ("notes_final.html", "Blasius at Work", "Lec"),                                # neither: a lecture
    (None, "Chapter 4 Notes", "Ch"),                                              # no file name recorded: the title
    (None, "Vorticity", "Lec"),
    ("Orchard 3.html", "x", "Lec"),                                               # "ch" inside a word is no chapter
])
def test_a_note_is_a_chapter_or_a_lecture_by_its_file_name(orig_name, title, word):
    assert N.note_word({"orig_name": orig_name, "title": title}) == word


def test_the_label_and_name_of_a_note_use_its_word_and_number():
    ch = {"orig_name": "AE6009 CH 1.1 Notes.html", "title": "Fundamental Concepts", "lecture": "1.1"}
    lec = {"orig_name": "AE6009 Lec 21 Notes.html", "title": "Instability", "lecture": "21"}
    assert (N.note_label(ch), N.note_name(ch)) == ("Ch 1.1", "Ch 1.1 · Fundamental Concepts")
    assert (N.note_label(lec), N.note_name(lec)) == ("Lec 21", "Lec 21 · Instability")
    assert (N.note_label({"title": "T", "lecture": ""}), N.note_name({"title": "T", "lecture": None})) == ("", "T")


def test_a_chapter_and_part_number_of_a_file_name_is_kept_whole():
    from library import pdfmeta
    assert N.default_title("Notes", "AE6009 CH 1.1 Notes.html")[1] == "1.1"
    assert N.default_title("Notes", "AE6009 Lec 4-5 Notes.html")[1] == "4-5"
    assert N.default_title("Notes", "AE6009 Chapter 3 Notes.html")[1] == "3"
    assert pdfmeta.guess_lecture("AE6009 CH 1.1 Notes") == "1.1"
    assert pdfmeta.split_lecture("Lec 2.3 Stokes Flow")[0] == "2.3"


def test_the_goal_table_lists_a_b_and_c_from_the_highest():
    from library import syllabus as S
    assert S.goal_grades({"A": 90, "B": 80, "C": 70, "D": 60, "F": 0}) == [("A", 90), ("B", 80), ("C", 70)]
    assert S.goal_grades({"C": 70, "A": 93, "B": 83}) == [("A", 93), ("B", 83), ("C", 70)]            # the order does not matter
    assert S.goal_grades(dict(S.DEFAULT_SCALE)) == [("A", 90), ("B", 80), ("C", 70)]
    assert S.goal_grades({"A": 90, "B": 80}) == [("A", 90), ("B", 80)]                                 # a scale of two gives two
    assert S.goal_grades({"A": 90, "B": 80, "D": 60}) == [("A", 90), ("B", 80), ("D", 60)]            # no C: the next one down makes three
    assert S.goal_grades({"A+": 97, "A": 93, "A-": 90, "B+": 87}) == [("A+", 97), ("A", 93), ("A-", 90)]


def test_outline_markers_keep_a_chapter_part_number():
    from library import courseoutline as CO
    items = CO.from_text("Ch 1.1  Fundamental Concepts\nCh 1.2  Navier-Stokes\nLec 4-5  Supplement")
    assert [i["marker"] for i in items] == ["Ch 1.1", "Ch 1.2", "Lec 4-5"] and all(i["level"] == "L" for i in items)
    assert [r["number"] for r in CO.rows_from_items(items)] == ["1.1", "1.2", "4-5"]
    assert CO.flat_kind(items[:2]) == "Chapters"
