"""Native Tidy Up and Prompt for AI windows."""
import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_tidy_up_lists_a_duplicate_and_removes_it(qapp, fresh_data):
    from core import crud
    from core.database import DATA_DIR
    from qtui.library_tools import TidyDialog
    folder = DATA_DIR / "pdfs"
    folder.mkdir(exist_ok=True)
    for name in ("a.html", "b.html"):
        (folder / name).write_text("<html>same</html>", encoding="utf-8")
    cid = crud.add_course("AE 1", "C", "F", 0, "Active")
    one = crud.add_book("Ch 1", None, None, "pdfs/a.html", 1, [cid], "Notes", None, "1")
    two = crud.add_book("Ch 1 copy", None, None, "pdfs/b.html", 1, [cid], "Notes", None, "1")
    dlg = TidyDialog()
    assert dlg.tabs.tabText(0) == "Duplicates (1)"
    assert dlg.dup_btn.isEnabled() and dlg.dup_btn.text() == "Remove 1 Duplicates"
    dlg._remove_duplicates()
    left = {b["id"] for b in crud.list_books()}
    assert len(left & {one, two}) == 1 and dlg.tabs.tabText(0) == "Duplicates (0)"


def test_prompt_dialog_builds_the_prompt_for_the_course_and_page(qapp, fresh_data):
    from core import crud
    from qtui.library_tools import PromptDialog
    cid = crud.add_course("AE 6765", "Kinetics", "Fall 2026", 0, "Active")
    dlg = PromptDialog(default_course=cid)
    assert "AE6765" in dlg.name and dlg.text.toPlainText().strip()
    dlg.kind.setCurrentIndex(dlg.kind.findData("Homework Helper"))
    dlg.number.setText("4")
    assert dlg.name.endswith("Homework 4 Helper") and not dlg.number.isHidden()
    dlg.kind.setCurrentIndex(dlg.kind.findData("Exam Preparation"))
    assert dlg.number.isHidden() and not dlg.exam.isHidden()
