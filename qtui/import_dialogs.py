"""The two imports of the Task List (native): Import From Syllabus (the homework, quizzes and exams of each course of the term: what its course page has and what its syllabus in the Library says) and Import From
Calendar (Canvas, Brightspace, Google Calendar or Shovel: a link that is read again to keep up to date, or an .ics file). The logic is `planner.syllabus_import`, `planner.calsync` and `planner.calimport`."""
import uuid
from datetime import date, datetime, time, timezone
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QTableWidget, QTableWidgetItem,
                               QTabWidget, QVBoxLayout, QWidget)

from core import crud, settings
from planner import calimport, calsync, store, tasks as T
from planner import syllabus_import as SI

CAT_COLUMNS = ["Add", "Title", "Category", "Due Date", "Due Time", "Estimate (Minutes)", "On Calendar", "Done", "Status"]


def _caption(text):
    lab = QLabel(text)
    lab.setObjectName("muted")
    lab.setWordWrap(True)
    return lab


def _check_item(on, enabled=True):
    item = QTableWidgetItem("")
    item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable if enabled else Qt.ItemIsEnabled)
    item.setCheckState(Qt.Checked if on else Qt.Unchecked)
    return item


def _text_item(text, editable=True):
    item = QTableWidgetItem("" if text is None else str(text))
    item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | (Qt.ItemIsEditable if editable else Qt.NoItemFlags))
    return item


def _combo(options, current):
    box = QComboBox()
    box.addItems(list(options))
    box.setCurrentText(current if current in options else options[0])
    return box


def _checked(table, r, c):
    item = table.item(r, c)
    return bool(item and item.checkState() == Qt.Checked)


def _cell(table, r, c):
    item = table.item(r, c)
    return item.text().strip() if item else ""


class SyllabusImportDialog(QDialog):
    """Reads the homework, quizzes and exams of each ticked course and adds every new one to the Task List at once; one course can be checked row by row first."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Import From Syllabus")
        self.resize(900, 720)
        self.message = ""
        self.changed = False
        self.all_courses, self.term_ids = SI._term_course_ids()
        lay = QVBoxLayout(self)
        if not self.all_courses:
            lay.addWidget(QLabel("Add a course first."))
            return
        self.tz = store.get_term().zone
        self.on_pages = QCheckBox("Also Write Homework and Exams on the Course Pages")
        self.on_pages.setChecked(True)
        self.on_pages.setToolTip("the homework and the exams found are put on each course page (Homework and Exams tabs) as well as in the Task List; what a page has already is not added twice")
        lay.addWidget(self.on_pages)
        lay.addWidget(QLabel("<b>Active Courses of This Term</b>"))
        self.boxes, self.notes, self.plans = {}, {}, {}
        if not self.term_ids:
            lay.addWidget(_caption("No active course in this term."))
        for cid in self.term_ids:
            lay.addWidget(self._line(cid, True))
        others = [i for i in self.all_courses if i not in self.term_ids]
        if others:
            lay.addWidget(QLabel(f"<b>Other Courses, Self-Study Included ({len(others)}, Not Ticked Unless You Choose Them)</b>"))
            for cid in others:
                lay.addWidget(self._line(cid, False))
        self.go = QPushButton()
        self.go.setObjectName("primary")
        self.go.clicked.connect(self._import_all)
        lay.addWidget(self.go, 0, Qt.AlignLeft)
        lay.addWidget(_caption("Only the ticked courses are read. A syllabus file is read from the Library (type Syllabus). A task that is already in the list is never added twice."))
        lay.addWidget(QLabel("<b>Check One Course First, or Paste a Schedule</b>"))
        self.course = QComboBox()
        for cid in self.term_ids + others:
            self.course.addItem(crud.label(self.all_courses[cid]), cid)
        lay.addWidget(self.course)
        self.paste = QPlainTextEdit()
        self.paste.setPlaceholderText("Paste the course schedule from a syllabus here to read it as well")
        self.paste.setFixedHeight(80)
        lay.addWidget(self.paste)
        self.found = QLabel()
        lay.addWidget(self.found)
        self.table = QTableWidget(0, len(CAT_COLUMNS))
        self.table.setHorizontalHeaderLabels(CAT_COLUMNS)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setMinimumHeight(180)
        lay.addWidget(self.table, 1)
        bar = QHBoxLayout()
        add_row = QPushButton("Add Row")
        add_row.clicked.connect(lambda: self._add_row({"Add": True, "Title": "", "Category": "Homework", "Due Date": date.today(), "Due Time": time(23, 59), "Estimate (Minutes)": None,
                                                         "On Calendar": False, "Done": False, "Status": "New"}))
        bar.addWidget(add_row)
        bar.addStretch(1)
        lay.addLayout(bar)
        self.mtable = QTableWidget(0, 5)
        self.mtable.setHorizontalHeaderLabels(["Add", "Days", "Start", "End", "Location"])
        self.mtable.horizontalHeader().setStretchLastSection(True)
        self.mtable.setMaximumHeight(110)
        self.mlabel = QLabel("<b>Class times</b> (this course has none yet)")
        lay.addWidget(self.mlabel)
        lay.addWidget(self.mtable)
        self.apply_btn = QPushButton()
        self.apply_btn.clicked.connect(self._apply_selected)
        lay.addWidget(self.apply_btn, 0, Qt.AlignLeft)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        lay.addWidget(close, 0, Qt.AlignRight)
        self.course.currentIndexChanged.connect(self._load_course)
        self.paste.textChanged.connect(self._load_course)
        self.table.itemChanged.connect(lambda _i: self._count())
        self.mtable.itemChanged.connect(lambda _i: self._count())
        self._load_course()
        self._totals()

    # ---- the ticked courses
    def _line(self, cid, default):
        host = QWidget()
        hl = QVBoxLayout(host)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(0)
        box = QCheckBox(crud.label(self.all_courses[cid]))
        box.setChecked(default)
        note = _caption("")
        hl.addWidget(box)
        hl.addWidget(note)
        self.boxes[cid], self.notes[cid] = box, note
        box.toggled.connect(lambda _v, c=cid: self._ticked(c))
        self._ticked(cid)
        return host

    def _ticked(self, cid):
        if self.boxes[cid].isChecked():
            self.plans[cid] = SI.course_plan(cid)
            rows, guesses = self.plans[cid]
            files = len(SI.syllabus_files(cid))
            fresh = sum(1 for r in rows if r["Add"])
            self.notes[cid].setText(f"{fresh} new task{'s' if fresh != 1 else ''} · {sum(1 for r in rows if r['Status'] == 'Already Added')} already added · "
                                    + (f"{files} syllabus file{'s' if files != 1 else ''} in the Library" if files else "no syllabus in the Library")
                                    + (f" · {len(guesses)} class time{'s' if len(guesses) != 1 else ''} found" if guesses else ""))
        else:
            self.plans.pop(cid, None)
            self.notes[cid].setText("")
        if hasattr(self, "go"):
            self._totals()

    def _picked(self):
        return [cid for cid, b in self.boxes.items() if b.isChecked()]

    def _totals(self):
        picked = self._picked()
        total = sum(1 for cid in picked for r in self.plans[cid][0] if r["Add"])
        self.go.setText(f"Import {total} New Task{'s' if total != 1 else ''}")
        self.go.setEnabled(bool(picked) and (total > 0 or any(self.plans[c][1] for c in picked)))

    def _import_all(self):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            results = SI.auto_import(self._picked(), self.tz, self.on_pages.isChecked())
        finally:
            QApplication.restoreOverrideCursor()
        n, ev, mt = sum(r[1] for r in results), sum(r[2] for r in results), sum(r[3] for r in results)
        bad = [p for r in results for p in r[4]]
        self.message = (f"Imported {n} task{'s' if n != 1 else ''}" + (f", {ev} exam{'s' if ev != 1 else ''} on the Calendar" if ev else "") + (f", {mt} class time{'s' if mt != 1 else ''}" if mt else "")
                        + ". Change or delete any of them in the list." + (f" Not added: {'; '.join(bad[:3])}" if bad else ""))
        self.changed = True
        QMessageBox.information(self, "Import From Syllabus", self.message)
        self.accept()

    # ---- one course, row by row
    def _load_course(self, *_):
        cid = self.course.currentData()
        rows, guesses = SI.course_plan(cid)
        pasted = self.paste.toPlainText()
        if pasted.strip():
            items, g2 = SI.syllabus_items(cid, pasted)
            rows = SI.import_rows(cid, items, rows)
            guesses = g2 if not crud.list_meetings(cid) else []
        self.found.setText(f"<b>Found {len(rows)} dated item{'s' if len(rows) != 1 else ''}</b>" + (f" and {len(guesses)} class time{'s' if len(guesses) != 1 else ''}" if guesses else "")
                           + ". Change anything, add rows, and uncheck what you do not want.")
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for r in rows:
            self._add_row(r)
        self.table.blockSignals(False)
        self.mtable.blockSignals(True)
        self.mtable.setRowCount(0)
        for g in guesses:
            r = self.mtable.rowCount()
            self.mtable.insertRow(r)
            self.mtable.setItem(r, 0, _check_item(True))
            for c, v in enumerate((", ".join(SI.DAY_NAMES[d] for d in g.days), g.start, g.end, g.location), 1):
                self.mtable.setItem(r, c, _text_item(v))
        self.mtable.blockSignals(False)
        self.mlabel.setVisible(bool(guesses))
        self.mtable.setVisible(bool(guesses))
        self._count()

    def _add_row(self, r):
        n = self.table.rowCount()
        self.table.insertRow(n)
        self.table.setItem(n, 0, _check_item(r.get("Add")))
        self.table.setItem(n, 1, _text_item(r.get("Title")))
        self.table.setCellWidget(n, 2, _combo(list(T.CATEGORIES), r.get("Category") or "Homework"))
        due = r.get("Due Date")
        self.table.setItem(n, 3, _text_item(due.isoformat() if hasattr(due, "isoformat") else due))
        at = r.get("Due Time")
        self.table.setItem(n, 4, _text_item(at.strftime("%H:%M") if hasattr(at, "strftime") else (at or "23:59")))
        self.table.setItem(n, 5, _text_item(r.get("Estimate (Minutes)") or ""))
        self.table.setItem(n, 6, _check_item(r.get("On Calendar")))
        self.table.setItem(n, 7, _check_item(r.get("Done")))
        self.table.setItem(n, 8, _text_item(r.get("Status") or "New", editable=False))

    def _rows(self):
        out = []
        for r in range(self.table.rowCount()):
            try:
                due = date.fromisoformat(_cell(self.table, r, 3))
            except ValueError:
                due = None
            try:
                at = time.fromisoformat(_cell(self.table, r, 4) or "23:59")
            except ValueError:
                at = time(23, 59)
            est = _cell(self.table, r, 5)
            out.append({"Add": _checked(self.table, r, 0), "Title": _cell(self.table, r, 1), "Category": self.table.cellWidget(r, 2).currentText(), "Due Date": due, "Due Time": at,
                        "Estimate (Minutes)": int(est) if est.isdigit() else None, "On Calendar": _checked(self.table, r, 6), "Done": _checked(self.table, r, 7)})
        return out

    def _meetings(self):
        out = []
        for r in range(self.mtable.rowCount()):
            try:
                out.append({"Add": _checked(self.mtable, r, 0), "Days": _cell(self.mtable, r, 1), "Start": time.fromisoformat(_cell(self.mtable, r, 2)),
                            "End": time.fromisoformat(_cell(self.mtable, r, 3)), "Location": _cell(self.mtable, r, 4)})
            except ValueError:
                continue
        return out

    def _count(self):
        rows, meetings = self._rows(), self._meetings()
        n = sum(1 for r in rows if r["Add"] and r["Title"] and r["Due Date"]) + sum(1 for m in meetings if m["Add"])
        self.apply_btn.setText(f"Add {n} Selected")
        self.apply_btn.setEnabled(n > 0)

    def _apply_selected(self):
        cid = self.course.currentData()
        n, ev, mt, problems = SI.apply_import(cid, self._rows(), self._meetings(), self.tz, self.on_pages.isChecked())
        self.message = (f"Added {n} task{'s' if n != 1 else ''}" + (f", {ev} on the Calendar" if ev else "") + (f" and {mt} class time{'s' if mt != 1 else ''}" if mt else "") + "."
                        + (f" Not added: {'; '.join(problems[:3])}" if problems else ""))
        self.changed = True
        QMessageBox.information(self, "Import From Syllabus", self.message)
        self.accept()


class CalendarImportDialog(QDialog):
    """Bring the assignments and events of Canvas, Brightspace, Google Calendar or Shovel into the planner."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Import From Calendar")
        self.resize(900, 720)
        self.message = ""
        self.changed = False
        self.lay = QVBoxLayout(self)
        self.lay.addWidget(_caption("Bring the assignments and events of Canvas, Brightspace, Google Calendar or Shovel into the planner. A calendar link keeps them up to date; a file is a one-time import."))
        self.feeds_host = QWidget()
        self.lay.addWidget(self.feeds_host)
        self._feeds()
        self.tabs = QTabWidget()
        self.lay.addWidget(self.tabs, 1)
        self.tabs.addTab(self._link_tab(), "Add a Calendar Link")
        self.tabs.addTab(self._file_tab(), "Import a File")
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        self.lay.addWidget(close, 0, Qt.AlignRight)

    # ---- the saved calendars
    def _feeds(self):
        if self.feeds_host.layout():
            while self.feeds_host.layout().count():
                item = self.feeds_host.layout().takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
                elif item.layout():
                    while item.layout().count():
                        w = item.layout().takeAt(0).widget()
                        if w:
                            w.deleteLater()
            lay = self.feeds_host.layout()
        else:
            lay = QVBoxLayout(self.feeds_host)
            lay.setContentsMargins(0, 0, 0, 0)
        feeds = settings.list_feeds()
        if not feeds:
            return
        lay.addWidget(QLabel("<b>Your Calendars</b>"))
        for f in feeds:
            row = QHBoxLayout()
            row.addWidget(QLabel(f"<b>{f['name']}</b><br>{f['kind']}"), 2)
            info = _caption((f"Last read {f['last_sync']}" if f.get("last_sync") else "Not read yet") + (f" · {f['status']}" if f.get("status") else "")
                            + f" · brings in {'tasks' if f.get('tasks', True) else ''}{' and ' if f.get('tasks', True) and f.get('events', True) else ''}{'events' if f.get('events', True) else ''}")
            row.addWidget(info, 3)
            sync, drop = QPushButton("Sync Now"), QPushButton("Remove")
            drop.setToolTip("stop reading this calendar (what it brought in stays)")
            sync.clicked.connect(lambda _=False, feed=f: self._sync(feed))
            drop.clicked.connect(lambda _=False, fid=f["id"]: self._drop(fid))
            row.addWidget(sync)
            row.addWidget(drop)
            host = QWidget()
            host.setLayout(row)
            lay.addWidget(host)
        auto = QCheckBox("Read my calendars when the app opens")
        auto.setChecked(settings.get_auto_sync())
        auto.setToolTip("at most every few hours; only what you already brought in is updated and new items of the kinds you chose are added")
        auto.toggled.connect(settings.set_auto_sync)
        lay.addWidget(auto)

    def _sync(self, feed):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.message = calimport.sync_one(feed)
        finally:
            QApplication.restoreOverrideCursor()
        self.changed = True
        QMessageBox.information(self, "Import From Calendar", self.message)
        self._feeds()

    def _drop(self, fid):
        settings.remove_feed(fid)
        self._feeds()

    # ---- a link
    def _link_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        self.kind = QComboBox()
        self.kind.addItems(list(settings.FEED_KINDS))
        lay.addWidget(QLabel("Service"))
        lay.addWidget(self.kind)
        self.help = _caption("")
        self.help.setTextFormat(Qt.MarkdownText)
        lay.addWidget(self.help)
        self.name, self.url = QLineEdit(), QLineEdit()
        self.url.setPlaceholderText("https://... or webcal://...")
        self.url.setToolTip("the private link of your calendar; it is only kept on this computer, and only read")
        lay.addWidget(QLabel("Name"))
        lay.addWidget(self.name)
        lay.addWidget(QLabel("Calendar Link"))
        lay.addWidget(self.url)
        row = QHBoxLayout()
        self.tasks_on, self.events_on = QCheckBox("Bring in assignments and due dates as tasks"), QCheckBox("Bring in events")
        self.tasks_on.setChecked(True)
        self.events_on.setChecked(True)
        row.addWidget(self.tasks_on)
        row.addWidget(self.events_on)
        lay.addLayout(row)
        self.read = QPushButton("Read the Calendar")
        self.read.setEnabled(False)
        self.read.clicked.connect(self._read_link)
        lay.addWidget(self.read, 0, Qt.AlignLeft)
        self.feed_id = uuid.uuid4().hex[:8]
        self.link_found = None
        self.link_review = _Review(self)
        lay.addWidget(self.link_review, 1)
        self.kind.currentTextChanged.connect(self._kind)
        self.url.textChanged.connect(lambda t: self.read.setEnabled(bool(t.strip())))
        self._kind(self.kind.currentText())
        return page

    def _kind(self, kind):
        self.help.setText(calimport.HELP.get(kind, ""))
        self.name.setText(kind)

    def _read_link(self):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            text = calsync.fetch(self.url.text().strip())
            found = calsync.rows(text, self.feed_id, courses=calimport._courses(), source=self.kind.currentText())
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "Import From Calendar", f"The calendar could not be read: {str(e)[:160]}")
            return
        QApplication.restoreOverrideCursor()
        found = [r for r in found if (r["kind"] == "Task" and self.tasks_on.isChecked()) or (r["kind"] == "Event" and self.events_on.isChecked())]
        self.link_review.show_rows(found, self.feed_id, after=self._keep)

    def _keep(self, keys):
        settings.add_feed(self.feed_id, self.name.text(), self.kind.currentText(), self.url.text().strip(), self.tasks_on.isChecked(), self.events_on.isChecked())
        settings.mark_feed_seen(self.feed_id, keys)
        settings.update_feed(self.feed_id, last_sync=datetime.now().strftime("%b %d, %H:%M"), synced_at=datetime.now(timezone.utc).isoformat())

    # ---- a file
    def _file_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        pick = QPushButton("Choose a Calendar File (.ics)")
        pick.setToolTip("Google Calendar: Settings > Import & export > Export. Canvas, Brightspace and Shovel: save the feed link's file.")
        pick.clicked.connect(self._pick_file)
        lay.addWidget(pick, 0, Qt.AlignLeft)
        self.file_review = _Review(self)
        lay.addWidget(self.file_review, 1)
        return page

    def _pick_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Calendar File", str(Path.home()), "Calendar files (*.ics)")
        if not path:
            return
        try:
            found = calsync.rows(Path(path).read_text(encoding="utf-8", errors="replace"), "file", courses=calimport._courses())
        except Exception as e:
            QMessageBox.warning(self, "Import From Calendar", f"The file could not be read: {str(e)[:160]}")
            return
        self.file_review.show_rows(found, "file")


class _Review(QWidget):
    """The table of rows to check (task or event, course, category), and the button that saves them."""

    def __init__(self, dialog):
        super().__init__()
        self.dialog = dialog
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.note = _caption("")
        lay.addWidget(self.note)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["Add", "Type", "Title", "When", "Course", "Category", "Status"])
        self.table.horizontalHeader().setStretchLastSection(True)
        lay.addWidget(self.table, 1)
        self.cap = _caption("Task: has a due date and is planned around. Event: a block on the Calendar. Change the type, the course or the category in the table before adding.")
        lay.addWidget(self.cap)
        self.go = QPushButton()
        self.go.setObjectName("primary")
        self.go.clicked.connect(self._add)
        lay.addWidget(self.go, 0, Qt.AlignLeft)
        self.found, self.feed_id, self.after = [], None, None
        self.table.itemChanged.connect(lambda _i: self._count())
        self.cap.hide()
        self.go.hide()
        self.table.hide()

    def show_rows(self, found, feed_id, after=None):
        self.found, self.feed_id, self.after = found, feed_id, after
        self.note.setText("" if found else "Nothing to bring in: the calendar has no upcoming items.")
        courses = {c["id"]: crud.label(c) for c in crud.list_courses(section=None)}
        self.names = ["No Course"] + list(courses.values())
        self.by_name = {v: k for k, v in courses.items()}
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for r in found:
            n = self.table.rowCount()
            self.table.insertRow(n)
            self.table.setItem(n, 0, _check_item(not r["exists"] or r["changed"]))
            self.table.setCellWidget(n, 1, _combo(["Task", "Event"], r["kind"]))
            self.table.setItem(n, 2, _text_item(r["title"]))
            self.table.setItem(n, 3, _text_item(calimport._when(r), editable=False))
            self.table.setCellWidget(n, 4, _combo(self.names, courses.get(r["course_id"], "No Course")))
            self.table.setCellWidget(n, 5, _combo(list(T.CATEGORIES), r["category"]))
            self.table.setItem(n, 6, _text_item("Changed" if r["changed"] else "Already There" if r["exists"] else "New", editable=False))
        self.table.blockSignals(False)
        for w in (self.table, self.cap, self.go):
            w.setVisible(bool(found))
        self._count()

    def _chosen(self):
        out = []
        for i, r in enumerate(self.found):
            if _checked(self.table, i, 0):
                out.append({**r, "kind": self.table.cellWidget(i, 1).currentText(), "title": (_cell(self.table, i, 2) or r["title"]).strip(),
                            "category": self.table.cellWidget(i, 5).currentText(), "course_id": self.by_name.get(self.table.cellWidget(i, 4).currentText())})
        return out

    def _count(self):
        n = len(self._chosen())
        self.go.setText(f"Add {n} Item{'s' if n != 1 else ''}")
        self.go.setEnabled(n > 0)

    def _add(self):
        chosen = self._chosen()
        result = calsync.apply(chosen, self.feed_id)
        if self.after:
            self.after([r["key"] for r in self.found])
        self.dialog.message = f"Added {result['added']}, updated {result['updated']}" + (f", skipped {result['skipped']}" if result["skipped"] else "") + "."
        self.dialog.changed = True
        QMessageBox.information(self.dialog, "Import From Calendar", self.dialog.message)
        self.dialog.accept()
