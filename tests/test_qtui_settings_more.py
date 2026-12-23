"""Native Settings, the sections after Home (and the planner window of the Calendar): planner setup, backup folders, report, danger zone, shortcuts."""
import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def more(qapp, fresh_data):
    from qtui import theme
    from qtui.pages.settings_more import MoreSettings
    return MoreSettings(theme.colors(system_dark=True))


def test_every_section_has_a_heading_for_the_top_bar(more):
    from qtui.pages.settings_more import SECTIONS
    assert list(more.headings) == SECTIONS


def test_planner_setup_is_saved_and_a_bad_one_is_refused(qapp, fresh_data):
    from PySide6.QtCore import QTime
    from planner import store
    from qtui import theme
    from qtui.planner_settings import PlannerSettingsDialog
    dlg = PlannerSettingsDialog(theme.colors(system_dark=True))
    dlg.block.setValue(45)
    dlg.sliders[0].set_times(7 * 60 + 30, 9 * 60, 22 * 60 + 15)
    dlg._save_planner()
    assert "saved" in dlg.planner_msg.text()
    cfg = store.load_config()
    assert cfg.min_block_minutes == 45 and cfg.awake.for_weekday(0).wake.hour == 7 and cfg.awake.for_weekday(0).bed.minute == 15
    dlg.sliders[1].set_times(23 * 60 + 50, 23 * 60 + 55, 24 * 60 + 40)                # a bed time after midnight is kept as the next day's
    dlg._save_planner()
    day = store.load_config().awake.for_weekday(1)
    assert day.bed.hour == 0 and day.bed.minute == 40 and day.crosses_midnight and day.wake.hour == 23
    dlg.sliders[2].set_times(18 * 60, 10 * 60, 9 * 60)                                  # the order wake up <= start <= bed is kept by the slider
    wake, study, bed = dlg.sliders[2].times()
    assert wake <= study < bed


def test_backup_folders_are_kept_and_a_missing_one_is_warned_about(more, tmp_path):
    from core import settings
    more.backup_dir.setText(str(tmp_path / "bk"))
    more.backup_dir.editingFinished.emit()
    more.sources.setPlainText(str(tmp_path) + "\n" + str(tmp_path / "nowhere"))
    cfg = settings.get_backup()
    assert cfg["dir"] == str(tmp_path / "bk") and cfg["sources"] == [str(tmp_path), str(tmp_path / "nowhere")]
    assert not more.bad_sources.isHidden() and "nowhere" in more.bad_sources.text()


def test_the_report_needs_a_summary_and_details_and_shows_a_preview(more):
    assert not more.open_btn.isEnabled()
    more.summary.setText("The quiz page stays empty")
    more.details.setPlainText("I opened Quiz and nothing showed.")
    assert more.open_btn.isEnabled()
    assert "The quiz page stays empty" in more._title and "nothing showed" in more.preview_body.toPlainText()


def test_clear_library_needs_the_words_typed(more):
    assert not more.clear_btn.isEnabled()
    more.clear_confirm.setText("clear library")
    assert not more.clear_btn.isEnabled()
    more.clear_confirm.setText("CLEAR LIBRARY")
    assert more.clear_btn.isEnabled()


def test_the_settings_page_jumps_to_a_section(qapp, fresh_data):
    from qtui import theme
    from qtui.pages.settings_page import SettingsPage
    page = SettingsPage(theme.colors(system_dark=True))
    page.resize(1000, 500)
    page.show()
    qapp.processEvents()
    page.jump("About")
    assert page.verticalScrollBar().value() > 0
    assert "Appearance" in page.headings and "Backup" in page.more.headings


def test_the_reader_keys_are_saved_checked_and_reset(more):
    from core import settings
    more.key_edits["pen"].setText("x")
    assert settings.get_keys()["reader"]["pen"] == "x"
    more.key_edits["undo"].setText("not a key")
    assert not more.key_note.isHidden() and settings.get_keys()["reader"]["undo"] == "ctrl+z"          # a wrong one is not saved
    more.key_edits["undo"].setText("ctrl+z")
    more.key_edits["eraser"].setText("x")                                                                  # the same key twice is warned about
    assert "same key" in more.key_note.text()
    more._keys_reset()
    assert settings.get_keys()["reader"]["pen"] == "p" and more.key_edits["pen"].text() == "p"


def test_the_reader_obeys_the_drawing_keys(qapp, fresh_data):
    from core import crud
    from core.database import DATA_DIR
    import pymupdf
    from qtui.pages.pdf_page import PdfPage
    folder = DATA_DIR / "pdfs"
    folder.mkdir(exist_ok=True)
    doc = pymupdf.open()
    doc.new_page()
    doc.save(str(folder / "k.pdf"))
    cid = crud.add_course("AE 1", "C", "F", 0, "Active")
    bid = crud.add_book("HW 1", None, None, "pdfs/k.pdf", 1, [cid], "Homework")
    page = PdfPage()
    page.open(crud.get_book(bid))
    page._key("d")
    assert page.canvas.tool == "pen"
    page._key("h")
    assert page.canvas.tool == "hl"
    page._key("e")
    assert page.canvas.tool == "eraser"
    page._key("esc")
    assert page.canvas.tool is None
    page._key("p")
    page._key("d")                                                                                          # draw again turns drawing off
    assert page.canvas.tool is None


def test_export_for_phone_shows_its_progress_in_percent(more, qtbot, monkeypatch, tmp_path):
    import threading
    gate, seen = threading.Event(), threading.Event()

    def slow_export(dest, courses, kinds, progress=None):
        progress(0.42, "Lec 4 Bernoulli")
        seen.set()
        gate.wait(5)
        return tmp_path / "x.zip"
    (tmp_path / "x.zip").write_bytes(b"z")
    monkeypatch.setattr(more._mexp, "export", slow_export)
    monkeypatch.setattr("datafiles.partial.catalog", lambda *a: None)          # no choice window
    more.phone_dest.setText(str(tmp_path))
    more._start_phone_export()
    assert seen.wait(5)
    more._poll_jobs()
    assert not more.phone_bar.isHidden() and more.phone_bar.value() == 42 and "42%" in more.phone_status.text() and "Bernoulli" in more.phone_status.text()
    gate.set()
    qtbot.waitUntil(lambda: more.phone_bar.isHidden(), timeout=5000)
    assert "Saved x.zip" in more.phone_msg.text()
