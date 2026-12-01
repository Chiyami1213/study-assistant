"""Export My Files can be cancelled: the unfinished zip is deleted and nothing else changes."""
import threading
import zipfile

import pytest

from core import database
from datafiles import exportfiles

pytestmark = pytest.mark.usefixtures("fresh_data")


def _data():
    database.init_db()
    folder = database.DATA_DIR / "pdfs"
    folder.mkdir(exist_ok=True)
    (folder / "big.bin").write_bytes(b"x" * (3 << 20))                 # a few blocks of 1 MB
    (folder / "small.txt").write_text("hello", encoding="utf-8")


def test_an_export_still_works(tmp_path):
    _data()
    out = exportfiles.make_export(tmp_path)
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
    assert any(n.endswith("big.bin") for n in names) and any(n.endswith("study.db") for n in names)


def test_a_cancelled_export_leaves_no_file_behind(tmp_path):
    _data()
    seen = []
    with pytest.raises(exportfiles.Cancelled):
        exportfiles.make_export(tmp_path, progress=lambda f, m: seen.append(f), cancelled=lambda: len(seen) >= 2)
    assert list(tmp_path.iterdir()) == []                              # neither the zip nor its .part file
    assert (database.DATA_DIR / "pdfs" / "big.bin").exists()           # the files themselves are untouched


def test_the_background_job_reports_a_cancel_and_can_start_again(tmp_path):
    _data()
    gate = threading.Event()
    real = exportfiles.make_export

    def slow(dest, progress=None, name=None, cancelled=None):
        progress(0.1, "Packing")
        gate.wait(5)
        if cancelled():
            raise exportfiles.Cancelled("Export cancelled.")
        return real(dest, progress, name, cancelled)

    exportfiles.make_export = slow
    try:
        assert exportfiles.start(str(tmp_path)) is True
        assert exportfiles.cancel() is True and exportfiles.JOB["message"] == "Cancelling..."
        gate.set()
        for _ in range(100):
            if not exportfiles.JOB["running"]:
                break
            threading.Event().wait(0.05)
    finally:
        exportfiles.make_export = real
    assert exportfiles.JOB["cancelled"] and exportfiles.JOB["error"] is None and exportfiles.JOB["result"] is None
    assert exportfiles.cancel() is False                               # nothing running to cancel
    assert exportfiles.start(str(tmp_path)) is True                    # a new export starts clean
    for _ in range(200):
        if not exportfiles.JOB["running"]:
            break
        threading.Event().wait(0.05)
    assert exportfiles.JOB["cancelled"] is False and exportfiles.JOB["result"]


def test_the_settings_page_shows_cancel_while_exporting(qapp, tmp_path):
    from qtui import theme
    from qtui.pages.settings_page import SettingsPage
    page = SettingsPage(theme.colors(system_dark=True))
    holder = page if hasattr(page, "export_cancel") else next((w for w in page.findChildren(object) if hasattr(w, "export_cancel")), None)
    assert holder is not None and holder.export_cancel.isHidden() and holder.export_status.isHidden()
    exportfiles.JOB.update(running=True, fraction=0.5, message="Packing payload/data/pdfs/book_x.pdf", cancel=False, cancelled=False, error=None, result=None)
    try:
        holder._poll_jobs()
        assert not holder.export_cancel.isHidden() and holder.export_cancel.isEnabled() and holder.export_status.text().startswith("50%")
        assert not holder.export_bar.isTextVisible()                      # the text is in the label: it cannot overlap the next row
        exportfiles.cancel()
        holder._poll_jobs()
        assert not holder.export_cancel.isEnabled()
    finally:
        exportfiles.JOB.update(running=False, cancelled=True)
    holder._poll_jobs()
    assert holder.export_cancel.isHidden() and "cancelled" in holder.export_msg.text()
    exportfiles.JOB.update(cancelled=False)
