"""The windows of the Courses page that change what a course knows: add the syllabus (a PDF that is read), edit what was read from it, write the outline, merge courses, and the equation sheets of the exams.
The logic is the same as the classic page's (`library.syllabus`, `library.courseoutline`, `library.coursemerge`, `study.eqsheet`)."""
import re
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
                               QDialogButtonBox, QFrame, QPlainTextEdit, QPushButton, QScrollArea, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from core import crud, settings
from library import naming, syllabus


def _caption(text):
    lab = QLabel(text)
    lab.setObjectName("muted")
    lab.setWordWrap(True)
    return lab


def _table(headers, rows):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().hide()
    t.horizontalHeader().setStretchLastSection(True)
    for row in rows:
        _add_row(t, row)
    return t


def _add_row(table, values=()):
    r = table.rowCount()
    table.insertRow(r)
    for c in range(table.columnCount()):
        table.setItem(r, c, QTableWidgetItem(str(values[c]) if c < len(values) and values[c] is not None else ""))


def _cell(table, r, c):
    item = table.item(r, c)
    return item.text().strip() if item else ""


def _table_buttons(table, headers_row):
    bar = QHBoxLayout()
    add, remove = QPushButton("Add Row"), QPushButton("Remove Row")
    add.clicked.connect(lambda: _add_row(table, headers_row))
    remove.clicked.connect(lambda: [table.removeRow(r) for r in sorted({i.row() for i in table.selectedIndexes()}, reverse=True)])
    bar.addWidget(add)
    bar.addWidget(remove)
    bar.addStretch(1)
    return bar


# ------------------------------------------------------------------------------------------------------ syllabus
class SyllabusAddDialog(QDialog):
    """The syllabus pdf goes to the Library as this course's Syllabus and is read at once; everything read can be changed with Edit Syllabus."""

    def __init__(self, course, parent=None):
        super().__init__(parent)
        self.course, self.message = course, ""
        self.setWindowTitle("Add Syllabus")
        self.resize(620, 260)
        lay = QVBoxLayout(self)
        lay.addWidget(_caption("The file is added to the Library as the Syllabus of this course. It is read: what each part of the grade is worth, the letter-grade cutoffs and the instructor are kept here, "
                               "and the outline is built from its topic list. Nothing is final: Edit Syllabus changes any of it, and the Outline has its own editor."))
        row = QHBoxLayout()
        self.path = QLineEdit()
        self.path.setPlaceholderText("Choose the syllabus pdf")
        pick = QPushButton("Browse")
        pick.clicked.connect(self._pick)
        row.addWidget(self.path, 1)
        row.addWidget(pick)
        lay.addLayout(row)
        self.go = QPushButton("Add and Read")
        self.go.setObjectName("primary")
        self.go.setEnabled(False)
        self.go.clicked.connect(self._add)
        self.path.textChanged.connect(lambda t: self.go.setEnabled(Path(t.strip()).suffix.lower() == ".pdf" and Path(t.strip()).is_file()))
        lay.addWidget(self.go, 0, Qt.AlignLeft)
        lay.addStretch(1)

    def _pick(self):
        f, _ = QFileDialog.getOpenFileName(self, "Syllabus", str(Path.home()), "PDF files (*.pdf)")
        if f:
            self.path.setText(f)

    def _add(self):
        from library import importer as library_import
        p = Path(self.path.text().strip())
        try:
            _book, data = library_import.add_syllabus(self.course["id"], p.name, p.read_bytes(), self.course.get("part"))
        except Exception as e:
            QMessageBox.warning(self, "Add Syllabus", f"The syllabus could not be added: {e}")
            return
        rows = (data or {}).get("rows") or []
        self.message = (f"Syllabus added. {len(rows)} part{'s' if len(rows) != 1 else ''} of the grade found." if rows else
                        "Syllabus added. The grading could not be read from it: use Edit Syllabus to type it in.")
        self.accept()


class SyllabusEditDialog(QDialog):
    """What was read from the syllabus, as boxes and two small tables. Saving keeps it as the student's own."""

    def __init__(self, course, parent=None):
        super().__init__(parent)
        self.cid, self.part = course["id"], course.get("part")
        self.data = dict(syllabus.load(self.cid, self.part) or {})
        self.setWindowTitle("Edit Syllabus")
        self.resize(760, 780)
        lay = QVBoxLayout(self)
        form = QHBoxLayout()
        self.instructor, self.email = QLineEdit(self.data.get("instructor", "")), QLineEdit(self.data.get("email", ""))
        for label, w in (("Instructor", self.instructor), ("E-mail", self.email)):
            col = QVBoxLayout()
            col.addWidget(QLabel(label))
            col.addWidget(w)
            form.addLayout(col, 1)
        lay.addLayout(form)
        lay.addWidget(QLabel("<b>Parts of the Grade</b>"))
        lay.addWidget(_caption("Counts From says where your score so far comes from: Homework, Midterms, Final, Exams, or the title of one graded item (Midterm 1, Project). Leave it empty for anything else."))
        self.rows = _table(["Item", "Percent", "Counts From"], [[r.get("item", ""), r.get("percent"), r.get("kind") or ""] for r in self.data.get("rows") or []])
        lay.addWidget(self.rows, 1)
        lay.addLayout(_table_buttons(self.rows, ["", "", ""]))
        self.total = _caption("")
        lay.addWidget(self.total)
        self.rows.itemChanged.connect(lambda _i: self._total())
        lay.addWidget(QLabel("<b>Letter Grades</b>"))
        self.scale = _table(["Grade", "Score Needed"], [[r.get("grade", ""), r.get("rule", "")] for r in self.data.get("scale") or []])
        lay.addWidget(self.scale, 1)
        lay.addLayout(_table_buttons(self.scale, ["", ""]))
        lay.addWidget(QLabel("Curving"))
        self.curve = QPlainTextEdit(self.data.get("curve", ""))
        self.curve.setFixedHeight(56)
        lay.addWidget(self.curve)
        lay.addWidget(QLabel("Note"))
        self.note = QPlainTextEdit(self.data.get("note", ""))
        self.note.setFixedHeight(56)
        lay.addWidget(self.note)
        bar = QHBoxLayout()
        save, cancel = QPushButton("Save"), QPushButton("Cancel")
        save.setObjectName("primary")
        save.clicked.connect(self._save)
        cancel.clicked.connect(self.reject)
        bar.addWidget(save)
        bar.addWidget(cancel)
        bar.addStretch(1)
        lay.addLayout(bar)
        self._total()

    def _number(self, text):
        try:
            value = float(text)
        except ValueError:
            return None
        return int(value) if value == int(value) else value

    def _total(self):
        total = sum(v for v in (self._number(_cell(self.rows, r, 1)) for r in range(self.rows.rowCount())) if v is not None)
        self.total.setText(f"The parts add up to {total:g}%." + ("" if abs(total - 100) < 0.5 else " They usually add up to 100%."))

    def _save(self):
        d = self.data
        d["instructor"], d["email"], d["curve"], d["note"] = self.instructor.text().strip(), self.email.text().strip(), self.curve.toPlainText().strip(), self.note.toPlainText().strip()
        d["rows"] = []
        for r in range(self.rows.rowCount()):
            item, pct = _cell(self.rows, r, 0), self._number(_cell(self.rows, r, 1))
            if item and pct is not None:
                d["rows"].append({"item": item, "percent": pct, "kind": _cell(self.rows, r, 2) or None})
        d["scale"] = []
        for r in range(self.scale.rowCount()):
            grade, rule = _cell(self.scale, r, 0), _cell(self.scale, r, 1)
            low = re.search(r"\d+(?:\.\d+)?", rule)
            if grade and low:
                value = float(low.group())
                d["scale"].append({"grade": grade, "rule": rule, "min": int(value) if value == int(value) else value})
        d["scale"].sort(key=lambda s: -s["min"])
        d["manual"] = True
        syllabus.save(self.cid, d, self.part)
        self.accept()


# ------------------------------------------------------------------------------------------------------ outline
class OutlineDialog(QDialog):
    """The outline written the way the course is organized: lecture by lecture, chapter by chapter (a table: the number and the title), or free text with levels. Save keeps it as the student's own
    (it is no longer rebuilt); the one it replaces is copied to the outlines folder."""

    def __init__(self, course, parent=None):
        super().__init__(parent)
        from library import courseoutline as CO
        self.CO = CO
        self.cid, self.part = course["id"], course.get("part")
        self.current = crud.list_outline(self.cid, self.part)
        self.setWindowTitle("Edit Outline")
        self.resize(780, 700)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("How is this course organized?"))
        self.mode = QComboBox()
        self.mode.addItems(["Lectures", "Chapters", "Free Text"])
        self.mode.setCurrentText(CO.flat_kind(self.current) or ("Lectures" if not self.current else "Free Text"))
        lay.addWidget(self.mode)
        self.cap = _caption("")
        lay.addWidget(self.cap)
        self.warning = _caption("This outline has sub topics. A table keeps only the top level; use Free Text to keep all of it.")
        self.warning.setStyleSheet("color: #e0a030;")
        self.warning.hide()
        lay.addWidget(self.warning)
        self.text = QPlainTextEdit(CO.to_text(self.current))
        self.table = _table(["Number", "Title", "Hours (Optional)"], [[r.get("number"), r.get("title"), r.get("hours")] for r in CO.rows_from_items(self.current)])
        head = self.table.horizontalHeader()                                  # the number and hours as wide as their headers and text show in full, the title takes the rest
        head.setStretchLastSection(False)
        head.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        head.setSectionResizeMode(1, QHeaderView.Stretch)
        head.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table_bar = _table_buttons(self.table, ["", "", ""])
        self.table_bar_host = QWidget()
        self.table_bar_host.setLayout(self.table_bar)
        lay.addWidget(self.text, 1)
        lay.addWidget(self.table, 1)
        lay.addWidget(self.table_bar_host)
        self.paste_label = QLabel("Paste an Outline From Somewhere Else")
        self.paste = QPlainTextEdit()
        self.paste.setPlaceholderText("Paste a topic list: bullets, 1.1 numbering, I. A. 1. a. markers or Part 2 lines are all understood")
        self.paste.setFixedHeight(90)
        self.read = QPushButton("Read the Pasted Outline")
        self.read.setToolTip("puts it in the box above in the form the editor uses; nothing is saved until you press Save")
        self.read.clicked.connect(self._read_pasted)
        for w in (self.paste_label, self.paste, self.read):
            lay.addWidget(w)
        bar = QHBoxLayout()
        self.syl, self.titles, self.guides = CO.from_syllabus(self.cid, self.part), CO.from_titles(self.cid, self.part), CO.from_guides(self.cid, self.part)
        use_syl, use_titles, use_guides = QPushButton("Use Syllabus Topics"), QPushButton("Use Lecture Titles"), QPushButton("Use Study Guides")
        use_syl.setEnabled(bool(self.syl))
        use_titles.setEnabled(bool(self.titles))
        use_guides.setEnabled(bool(self.guides))
        use_guides.setToolTip("fills the box with the html study guides of the course (ch 1.1, lec 21 ... as their file names say); nothing is saved until you press save")
        use_guides.clicked.connect(lambda: self._fill(self.guides))
        use_syl.setToolTip("fills the box with the topics listed in the syllabus or the lec 0 slides; nothing is saved until you press save")
        use_titles.setToolTip("fills the box with the lecture or chapter titles in the library; nothing is saved until you press save")
        use_syl.clicked.connect(lambda: self._fill(self.syl))
        use_titles.clicked.connect(lambda: self._fill(self.titles))
        save, cancel = QPushButton("Save"), QPushButton("Cancel")
        save.setObjectName("primary")
        save.setToolTip("keeps this outline; the one it replaces is copied to the outlines folder")
        save.clicked.connect(self._save)
        cancel.clicked.connect(self.reject)
        for w in (use_syl, use_titles, use_guides, save, cancel):
            bar.addWidget(w)
        lay.addLayout(bar)
        self.mode.currentTextChanged.connect(self._mode)
        self._mode(self.mode.currentText(), first=True)

    def _mode(self, mode, first=False):
        free = mode == "Free Text"
        self.text.setVisible(free)
        self.paste_label.setVisible(free)
        self.paste.setVisible(free)
        self.read.setVisible(free)
        self.table.setVisible(not free)
        self.table_bar_host.setVisible(not free)
        word = "Lecture" if mode == "Lectures" else "Chapter"
        self.table.setHorizontalHeaderLabels([f"{word} Number", "Title", "Hours (Optional)"])
        if free:
            self.cap.setText("One point per line, indented two spaces for each level (topic, sub topic, point, detail). A line may start with its marker (I. A. 1. a. or Lec 3); markers left out are numbered for you. "
                             "Put [9 Hours] or a web address at the end of a line. Points keep the file they open.")
        else:
            self.cap.setText(f"One row for each {word.lower()}: type its number ({word.lower()} 3, or 4-5 when one covers two) and its title. Leave the number empty to number the rows in order. "
                             f"Hours are optional. A {word.lower()} that has notes in the Library opens them from the outline.")
        self.warning.setVisible(first and not free and bool(self.current) and not self.CO.flat_kind(self.current))

    def _fill(self, items):
        if self.mode.currentText() == "Free Text":
            self.text.setPlainText(self.CO.to_text(items))
        else:
            self.table.setRowCount(0)
            for r in self.CO.rows_from_items(items):
                _add_row(self.table, [r.get("number"), r.get("title"), r.get("hours")])

    def _read_pasted(self):
        text = self.CO.normalize_text(self.paste.toPlainText())
        if text:
            self.text.setPlainText(text)

    def _save(self):
        mode = self.mode.currentText()
        if mode == "Free Text":
            text = self.text.toPlainText()
        else:
            rows = [{"number": _cell(self.table, r, 0), "title": _cell(self.table, r, 1), "hours": _cell(self.table, r, 2)} for r in range(self.table.rowCount())]
            text = self.CO.rows_to_text(rows, "Ch" if mode == "Chapters" else "Lec")
        items = self.CO.from_text(text, self.current, self.cid, self.part)
        self.CO.save_previous(self.cid, self.part)
        crud.replace_outline(self.cid, items, self.part)
        settings.set_outline_state(self.cid, "manual", "", self.part)
        self.accept()


def auto_build(course):
    """Builds the outline from the syllabus topics, else the lecture titles; it then follows the Library again until it is edited. Returns the message to show, or None when it was built."""
    from library import courseoutline
    cid, part = course["id"], course.get("part")
    items, source = courseoutline.auto_items(cid, part)
    if not items:
        return "There is nothing to build from yet: add the lectures, or a syllabus with a topic list, to the Library."
    courseoutline.save_previous(cid, part)
    crud.replace_outline(cid, items, part)
    settings.set_outline_state(cid, source, courseoutline.signature(items), part)
    return None


# ------------------------------------------------------------------------------------------------------ merge
class MergeDialog(QDialog):
    """Make two or more courses one: choose them, the one that stays, and a tag for each part. Everything of the others moves to the one that stays (after a copy of the database)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        from library import coursemerge
        self.cm = coursemerge
        self.merged_into = None
        self.courses = {c["id"]: c for c in crud.list_courses(section=None)}
        self.setWindowTitle("Merge Courses")
        self.resize(680, 620)
        lay = QVBoxLayout(self)
        lay.addWidget(_caption("Choose the courses that are really one course (the same lectures, listed under two numbers). Each part keeps its own homework, exams, outline and syllabus, told apart by a tag such as (MA 266)."))
        lay.addWidget(QLabel("<b>Courses to Merge</b>"))
        self.pick = QListWidget()
        self.pick.setSelectionMode(QAbstractItemView.MultiSelection)
        for cid, c in self.courses.items():
            item = QListWidgetItem(crud.label(c))
            item.setData(Qt.UserRole, cid)
            self.pick.addItem(item)
        lay.addWidget(self.pick, 1)
        self.rest = QWidget()
        rl = QVBoxLayout(self.rest)
        rl.setContentsMargins(0, 0, 0, 0)
        self.keep = QComboBox()
        self.keep.setToolTip("the others are deleted after everything of theirs has moved to this one")
        rl.addWidget(QLabel("Course That Stays"))
        rl.addWidget(self.keep)
        rl.addWidget(QLabel("<b>Tag of Each Part</b>"))
        self.tag_form = QFormLayout()
        rl.addLayout(self.tag_form)
        self.tags = {}
        self.code = QLineEdit()
        rl.addWidget(QLabel("Number of the Merged Course"))
        rl.addWidget(self.code)
        self.preview = _caption("")
        rl.addWidget(self.preview)
        self.sure = QCheckBox("I understand the other courses are deleted after this")
        rl.addWidget(self.sure)
        self.go = QPushButton("Merge")
        self.go.setObjectName("primary")
        self.go.setEnabled(False)
        self.go.clicked.connect(self._merge)
        self.sure.toggled.connect(lambda v: self.go.setEnabled(v))
        rl.addWidget(self.go, 0, Qt.AlignLeft)
        lay.addWidget(self.rest)
        self.rest.hide()
        self.pick.itemSelectionChanged.connect(self._picked)
        self.keep.currentIndexChanged.connect(self._preview)

    def _ids(self):
        return [i.data(Qt.UserRole) for i in self.pick.selectedItems()]

    def _picked(self):
        ids = self._ids()
        self.rest.setVisible(len(ids) >= 2)
        if len(ids) < 2:
            return
        self.keep.blockSignals(True)
        self.keep.clear()
        for cid in ids:
            self.keep.addItem(crud.label(self.courses[cid]), cid)
        self.keep.blockSignals(False)
        while self.tag_form.rowCount():
            self.tag_form.removeRow(0)
        self.tags = {}
        for cid in ids:
            edit = QLineEdit(self.cm.default_tag(self.courses[cid]))
            self.tags[cid] = edit
            self.tag_form.addRow(crud.label(self.courses[cid]).split(":")[0], edit)
        self.code.setText(self.cm.merged_code([self.courses[c] for c in ids]))
        self._preview()

    def _preview(self, *_):
        ids = self._ids()
        keep = self.keep.currentData()
        if len(ids) < 2 or keep is None:
            return
        moved = self.cm.preview(keep, [c for c in ids if c != keep])
        self.preview.setText("Moves to the course that stays: " + ", ".join(f"{n} in {t.replace('_', ' ')}" for t, n in sorted(moved.items())) + "." if moved else "")

    def _merge(self):
        ids, keep = self._ids(), self.keep.currentData()
        try:
            result = self.cm.merge(keep, [c for c in ids if c != keep], {cid: e.text().strip() for cid, e in self.tags.items()}, code=self.code.text().strip())
        except ValueError as e:
            QMessageBox.warning(self, "Merge Courses", str(e))
            return
        self.merged_into = keep
        self.message = f"Merged {len(ids)} courses ({result['tagged']} titles tagged). A copy of the database is in Backups."
        self.accept()


# ------------------------------------------------------------------------------------------------------ equation sheets
class SheetNotesDialog(QDialog):
    """The notes of one exam's equation sheet: a tick box for each note with an equation sheet (All, None, Exam Scope), then Build Sheet."""

    def __init__(self, event, labels, books, chosen, parent=None):
        super().__init__(parent)
        from study import examprep
        self.setWindowTitle(f"{event['title']} Equation Sheet")
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"<b>Notes {event['title']} Covers</b>"))
        cap = _caption("Tick the notes whose equations go on the sheet." + (f" Its scope: {event['covers']}." if event.get("covers") else ""))
        cap.setWordWrap(True)
        lay.addWidget(cap)
        from qtui.widgets import CheckList
        self.list = CheckList(260)                                         # one line per note with its full name, scrolling
        for bid, name in labels.items():
            self.list.add(name, bid, bid in chosen, name.lower())
        lay.addWidget(self.list, 1)
        row = QHBoxLayout()
        scoped = {bid for bid, b in books.items() if examprep.in_exam(event.get("covers"), b.get("lecture"))}
        for text, tip, want in (("All", "ticks every note", lambda bid: True), ("None", "ticks no note", lambda bid: False),
                                ("Exam Scope", "ticks the notes the exam covers (set in edit exam)", lambda bid: bid in scoped)):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(lambda _=False, w=want: self.list.set_checked(w))
            if text == "Exam Scope" and not scoped:
                b.setEnabled(False)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        build = buttons.addButton("Build Sheet", QDialogButtonBox.AcceptRole)
        build.setObjectName("primary")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.resize(620, 440)

    def picked(self):
        return self.list.checked_data()


class EquationSheets(QWidget):
    """One equation sheet per exam: pick the notes the exam covers; their formula sheets are put together on one printable page (Exams tab)."""

    def __init__(self, course, exams, open_book):
        super().__init__()
        from study import eqsheet
        self.eq, self.course, self.exams, self.open_book = eqsheet, course, exams, open_book
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        title = QLabel("Equation Sheets")
        title.setObjectName("h2")
        lay.addWidget(title)
        cands = eqsheet.candidates(course["id"], course.get("part"))
        if not cands:
            lay.addWidget(_caption("No notes with a formula sheet yet. A sheet is built from the Formula Sheet section of the course notes."))
            return
        self.books = {b["id"]: b for b, _ in cands}
        self.labels = {b["id"]: naming.note_name(b) for b, _ in cands}
        lay.addWidget(_caption("Each exam's sheet puts together the equation sheets of the notes it covers, every equation in its box (key definition, key result, definition). "
                               "Choose Notes opens the list; the exam's scope (Edit Exam) is ticked to start with."))
        self.columns = [[], [], []]                                        # the buttons of the cards: Choose Notes, Build / Update Sheet, Open ... (one width each, so they line up)
        for e in exams:
            lay.addWidget(self._card(e))
        for col in self.columns:
            width = max((b.sizeHint().width() for b in col if isinstance(b, QPushButton)), default=0)
            for b in col:
                if isinstance(b, QPushButton):
                    b.setMinimumWidth(width + 28)                          # one width for the column, room for the icon the app gives a button; never a maximum (the text must never be cut)
                elif width:
                    b.setFixedWidth(width + 28)                            # the empty place of a missing Open button

    def chosen(self, e):
        """The notes of an exam's sheet: the ones chosen before, else the ones in the exam's scope (Edit Exam), else all."""
        from study import examprep
        state = self.eq.load(e["id"])
        if state.get("notes"):
            return [i for i in state["notes"] if i in self.labels]
        scoped = [i for i, b in self.books.items() if examprep.in_exam(e.get("covers"), b.get("lecture"))]
        return scoped or list(self.labels)

    def _card(self, e):
        state = self.eq.load(e["id"])
        chosen = self.chosen(e)
        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        head = QHBoxLayout()
        head.addWidget(QLabel(f"<b>{e['title']}</b>"), 1)
        pick = QPushButton("Choose Notes")
        pick.setToolTip("opens the list of notes with an equation sheet: tick the ones this exam covers, then build its sheet")
        pick.clicked.connect(lambda _=False, ev=e: self._choose(ev))
        if not self.columns[0]:
            pick.setProperty("tour", "eq_choose")                         # the tour points at the first exam's Choose Notes
        head.addWidget(pick)
        built = crud.get_book(state.get("book") or 0)
        go = QPushButton("Update Sheet" if built else "Build Sheet")
        go.clicked.connect(lambda _=False, ev=e: self._build(ev, self.chosen(ev)))
        head.addWidget(go)
        if built:
            opn = QPushButton(f"Open {built['title']}")
            opn.setToolTip("open the equation sheet")
            opn.clicked.connect(lambda _=False, b=built["id"]: self.open_book(b))
        else:
            opn = QWidget()                                                # no sheet yet: an empty place, so the other buttons stay in their columns
        head.addWidget(opn)
        for col, b in zip(self.columns, (pick, go, opn)):
            col.append(b)
        cl.addLayout(head)
        from study import examprep
        order = [{"lecture": b.get("lecture"), "word": naming.note_word(b), "title": naming.note_name(b)} for b in self.books.values()]     # the course's order: neighbours become a range
        names = [examprep.label(o) for o, i in zip(order, self.books) if i in set(chosen)]
        cap = _caption(f"{len(chosen)} of {len(self.labels)} notes: " + examprep.guide_ranges(names, order) if chosen else "No notes chosen.")
        cap.setWordWrap(True)
        cl.addWidget(cap)
        return card

    def _choose(self, e):
        dlg = SheetNotesDialog(e, self.labels, self.books, self.chosen(e), self.window())
        if dlg.exec():
            self._build(e, dlg.picked())

    def _build(self, e, ids):
        self.eq.make(self.course, e, ids)
        parent = self.parent()
        while parent is not None and not hasattr(parent, "refresh_current_tab"):
            parent = parent.parent()
        if parent is not None:
            parent.refresh_current_tab()
