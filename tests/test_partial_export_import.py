"""Export and import of a chosen part: by course and by document type (datafiles/partial.py)."""
import json
import zipfile

import pytest

from core import crud, database
from datafiles import dataimport, exportfiles, partial

pytestmark = pytest.mark.usefixtures("fresh_data")


def _file(rel, text="x"):
    p = database.DATA_DIR / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _seed():
    a = crud.add_course("AE 1", "Fluids", "Fall 2026", 0, "Active")
    b = crud.add_course("AE 2", "Heat", "Fall 2026", 0, "Active")
    ids = {}
    for key, title, kind, course in (("ahw", "HW 1", "Homework", a), ("alec", "Lec 1", "Lecture Notes", a), ("bhw", "HW 1 B", "Homework", b)):
        _file(f"pdfs/{key}.pdf", key)
        ids[key] = crud.add_book(title, None, None, f"pdfs/{key}.pdf", 3, [course], kind=kind)
    _file(f"covers/book_{ids['ahw']}.jpg", "cover")
    _file(f"grading/{ids['ahw']}.json", "{}")
    _file(f"syllabus/{a}.json", "{}")
    crud.add_homework(a, "HW 1", "2026-09-01", "", "")
    crud.add_homework(b, "HW 1 B", "2026-09-02", "", "")
    return a, b, ids


def test_the_catalog_lists_courses_and_types():
    a, b, _ids = _seed()
    cat = partial.catalog(database.DATA_DIR / "study.db")
    assert [(c["label"], c["books"]) for c in cat["courses"]] == [("AE 1 · Fluids", 2), ("AE 2 · Heat", 1)]
    assert {k["kind"]: k["count"] for k in cat["kinds"]} == {"Homework": 2, "Lecture Notes": 1}
    assert partial.is_everything(({a, b}, None), cat) and not partial.is_everything(({a}, None), cat) and not partial.is_everything((None, {"Homework"}), cat)


def test_an_export_of_a_part_holds_only_the_chosen_course_and_type(tmp_path):
    a, b, _ids = _seed()
    out = exportfiles.make_export(tmp_path, selection=({a}, {"Homework"}))
    with zipfile.ZipFile(out) as z:
        names = set(z.namelist())
        assert json.loads(z.read("payload/selection.json"))["partial"] is True
        z.extract("payload/data/study.db", tmp_path / "x")
    assert "payload/data/pdfs/ahw.pdf" in names and "payload/data/syllabus/%d.json" % a in names
    assert "payload/data/pdfs/alec.pdf" not in names and "payload/data/pdfs/bhw.pdf" not in names
    cat = partial.catalog(tmp_path / "x" / "payload" / "data" / "study.db")
    assert [c["label"] for c in cat["courses"]] == ["AE 1 · Fluids"] and cat["kinds"] == [{"kind": "Homework", "count": 1}]
    full = exportfiles.make_export(tmp_path, selection=({a, b}, None), name="full.zip")                 # everything chosen: the usual full export
    with zipfile.ZipFile(full) as z:
        assert "payload/selection.json" not in z.namelist() and "payload/data/pdfs/alec.pdf" in z.namelist()


def test_importing_a_part_merges_it_without_touching_the_rest(tmp_path):
    a, b, ids = _seed()
    out = exportfiles.make_export(tmp_path, selection=({a}, {"Homework"}))
    cat, is_partial = dataimport.zip_catalog(out)
    assert is_partial and [c["label"] for c in cat["courses"]] == ["AE 1 · Fluids"]
    with database.get_conn() as conn:                                                                  # a device that has only course B
        for t in ("homework_pairs", "book_courses", "books"):
            conn.execute(f"DELETE FROM {t} WHERE " + ("course_id" if t != "books" else "id") + (f"={a}" if t != "books" else f"={ids['ahw']} OR id={ids['alec']}"))
        conn.execute("DELETE FROM courses WHERE id=?", (a,))
        conn.commit()
    for rel in ("pdfs/ahw.pdf", "pdfs/alec.pdf", f"covers/book_{ids['ahw']}.jpg", f"grading/{ids['ahw']}.json", f"syllabus/{a}.json"):
        (database.DATA_DIR / rel).unlink()
    res = dataimport.import_zip(out, selection=(None, None))
    assert res["merged"] and res["courses"] == 1 and res["books"] == 1
    courses = {c["code"]: c for c in crud.list_courses(section=None)}
    assert sorted(courses) == ["AE 1", "AE 2"]
    new = courses["AE 1"]["id"]
    books = [x for x in crud.list_books() if new in x["course_ids"]]
    assert [x["title"] for x in books] == ["HW 1"] and (database.DATA_DIR / "pdfs/ahw.pdf").read_text() == "ahw"
    assert (database.DATA_DIR / f"covers/book_{books[0]['id']}.jpg").exists() and (database.DATA_DIR / f"grading/{books[0]['id']}.json").exists()
    assert (database.DATA_DIR / f"syllabus/{new}.json").exists()
    assert [h["title"] for h in crud.list_homework(new)] == ["HW 1"] and [h["title"] for h in crud.list_homework(courses["AE 2"]["id"])] == ["HW 1 B"]
    again = dataimport.import_zip(out, selection=(None, None))                                          # nothing twice
    assert again["courses"] == 0 and again["books"] == 0
    assert len(crud.list_homework(new)) == 1 and len([x for x in crud.list_books() if new in x["course_ids"]]) == 1


def test_the_selection_window_returns_the_ticked_courses_and_types(monkeypatch):
    pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from qtui.selection_dialog import SelectionDialog
    app = QApplication.instance() or QApplication([])
    a, b, _ids = _seed()
    d = SelectionDialog(None, "Export My Files", "intro", partial.catalog(database.DATA_DIR / "study.db"), "Export")
    assert d.selection() == ({a, b}, {"Homework", "Lecture Notes"}) and d.go.isEnabled()
    d.courses[1][1].setChecked(False)
    d.kinds[1][1].setChecked(False)
    assert d.selection() == ({a}, {"Homework"})
    d.kinds[0][1].setChecked(False)
    assert not d.go.isEnabled()                                        # nothing chosen: nothing to export
    assert app is not None


def test_the_courses_of_this_semester_come_first_in_the_window():
    old = crud.add_course("AE 9", "Old", "Fall 2025", 0, "Completed")
    a = crud.add_course("AE 10", "New", "Fall 2026", 0, "Active")
    b = crud.add_course("AE 2", "Also New", "Fall 2026", 0, "Active")
    plain = crud.add_course("", "Anatomy", "Fall 2025", 0, "Completed")
    cat = partial.catalog(database.DATA_DIR / "study.db")
    assert [c["id"] for c in cat["courses"]] == [b, a, old, plain]                    # active first, numbers in order, no code last
    assert [c["active"] for c in cat["courses"]] == [True, True, False, False]
