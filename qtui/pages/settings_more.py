"""Settings (native), the sections after Home: Study Planner, Backup (with Export and Import), Keyboard Shortcuts, Help, Report an Issue, Danger Zone and About.
Everything is the same logic as the classic page (`planner.store`, `datafiles.*`, `desktop.helpinfo`); the folder and file windows are Qt's own, and a long job (a backup, an export, an import)
runs on a thread while the page stays alive."""
import sys
import threading
import webbrowser
from datetime import time as dtime
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QTime, QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
                               QPlainTextEdit, QProgressBar, QPushButton, QSizePolicy, QSpinBox, QTextEdit, QTimeEdit, QVBoxLayout, QWidget)

from core import database, settings
from qtui.widgets import Switch

SECTIONS = ["Study Planner", "Backup", "Keyboard Shortcuts", "Help", "Report an Issue", "Danger Zone", "About"]


class Task(QObject):
    """Runs `fn()` on a thread; `done(result, error_text)` arrives on the page's thread."""
    done = Signal(object, object)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self.fn = fn

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            self.done.emit(self.fn(), None)
        except Exception as e:                                         # shown to the student, never raised
            self.done.emit(None, str(e))


def _caption(text, name="caption"):
    lab = QLabel(text)
    lab.setObjectName(name)
    lab.setWordWrap(True)
    lab.setOpenExternalLinks(True)
    lab.setTextInteractionFlags(Qt.TextBrowserInteraction)
    return lab


def _field(caption, widget, tip=""):
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(4)
    lab = QLabel(caption)
    if tip:
        lab.setToolTip(tip)
        widget.setToolTip(tip)
    lay.addWidget(lab)
    lay.addWidget(widget)
    return box


def _button(text, on_click, tip="", primary=False):
    b = QPushButton(text)
    b.setCursor(Qt.PointingHandCursor)
    if primary:
        b.setObjectName("primary")
    if tip:
        b.setToolTip(tip)
    b.clicked.connect(lambda _=False: on_click())
    return b


class MoreSettings(QWidget):
    """The long lower part of Settings; it keeps what was typed when the page is drawn again (a new theme)."""
    jump_targets = Signal()

    def __init__(self, colors):
        super().__init__()
        self.setObjectName("page")
        self.colors = colors
        self.headings = {}                                             # section name -> its heading, for the bar at the top
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(8)
        self._jobs = []                                                # keeps the Task objects alive
        self._planner()
        self._backup()
        self._shortcuts()
        self._help()
        self._report()
        self._danger()
        self._about()
        self.lay.addStretch(1)
        self.poll = QTimer(self)                                       # the progress of an export or an import
        self.poll.setInterval(400)
        self.poll.timeout.connect(self._poll_jobs)
        self.poll.start()

    def set_colors(self, colors):
        self.colors = colors
        self.fit.colors = colors
        self.fit.update()

    def _heading(self, name):
        lab = QLabel(name)
        lab.setObjectName("h2")
        self.lay.addWidget(lab)
        self.headings[name] = lab

    def _run(self, fn, done):
        task = Task(fn, self)
        self._jobs.append(task)

        def finish(result, error):
            self._jobs.remove(task)
            done(result, error)

        task.done.connect(finish)
        task.start()

    def _say(self, label, text, ok=True):
        label.setText(text)
        label.setStyleSheet(f"color: {'#3fb870' if ok else '#e5484d'};")
        label.setVisible(bool(text))

    def _message_label(self):
        lab = _caption("")
        lab.hide()
        return lab

    # ------------------------------------------------------------------ Study Planner
    def _planner(self):
        from planner import store, timeutil
        from planner.models import MIN_BLOCK_RANGE, WEEKDAYS
        import zoneinfo
        self._heading("Study Planner")
        self.lay.addWidget(_caption("The planner places study time only between your wake and bed times, and never in a break. The term dates and breaks are set in Calendar > Edit Schedule."))
        self.term_line = _caption("")
        self.lay.addWidget(self.term_line)
        self.fit = Switch("Warn When Work Does Not Fit", settings.get_fit_warning(), self.colors)
        self.fit.setToolTip("the warning above the Calendar when a task cannot be finished before its deadline; its Don't Show Again button turns it off")
        self.fit.toggled.connect(lambda v: settings.set_fit_warning(bool(v)))
        self.lay.addWidget(self.fit)
        cfg = store.load_config()
        zones = timeutil.zones_by_offset(zoneinfo.available_timezones())
        self.tz = QComboBox()
        self.tz.setEditable(True)
        self.tz.setInsertPolicy(QComboBox.NoInsert)
        for z in zones:
            self.tz.addItem(timeutil.zone_label(z), z)
        self.tz.setMinimumWidth(320)
        self.tz.setToolTip("all planned times are kept in utc and shown in this time zone; type a place or an offset such as utc-5 to search")
        self.block = QSpinBox()
        self.block.setRange(*MIN_BLOCK_RANGE)
        self.block.setSingleStep(5)
        self.block.setFixedWidth(140)
        row = QHBoxLayout()
        row.addWidget(_field("Time Zone", self.tz), 2)
        row.addWidget(_field("Minimum Study Block (Minutes)", self.block, "free time shorter than this is not used for planning"))
        row.addStretch(1)
        self.lay.addLayout(row)
        awake = QLabel("<b>Awake Times</b>")
        self.lay.addWidget(awake)
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        self.wake, self.bed = [], []
        for i, name in enumerate(WEEKDAYS):
            grid.addWidget(QLabel(name), i, 0)
            w, b = QTimeEdit(), QTimeEdit()
            for edit, tip in ((w, f"{name.lower()}: when you wake up"), (b, f"{name.lower()}: when you go to bed")):
                edit.setDisplayFormat("HH:mm")
                edit.setToolTip(tip)
                edit.setFixedWidth(130)
            self.wake.append(w)
            self.bed.append(b)
            grid.addWidget(w, i, 1)
            grid.addWidget(b, i, 2)
        grid.setColumnStretch(3, 1)
        self.lay.addLayout(grid)
        self.planner_msg = self._message_label()
        self.lay.addWidget(_button("Save Planner Setup", self._save_planner, primary=True), 0, Qt.AlignLeft)
        self.lay.addWidget(self.planner_msg)
        self.reload_planner()

    def reload_planner(self):
        """The saved setup into the boxes (also when the page is shown again: the Calendar may have changed the term)."""
        from planner import store
        from planner.models import WEEKDAYS
        cfg = store.load_config()
        term = cfg.term
        self.term_line.setText(f"Term: {term.start:%b %d, %Y} to {term.classes_end:%b %d, %Y}, exams until {term.exams_end:%b %d, %Y}"
                               + ("" if store.term_configured() else " (the app's default dates until you save yours)")
                               + (f" · Breaks: {', '.join(b.name for b in term.breaks)}" if term.breaks else " · No breaks"))
        index = self.tz.findData(term.tz)
        self.tz.setCurrentIndex(max(index, 0))
        self.block.setValue(cfg.min_block_minutes)
        for i in range(len(WEEKDAYS)):
            w = cfg.awake.for_weekday(i)
            self.wake[i].setTime(QTime(w.wake.hour, w.wake.minute))
            self.bed[i].setTime(QTime(w.bed.hour, w.bed.minute))

    def _save_planner(self):
        """Validates everything first, then saves it (nothing is saved when anything is wrong)."""
        from planner import store
        from planner.models import AwakeTimes, DayWindow, PlannerError
        try:
            awake = AwakeTimes(tuple(DayWindow(dtime(self.wake[i].time().hour(), self.wake[i].time().minute()), dtime(self.bed[i].time().hour(), self.bed[i].time().minute())) for i in range(7)))
            tz = self.tz.currentData()
            if tz is None:
                raise PlannerError("Choose a time zone from the list.")
            store.set_timezone(tz)
            store.set_min_block(int(self.block.value()))
            store.set_awake(awake)
            self._say(self.planner_msg, "Planner setup saved.")
        except PlannerError as e:
            self._say(self.planner_msg, str(e), ok=False)

    # ------------------------------------------------------------------ Backup
    def _folder_row(self, caption, tip, text, browse_text="Browse", add=False):
        edit = QLineEdit(text)
        edit.setToolTip(tip)
        btn = QPushButton(browse_text)
        btn.setCursor(Qt.PointingHandCursor)
        row = QHBoxLayout()
        row.addWidget(_field(caption, edit, tip), 1)
        row.addWidget(btn, 0, Qt.AlignBottom)
        self.lay.addLayout(row)
        return edit, btn

    def _pick_folder(self, edit):
        chosen = QFileDialog.getExistingDirectory(self, "Choose a Folder", edit.text().strip() or str(Path.home()))
        if chosen:
            edit.setText(str(Path(chosen)))
            edit.editingFinished.emit()

    def _backup(self):
        from datafiles import libbackup
        self._libbackup = libbackup
        self._heading("Backup")
        self.lay.addWidget(_caption("Keeps a copy of every Library file, what each one is, the database and the settings in a folder you choose, so the Library can be brought back quickly if it is ever lost. "
                                    "The folders where you keep the original files are remembered too: files that are missing can be found again there by their size and content. "
                                    "Nothing in your own folders is ever changed or deleted."))
        self.safety, b = self._folder_row("Safety Copies Folder", "where the app keeps the copies it makes by itself: a snapshot each time it starts, and the copies made before a restore, an import, a merge or a delete. "
                                          "a folder in onedrive keeps them safe if this computer is lost", str(database.backups_dir()))
        b.clicked.connect(lambda: self._pick_folder(self.safety))
        self.safety.editingFinished.connect(self._save_safety)
        self.lay.addWidget(_caption("Copies that were made before stay where they were; move that folder yourself if you want them in the new place."))
        cfg = settings.get_backup()
        self.backup_dir, b = self._folder_row("Backup Folder", "a folder outside the project, such as one on another drive or in onedrive", cfg.get("dir") or str(libbackup.default_dir()))
        b.clicked.connect(lambda: self._pick_folder(self.backup_dir))
        self.sources = QPlainTextEdit("\n".join(cfg.get("sources", [])))
        self.sources.setFixedHeight(96)
        self.sources.setPlaceholderText("/Users/you/Documents/School" if sys.platform == "darwin" else "C:\\Users\\you\\OneDrive\\School Documents")
        self.sources.setToolTip("one folder per line, such as your onedrive school documents folder. they are only read")
        add = QPushButton("Add Folder")
        add.setCursor(Qt.PointingHandCursor)
        add.setToolTip("choose a folder in a window and add it to the list")
        add.clicked.connect(self._add_source)
        row = QHBoxLayout()
        row.addWidget(_field("Folders With Your Original Files", self.sources), 1)
        row.addWidget(add, 0, Qt.AlignBottom)
        self.lay.addLayout(row)
        self.backup_dir.editingFinished.connect(self._save_backup)
        self.sources.textChanged.connect(self._sources_changed)
        self.bad_sources = _caption("")
        self.bad_sources.setStyleSheet("color: #e0a030;")
        self.bad_sources.hide()
        self.lay.addWidget(self.bad_sources)
        row = QHBoxLayout()
        row.addWidget(_button("Back Up Now", self._back_up, "copies new and changed files to the backup folder"))
        row.addWidget(_button("Restore Missing Files", self._restore, "adds back the files the library does not have, from the backup folder or your original folders"))
        row.addWidget(_button("Restore Database", self._restore_db, "puts the backed up database and settings back"))
        row.addStretch(1)
        self.lay.addLayout(row)
        self.backup_msg = self._message_label()
        self.lay.addWidget(self.backup_msg)
        self.last_backup = _caption(f"Last backup: {cfg['last'].replace('T', ' ')}" if cfg.get("last") else "")
        self.lay.addWidget(self.last_backup)
        self._sources_changed()
        self._export_import()

    def _save_safety(self):
        text = self.safety.text().strip()
        if text and text != str(database.backups_dir()):
            settings.set_backups_dir("" if text == str(database.DATA_DIR / "Backups") else text)

    def _wanted(self):
        return [s.strip() for s in self.sources.toPlainText().splitlines() if s.strip()]

    def _save_backup(self):
        cfg = settings.get_backup()
        folder, wanted = self.backup_dir.text().strip(), self._wanted()
        if folder != (cfg.get("dir") or str(self._libbackup.default_dir())) or wanted != cfg.get("sources", []):
            settings.set_backup(dir=folder, sources=wanted)

    def _sources_changed(self):
        bad = [p for p in self._wanted() if not Path(p).is_dir()]
        self.bad_sources.setText("These folders were not found: " + ", ".join(bad) if bad else "")
        self.bad_sources.setVisible(bool(bad))
        self._save_backup()

    def _add_source(self):
        chosen = QFileDialog.getExistingDirectory(self, "Choose a Folder", str(Path.home()))
        if chosen:
            lines = self._wanted()
            if str(Path(chosen)) not in lines:
                lines.append(str(Path(chosen)))
            self.sources.setPlainText("\n".join(lines))

    def _back_up(self):
        self._say(self.backup_msg, "Copying the Library...")
        folder = self.backup_dir.text().strip() or None

        def done(r, error):
            if error:
                self._say(self.backup_msg, f"The backup could not be made: {error}", ok=False)
            else:
                self._say(self.backup_msg, f"Backed up {r['books']} files ({r['copied']} new or changed) to {r['folder']}.")
                cfg = settings.get_backup()
                self.last_backup.setText(f"Last backup: {cfg['last'].replace('T', ' ')}" if cfg.get("last") else "")

        self._run(lambda: self._libbackup.back_up(folder), done)

    def _restore(self):
        self._say(self.backup_msg, "Restoring...")
        folder, wanted = self.backup_dir.text().strip() or None, self._wanted()

        def done(r, error):
            if error:
                self._say(self.backup_msg, f"There is no usable backup in that folder: {error}", ok=False)
                return
            text = f"Restored {r['restored']} files; {r['skipped']} were already in the Library."
            if r["missing"]:
                text += f" {len(r['missing'])} files could not be found: " + ", ".join(r["missing"][:8]) + (" ..." if len(r["missing"]) > 8 else "")
            self._say(self.backup_msg, text, ok=not r["missing"])

        self._run(lambda: self._libbackup.restore(folder, wanted), done)

    def _restore_db(self):
        ask = QMessageBox.question(self, "Restore Database", "Replaces the database and settings with the ones in the backup folder (courses, homework, grades, exams, outlines). "
                                   "The current ones are kept next to them as before-restore copies. Restart the app afterwards.\n\nRestore the database now?")
        if ask != QMessageBox.Yes:
            return
        try:
            self._libbackup.restore_database(self.backup_dir.text().strip() or None)
            self._say(self.backup_msg, "The database and settings were restored. Close and reopen the app.")
        except OSError as e:
            self._say(self.backup_msg, f"Could not restore: {e}", ok=False)

    # ---- Export and Import
    def _export_import(self):
        from datafiles import dataimport, exportfiles
        self._exp, self._imp = exportfiles, dataimport
        sub = QLabel("Export and Import")
        sub.setObjectName("h3")
        sub.setStyleSheet("font-size: 17px; font-weight: 700; padding-top: 10px;")
        self.lay.addWidget(sub)
        self.lay.addWidget(_caption("Export My Files makes one zip with your database, settings and imported files (covers, photos, grades and drawings too), to keep as a backup or to take to another device. "
                                    "On that device, install Study Assistant, then choose the zip under Import. Nothing is deleted: a file that is already there and differs is copied to "
                                    f"Backups\\Before Import first. Your files are kept in {exportfiles.DATA_DIR}."))
        self.export_dest, b = self._folder_row("Save the Export In", "a folder outside the program folder, such as the desktop, onedrive or a usb drive", str(Path.home() / "Desktop"))
        b.clicked.connect(lambda: self._pick_folder(self.export_dest))
        self.export_dest.textChanged.connect(self._export_info)
        self.export_info = _caption("")
        self.lay.addWidget(self.export_info)
        self.export_bar = QProgressBar()
        self.export_bar.setRange(0, 100)
        self.export_bar.setTextVisible(True)
        self.export_bar.hide()
        self.export_go = _button("Export My Files", self._start_export, "packs your files into one zip; nothing is changed or removed")
        self.lay.addWidget(self.export_go, 0, Qt.AlignLeft)
        self.lay.addWidget(self.export_bar)
        self.export_msg = self._message_label()
        self.lay.addWidget(self.export_msg)
        self.import_zip, b = self._folder_row("Zip to Import", "a zip made by export my files", "", "Browse")
        self.import_zip.setPlaceholderText("C:\\Users\\you\\Desktop\\StudyAssistant-Files-20261109-1200.zip")
        b.clicked.connect(self._pick_zip)
        self.import_zip.textChanged.connect(self._import_info)
        self.import_info = _caption("")
        self.lay.addWidget(self.import_info)
        self.import_go = _button("Import", self._start_import, "adds the files of the zip to this app; nothing is deleted")
        self.import_go.setEnabled(False)
        self.lay.addWidget(self.import_go, 0, Qt.AlignLeft)
        self.import_bar = QProgressBar()
        self.import_bar.setRange(0, 100)
        self.import_bar.hide()
        self.lay.addWidget(self.import_bar)
        self.import_msg = self._message_label()
        self.lay.addWidget(self.import_msg)
        self._export_info()
        self._export_was_running = self._import_was_running = False

    def _export_info(self):
        self._export_ok = True
        try:
            info = self._exp.estimate()
            space = self._exp.check_space(self.export_dest.text().strip() or ".", info)
            self._export_ok = space["ok"]
            text = (f"About {info['bytes'] / 2**30:.1f} GB ({info['files']} files) will be packed. "
                    f"Free space on {space['drive']}: {space['free'] / 2**30:.1f} GB; the zip needs up to {space['needed'] / 2**30:.1f} GB.")
            if not space["ok"]:
                text += f" Not enough free space on {space['drive']}: {(space['needed'] - space['free']) / 2**30:.1f} GB more are needed. Free some space or choose a folder on another drive."
            self.export_info.setText(text)
            self.export_info.setStyleSheet("" if space["ok"] else "color: #e5484d;")
        except OSError as e:
            self._export_ok = False
            self.export_info.setText(f"That folder cannot be used: {e}")
            self.export_info.setStyleSheet("color: #e0a030;")
        self.export_go.setEnabled(self._export_ok and not self._exp.JOB["running"])

    def _start_export(self):
        self.export_msg.hide()
        if self._exp.start(self.export_dest.text().strip()):
            self.export_go.setEnabled(False)
            self._export_was_running = True

    def _pick_zip(self):
        start = self.import_zip.text().strip() or str(Path.home() / "Desktop")
        chosen, _ = QFileDialog.getOpenFileName(self, "Choose the Zip to Import", start, "Zip files (*.zip);;All files (*)")
        if chosen:
            self.import_zip.setText(str(Path(chosen)))

    def _import_info(self):
        self._import_ok = False
        text = self.import_zip.text().strip()
        self.import_info.setStyleSheet("")
        if text:
            try:
                info = self._imp.inspect(text)
                self.import_info.setText(f"This zip holds {info['files']} files ({info['bytes'] / 2**30:.2f} GB)" + ("" if info["has_db"] else " and no database") + ".")
                self._import_ok = True
            except RuntimeError as e:
                self.import_info.setText(str(e))
                self.import_info.setStyleSheet("color: #e0a030;")
        else:
            self.import_info.setText("")
        self.import_go.setEnabled(self._import_ok and not self._imp.JOB["running"])

    def _start_import(self):
        self.import_msg.hide()
        if self._imp.start(self.import_zip.text().strip()):
            self.import_go.setEnabled(False)
            self._import_was_running = True

    def _poll_jobs(self):
        """The progress bars and the result of an export or an import (their threads fill `JOB`)."""
        for job, bar, msg, go, name in ((self._exp.JOB, self.export_bar, self.export_msg, self.export_go, "_export_was_running"),
                                        (self._imp.JOB, self.import_bar, self.import_msg, self.import_go, "_import_was_running")):
            if job["running"]:
                bar.show()
                bar.setValue(int(min(max(job["fraction"], 0.0), 1.0) * 100))
                bar.setFormat(f"{int(job['fraction'] * 100)}%  {job['message'][:90]}")
                setattr(self, name, True)
            elif getattr(self, name):
                setattr(self, name, False)
                bar.hide()
                if job["error"]:
                    self._say(msg, job["error"], ok=False)
                elif job["result"]:
                    r = job["result"]
                    if isinstance(r, dict):
                        self._say(msg, f"Imported: {r['added']} files added, {r['replaced']} existing files replaced, {r['same']} existing files written again with the same content. "
                                       "Close and reopen the app to use them." + (f" The files that were replaced were first copied to {r['backup']}." if r["backup"] else ""))
                    else:
                        self._say(msg, f"Done: {r}")
                self._export_info()
                self._import_info()

    # ------------------------------------------------------------------ Keyboard Shortcuts
    def _shortcuts(self):
        self._heading("Keyboard Shortcuts")
        self.lay.addWidget(_caption("Type a key, such as d, or a combination, such as ctrl+z. Esc is the Escape key. A shortcut works when the pointer is in the file and you are not typing in a box. "
                                    "These keys are fixed: F2 saves a screenshot of the app window, F11 turns full screen on and off, and Esc leaves full screen."))
        self._reader_keys()
        grid = QGridLayout()
        grid.setHorizontalSpacing(24)
        rows = [("F2", "saves a screenshot of the app window (in the screenshots folder of your data folder)"), ("F11", "turns full screen on and off"),
                ("Esc", "leaves full screen")]
        for i, (key, what) in enumerate(rows):
            k = QLabel(f"<b>{key}</b>")
            grid.addWidget(k, i, 0)
            grid.addWidget(QLabel(what), i, 1)
        grid.setColumnStretch(1, 1)
        self.lay.addLayout(grid)

    READER_KEYS = [("draw", "Drawing Mode (On and Off)", "turns drawing mode on; pressing it again turns it off"), ("pen", "Pen", "the pen, while drawing"),
                   ("highlighter", "Highlighter", "the highlighter, while drawing"), ("eraser", "Eraser", "the eraser, while drawing"), ("undo", "Undo", "undoes the last drawing, while drawing"),
                   ("leave", "Leave Drawing Mode", "turns drawing mode off")]

    def _reader_keys(self):
        """The drawing keys of the homework and exam reader, saved as they are changed."""
        sub = QLabel("Homework and Exam Reader")
        sub.setStyleSheet("font-size: 17px; font-weight: 700; padding-top: 6px;")
        self.lay.addWidget(sub)
        saved = settings.get_keys()["reader"]
        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        self.key_edits = {}
        for i, (action, label, tip) in enumerate(self.READER_KEYS):
            edit = QLineEdit(saved[action])
            edit.setMaxLength(16)
            edit.setToolTip(tip)
            edit.textChanged.connect(self._keys_changed)
            self.key_edits[action] = edit
            grid.addWidget(_field(label, edit, tip), i // 3, i % 3)
        self.lay.addLayout(grid)
        self.key_note = _caption("")
        self.lay.addWidget(self.key_note)
        self.lay.addWidget(_button("Reset to Defaults", self._keys_reset, "puts the reader shortcuts back as they were"), 0, Qt.AlignLeft)

    _MODS = ("ctrl", "alt", "shift")
    _NAMED = ("esc", "enter", "tab", "space", "backspace", "delete", "home", "end", "pageup", "pagedown", "arrowup", "arrowdown", "arrowleft", "arrowright") + tuple(f"f{i}" for i in range(1, 13))

    @classmethod
    def normal_key(cls, text):
        """The binding as the reader reads it ('ctrl+z'), or None when it is not a key."""
        t = (text or "").strip().lower().replace(" ", "").replace("control", "ctrl").replace("escape", "esc").replace("cmd", "ctrl")
        parts = t.split("+") if t != "+" else ["+"]
        if t.endswith("++"):
            parts = t[:-2].split("+") + ["+"]
        key, mods = parts[-1], parts[:-1]
        if not key or any(m not in cls._MODS for m in mods) or len(set(mods)) != len(mods) or not (len(key) == 1 or key in cls._NAMED):
            return None
        return "+".join([m for m in cls._MODS if m in mods] + [key])

    def _keys_changed(self, *_):
        fixed = {a: self.normal_key(e.text()) for a, e in self.key_edits.items()}
        bad = [label for (a, label, _t) in self.READER_KEYS if fixed[a] is None]
        if bad:
            self._say(self.key_note, "Not a key: " + ", ".join(bad) + ". Use a single key such as d, or a combination such as ctrl+z.", ok=False)
            return
        used = list(fixed.values())
        if len(used) != len(set(used)):
            self._say(self.key_note, "The same key is used for more than one action in this reader.", ok=False)
        else:
            self.key_note.hide()
        if fixed != settings.get_keys()["reader"]:
            settings.set_keys("reader", **fixed)

    def _keys_reset(self):
        settings.reset_keys("reader")
        saved = settings.get_keys()["reader"]
        for action, edit in self.key_edits.items():
            edit.blockSignals(True)
            edit.setText(saved[action])
            edit.blockSignals(False)
        self.key_note.hide()

    # ------------------------------------------------------------------ Help
    def _help(self):
        from desktop import helpinfo
        self._heading("Help")
        self.lay.addWidget(_caption(f"Answers to common questions. More help is on the <a href=\"{helpinfo.HELP_URL}\">project page</a>."))
        again = _button("Show the Tutorial Again", self._tutorial_again, "the getting-started checklist on the home page")
        self.lay.addWidget(again, 0, Qt.AlignLeft)
        files = helpinfo.where_files()
        for question, answer in helpinfo.FAQ:
            self.lay.addWidget(_Expander(question, answer.replace("{files}", files)))
        self.lay.addWidget(_caption("Did not find your answer? Report it below."))

    def _tutorial_again(self):
        settings.set_tutorial(mode="active", welcomed=True)
        self.tutorial_requested.emit()

    # ------------------------------------------------------------------ Report an Issue
    def _report(self):
        from desktop import helpinfo
        self._helpinfo = helpinfo
        self._heading("Report an Issue")
        self.lay.addWidget(_caption("Found a problem, or have an idea? This opens a ready-made report on GitHub in your browser. You read it and press Submit there; the app sends nothing by itself. "
                                    "A free GitHub account is needed, and reports are public, so leave out anything personal."))
        self.kind = QComboBox()
        self.kind.addItems(list(helpinfo.KINDS))
        self.kind.setFixedWidth(320)
        self.lay.addWidget(_field("What Kind of Report?", self.kind))
        self.summary = QLineEdit()
        self.summary.setPlaceholderText("One line, such as: the quiz page stays empty")
        self.lay.addWidget(_field("Short Summary", self.summary))
        self.details = QPlainTextEdit()
        self.details.setPlaceholderText("What happened, and what did you expect?")
        self.details.setFixedHeight(110)
        self.lay.addWidget(_field("Details", self.details))
        self.steps = QPlainTextEdit()
        self.steps.setPlaceholderText("1. Open Courses  2. Open a course  3. ...")
        self.steps.setFixedHeight(80)
        self.lay.addWidget(_field("Steps to Reproduce (Optional)", self.steps))
        self.attached = []                                             # screenshots chosen from disk
        self.attach_label = _caption("")
        row = QHBoxLayout()
        row.addWidget(_button("Attach Screenshots (Optional)", self._attach, "pictures of the problem. github takes them when you drop them into the report's text box; the app puts them in one folder for you"))
        row.addWidget(self.attach_label, 1)
        self.lay.addLayout(row)
        self.recent = QListWidget()
        self.recent.setSelectionMode(QListWidget.MultiSelection)
        self.recent.setFixedHeight(96)
        self.recent.setToolTip("the newest pictures F2 saved in the screenshots folder")
        self.recent_label = QLabel("Or Pick Screenshots You Saved With F2")
        self.lay.addWidget(self.recent_label)
        self.lay.addWidget(self.recent)
        self.fill_recent()
        self.shot_note = _caption("A screenshot shows everything that was on the screen. Look at each one before you send it: reports are public.")
        self.lay.addWidget(self.shot_note)
        self.sys_box = QCheckBox("Include Technical Details")
        self.sys_box.setChecked(True)
        self.sys_box.setToolTip("the app version and the kind of computer. no names, folders or files of yours")
        self.log_box = QCheckBox("Include the End of the App's Log")
        self.log_box.setToolTip("the last lines of the log the installed app keeps, with your name and folders replaced. you can read exactly what is included in the preview")
        row = QHBoxLayout()
        row.addWidget(self.sys_box)
        row.addWidget(self.log_box)
        row.addStretch(1)
        self.lay.addLayout(row)
        self.log_note = _caption("There is no log yet (only the installed app keeps one).")
        self.log_note.setVisible(False)
        self.lay.addWidget(self.log_note)
        self.preview = _Expander("Preview of the Report", "")
        self.preview_title = QLabel()
        self.preview_body = QTextEdit()
        self.preview_body.setReadOnly(True)
        self.preview_body.setFixedHeight(200)
        self.preview.body_layout.addWidget(self.preview_title)
        self.preview.body_layout.addWidget(self.preview_body)
        self.lay.addWidget(self.preview)
        self.open_btn = _button("Open on GitHub", self._open_issue, "", primary=True)
        self.lay.addWidget(self.open_btn, 0, Qt.AlignLeft)
        self.lay.addWidget(_caption(f"Your browser does not open? Copy the report from the preview and post it at <a href=\"{helpinfo.ISSUES_URL}\">{helpinfo.ISSUES_URL}</a>."))
        self.report_msg = self._message_label()
        self.lay.addWidget(self.report_msg)
        for w in (self.summary,):
            w.textChanged.connect(self._report_changed)
        for w in (self.details, self.steps):
            w.textChanged.connect(self._report_changed)
        self.kind.currentIndexChanged.connect(self._report_changed)
        self.sys_box.toggled.connect(self._report_changed)
        self.log_box.toggled.connect(self._report_changed)
        self.recent.itemSelectionChanged.connect(self._report_changed)
        self._report_changed()

    def fill_recent(self):
        self.recent.clear()
        shots = self._helpinfo.recent_screenshots()
        for p in shots:
            item = QListWidgetItem(p.stem.replace("Study Assistant ", ""))
            item.setData(Qt.UserRole, str(p))
            self.recent.addItem(item)
        self.recent.setVisible(bool(shots))
        self.recent_label.setVisible(bool(shots))

    def _attach(self):
        types = " ".join(f"*.{t}" for t in self._helpinfo.IMAGE_TYPES)
        files, _ = QFileDialog.getOpenFileNames(self, "Attach Screenshots", str(Path.home() / "Pictures"), f"Pictures ({types})")
        if files:
            self.attached = [Path(f) for f in files]
            self.attach_label.setText(", ".join(p.name for p in self.attached))
            self._report_changed()

    def _picked(self):
        saved = [Path(i.data(Qt.UserRole)) for i in self.recent.selectedItems()]
        return self.attached + saved

    def _report_changed(self):
        h = self._helpinfo
        n = len(self._picked())
        self.shot_note.setVisible(bool(n))
        self.log_note.setVisible(self.log_box.isChecked() and not h.log_tail())
        kind = self.kind.currentText()
        self._title, self._body = h.build_report(kind, self.summary.text() or "(no summary)", self.details.toPlainText(), self.steps.toPlainText(),
                                                 self.sys_box.isChecked(), self.log_box.isChecked(), n)
        self.preview_title.setText(f"<b>{self._title}</b>")
        self.preview_body.setPlainText(self._body)
        ready = bool(self.summary.text().strip() and self.details.toPlainText().strip())
        self.open_btn.setEnabled(ready)
        self.open_btn.setToolTip("opens the report in your browser; it is only sent when you press submit there" if ready else "fill in the summary and the details first")

    def _open_issue(self):
        h = self._helpinfo
        picked = self._picked()
        folder, names, problems = h.prepare_attachments([], picked) if picked else (None, [], [])
        url = h.issue_url(self.kind.currentText(), self._title, self._body)
        try:
            webbrowser.open(url)
            message = "The report is open in your browser. Read it and press Submit new issue there."
        except Exception:
            message = "The browser could not be opened. Copy the report from the preview and post it on the project page."
        if folder:
            h.reveal(folder)
            message += f" The {len(names)} screenshot{'s are' if len(names) != 1 else ' is'} in the folder that opened: drag {'them' if len(names) != 1 else 'it'} into the description box."
        if problems:
            message += " " + " ".join(problems)
        self._say(self.report_msg, message)

    # ------------------------------------------------------------------ Danger Zone
    def _danger(self):
        self._heading("Danger Zone")
        box = QFrame()
        box.setObjectName("card")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(16, 12, 16, 14)
        lay.addWidget(QLabel("<b>Clear All Library</b>"))
        lay.addWidget(_caption("Removes every file from the Library: the records and the stored copies. A backup is made first, and nothing is removed if that fails. "
                               "Your original files in your own folders and in onedrive are not touched."))
        self.clear_confirm = QLineEdit()
        self.clear_confirm.setPlaceholderText("CLEAR LIBRARY")
        lay.addWidget(_field("Type CLEAR LIBRARY to confirm", self.clear_confirm))
        self.clear_btn = _button("Clear All Library", self._clear_library, primary=True)
        self.clear_btn.setEnabled(False)
        self.clear_confirm.textChanged.connect(lambda t: self.clear_btn.setEnabled(t.strip() == "CLEAR LIBRARY"))
        lay.addWidget(self.clear_btn, 0, Qt.AlignLeft)
        self.clear_msg = self._message_label()
        lay.addWidget(self.clear_msg)
        self.lay.addWidget(box)

    def _clear_library(self):
        self.clear_btn.setEnabled(False)
        self._say(self.clear_msg, "Backing up, then clearing...")

        def done(r, error):
            self.clear_confirm.clear()
            if error:
                self._say(self.clear_msg, f"Nothing was removed: {error}", ok=False)
            else:
                self._say(self.clear_msg, f"Removed {r['books']} files from the Library. The backup is in {r['backup']}.")
                self.library_cleared.emit()

        self._run(self._libbackup.clear_library, done)

    library_cleared = Signal()
    tutorial_requested = Signal()

    # ------------------------------------------------------------------ About
    def _about(self):
        from desktop import helpinfo
        from version import VERSION
        self._heading("About")
        self.lay.addWidget(_caption(f"Study Assistant version {VERSION} · <a href=\"{helpinfo.REPO_URL}\">Project page on GitHub</a> · Free software under the "
                                    f"<a href=\"{helpinfo.REPO_URL}/blob/main/LICENSE\">GNU AGPL-3.0</a>, made with <a href=\"{helpinfo.REPO_URL}/blob/main/THIRD-PARTY.md\">these open-source tools</a>"))


class _Expander(QWidget):
    """A heading with a body that opens and closes (the classic page's expanders)."""

    def __init__(self, title, markdown):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.head = QPushButton()
        self.head.setStyleSheet("QPushButton { border: 1px solid rgba(128,128,128,0.35); border-radius: 8px; padding: 9px 12px; text-align: left; }")
        self.head.setCursor(Qt.PointingHandCursor)
        self.head.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.title = title
        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(12, 8, 12, 8)
        if markdown:
            lab = QLabel()
            lab.setTextFormat(Qt.MarkdownText)
            lab.setText(markdown)
            lab.setWordWrap(True)
            lab.setOpenExternalLinks(True)
            lab.setTextInteractionFlags(Qt.TextBrowserInteraction)
            self.body_layout.addWidget(lab)
        self.body.hide()
        self.head.clicked.connect(self._toggle)
        self._set_text()
        lay.addWidget(self.head)
        lay.addWidget(self.body)

    def _set_text(self):
        self.head.setText(f"{'▾' if self.body.isVisible() else '▸'}  {self.title}")

    def _toggle(self):
        self.body.setVisible(not self.body.isVisible())
        self._set_text()
