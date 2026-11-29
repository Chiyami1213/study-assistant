"""Two windows of the Library: Tidy Up (files that are in the Library twice, titles that can be written in the Library's own form) and Prompt for AI (the prompt a student pastes into their own AI chat so it writes a
study guide, a helper or a grade page in the format this app reads). The logic is `library.library_tidy` and `study.promptgen`."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase, QGuiApplication
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QTableWidget, QTableWidgetItem, QTabWidget,
                               QVBoxLayout, QHeaderView, QWidget)

from core import crud
from library import library_tidy as T
from study import promptgen as P


def _table(headers, rows, checks, editable=()):
    """A table of rows (lists of text); column 0 is a check box (`checks` says which are ticked); the columns in `editable` can be typed in."""
    t = QTableWidget(len(rows), len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().hide()
    t.setSelectionMode(QTableWidget.NoSelection)
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            item = QTableWidgetItem("" if c == 0 else str(text))
            flags = Qt.ItemIsEnabled
            if c == 0:
                flags |= Qt.ItemIsUserCheckable
                item.setCheckState(Qt.Checked if checks[r] else Qt.Unchecked)
            elif c in editable:
                flags |= Qt.ItemIsEditable | Qt.ItemIsSelectable
            item.setFlags(flags)
            t.setItem(r, c, item)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
    t.horizontalHeader().setStretchLastSection(True)
    t.resizeColumnsToContents()
    return t


class TidyDialog(QDialog):
    """Duplicates (the same content twice) and titles. Nothing changes until a button is pressed; the database is copied to Backups first."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Tidy Up the Library")
        self.resize(900, 600)
        self.done_text = ""
        lay = QVBoxLayout(self)
        self.tabs = QTabWidget()
        lay.addWidget(self.tabs)
        self.msg = QLabel()
        self.msg.setWordWrap(True)
        lay.addWidget(self.msg)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        lay.addWidget(close, 0, Qt.AlignRight)
        self.fill()

    def fill(self):
        self.tabs.clear()
        self.groups = T.find_duplicates()
        self.changes = T.suggest_renames()
        self.tabs.addTab(self._duplicates(), f"Duplicates ({sum(len(g) - 1 for g in self.groups)})")
        self.tabs.addTab(self._titles(), f"Titles ({len(self.changes)})")

    def _duplicates(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        if not self.groups:
            lay.addWidget(QLabel("No file is in the Library twice."))
            lay.addStretch(1)
            return page
        cap = QLabel("Files with exactly the same content. Unchecked files stay; a checked one is removed, and the book that stays takes over its courses. The database is copied to Backups first.")
        cap.setWordWrap(True)
        lay.addWidget(cap)
        courses = {c["id"]: crud.label(c) for c in crud.list_courses(section=None)}
        rows, checks = [], []
        for g, grp in enumerate(self.groups):
            for i, b in enumerate(grp):
                rows.append(["", b["title"], b["kind"], ", ".join(courses.get(c, "") for c in b["course_ids"]), (b.get("added_at") or "")[:10], g + 1])
                checks.append(i > 0)
        self.dup_table = _table(["Remove", "Title", "Type", "Courses", "Added", "Group"], rows, checks)
        lay.addWidget(self.dup_table, 1)
        self.dup_btn = QPushButton()
        self.dup_btn.setObjectName("primary")
        self.dup_btn.clicked.connect(self._remove_duplicates)
        self.dup_table.itemChanged.connect(lambda _i: self._dup_count())
        lay.addWidget(self.dup_btn, 0, Qt.AlignLeft)
        self._dup_count()
        return page

    def _chosen(self):
        chosen, k = [], 0
        for grp in self.groups:
            flags = [self.dup_table.item(k + j, 0).checkState() == Qt.Checked for j in range(len(grp))]
            k += len(grp)
            kept = [b for b, f in zip(grp, flags) if not f]
            gone = [b for b, f in zip(grp, flags) if f]
            if kept and gone:
                chosen.append(kept[:1] + gone)
        return chosen

    def _dup_count(self):
        n = sum(len(c) - 1 for c in self._chosen())
        self.dup_btn.setText(f"Remove {n} Duplicates")
        self.dup_btn.setEnabled(bool(n))

    def _remove_duplicates(self):
        n = T.remove_duplicates(self._chosen())
        self.msg.setText(f"Removed {n} duplicate{'s' if n != 1 else ''}.")
        self.fill()

    def _titles(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        if not self.changes:
            lay.addWidget(QLabel("Every title is already in the Library's form."))
            lay.addStretch(1)
            return page
        cap = QLabel("The Library's forms: HW 5, HW 5 Solution, Midterm 1 Practice, a note's topic with its lecture number apart. Change a title here or uncheck it to leave it as it is.")
        cap.setWordWrap(True)
        lay.addWidget(cap)
        rows = [["", c["kind"], c["old"], c["new"], c["new_lecture"]] for c in self.changes]
        self.title_table = _table(["Apply", "Type", "Now", "New", "Lecture / HW No."], rows, [True] * len(rows), editable=(3, 4))
        lay.addWidget(self.title_table, 1)
        self.ren_btn = QPushButton()
        self.ren_btn.setObjectName("primary")
        self.ren_btn.clicked.connect(self._rename)
        self.title_table.itemChanged.connect(lambda _i: self._ren_count())
        lay.addWidget(self.ren_btn, 0, Qt.AlignLeft)
        self._ren_count()
        return page

    def _todo(self):
        todo = []
        for r, c in enumerate(self.changes):
            if self.title_table.item(r, 0).checkState() == Qt.Checked:
                todo.append(dict(c, new=self.title_table.item(r, 3).text().strip() or c["new"], new_lecture=self.title_table.item(r, 4).text().strip()))
        return todo

    def _ren_count(self):
        n = len(self._todo())
        self.ren_btn.setText(f"Apply {n} Titles")
        self.ren_btn.setEnabled(bool(n))

    def _rename(self):
        todo = self._todo()
        T.backup("Before Rename")
        n = T.apply_renames(todo)
        self.msg.setText(f"Renamed {n} file{'s' if n != 1 else ''}.")
        self.fill()


class PromptDialog(QDialog):
    """Course, kind of page and assistant in, the prompt out: copy it or save it as a .md file."""

    def __init__(self, parent=None, default_course=None):
        super().__init__(parent)
        self.setWindowTitle("Prompt for AI")
        self.resize(860, 700)
        self.courses = {c["id"]: c for c in crud.list_courses(section=None)}
        lay = QVBoxLayout(self)
        if not self.courses:
            lay.addWidget(QLabel("Add a course first: the prompt carries the course number in the page names."))
            return
        cap = QLabel("Paste the prompt into a chat with your AI assistant together with your course files. The assistant writes the page in the format this app reads; "
                     "download the file it makes and import it with Library > Import.")
        cap.setWordWrap(True)
        lay.addWidget(cap)
        row = QHBoxLayout()
        self.assistant = QComboBox()
        self.assistant.addItems(list(P.ASSISTANTS))
        self.assistant.setToolTip("the assistant you will paste the prompt into; only the way the page is handed over differs")
        self.course = QComboBox()
        for cid, c in self.courses.items():
            self.course.addItem(crud.label(c), cid)
        if default_course in self.courses:
            self.course.setCurrentIndex(self.course.findData(default_course))
        self.kind = QComboBox()
        for k, v in P.KINDS.items():
            self.kind.addItem(v[0], k)
        self.number = QLineEdit("1")
        self.exam = QComboBox()
        self.exam.addItems(P.EXAMS)
        for label, w in (("AI Assistant", self.assistant), ("Course", self.course), ("Page", self.kind)):
            col = QVBoxLayout()
            col.addWidget(QLabel(label))
            col.addWidget(w)
            row.addLayout(col, 1)
        self.number_box = QVBoxLayout()
        self.number_label = QLabel()
        self.number_box.addWidget(self.number_label)
        self.number_box.addWidget(self.number)
        self.number_box.addWidget(self.exam)
        row.addLayout(self.number_box, 1)
        lay.addLayout(row)
        opts = QHBoxLayout()
        self.rules = QCheckBox("Include the style rules")
        self.rules.setChecked(True)
        self.rules.setToolTip("the rules for equations, units, layout and the quiz; switch off when Claude already has them in this chat")
        self.use_notes = QCheckBox("List my notes")
        self.use_notes.setToolTip("the notes of this course that are in the Library, so Claude can link to their sections")
        opts.addWidget(self.rules)
        opts.addWidget(self.use_notes)
        opts.addStretch(1)
        lay.addLayout(opts)
        self.fname = QLabel()
        self.fname.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.attach = QLabel()
        self.attach.setWordWrap(True)
        lay.addWidget(self.fname)
        lay.addWidget(self.attach)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        lay.addWidget(self.text, 1)
        bar = QHBoxLayout()
        copy, save = QPushButton("Copy the Prompt"), QPushButton("Download the Prompt")
        copy.setObjectName("primary")
        copy.clicked.connect(self._copy)
        save.setToolTip("the same text as a .md file")
        save.clicked.connect(self._save)
        self.count = QLabel()
        bar.addWidget(copy)
        bar.addWidget(save)
        bar.addWidget(self.count, 1)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        bar.addWidget(close)
        lay.addLayout(bar)
        for w in (self.assistant, self.course, self.kind, self.exam):
            w.currentIndexChanged.connect(self._build)
        self.number.textChanged.connect(self._build)
        self.rules.toggled.connect(self._build)
        self.use_notes.toggled.connect(self._build)
        self.kind.currentIndexChanged.connect(self._number_widgets)
        self.course.currentIndexChanged.connect(self._notes_available)
        self._notes_available()
        self._number_widgets()

    def _notes(self):
        cid = self.course.currentData()
        rows = [b for b in crud.list_books() if cid in b["course_ids"] and b["kind"] in ("Notes", "Lecture Notes")]

        def key(b):
            lec = (b.get("lecture") or "").strip()
            digits = "".join(ch for ch in lec.split("-")[0] if ch.isdigit())
            return (int(digits) if digits else 10 ** 6, b["title"].lower())
        return [{"lecture": (b.get("lecture") or "").strip(), "title": b["title"]} for b in sorted(rows, key=key)]

    def _notes_available(self):
        notes = self._notes()
        self.use_notes.setEnabled(bool(notes))
        self.use_notes.setChecked(bool(notes))
        self._build()

    def _number_widgets(self):
        kind = P.KINDS[self.kind.currentData()][1]
        self.number_label.setText("Exam" if kind == "exam" else P.NUMBER_LABEL[kind])
        self.exam.setVisible(kind == "exam")
        self.number.setVisible(kind != "exam")
        self.number.setPlaceholderText("3 or 3-4" if kind == "chapter" else "4")
        self._build()

    def _build(self, *_):
        kind = self.kind.currentData()
        number_kind = P.KINDS[kind][1]
        number = self.exam.currentText() if number_kind == "exam" else (self.number.text().strip() or "1")
        course = self.courses[self.course.currentData()]
        cid = course["id"]
        notes = self._notes() if self.use_notes.isChecked() else []
        textbooks = [b["title"] for b in crud.list_books() if cid in b["course_ids"] and b["kind"] == "Textbook"]
        assistant = self.assistant.currentText()
        self.prompt = P.build_prompt(kind, course, number, notes=notes, textbooks=textbooks, include_rules=self.rules.isChecked(), assistant=assistant)
        self.name = P.file_name(kind, course, number)
        self.fname.setText(f"<b>File name the page must have:</b> {self.name}.html")
        self.attach.setText(f"<b>{P.ASSISTANTS[assistant]['attach'].capitalize()} to the {assistant} chat:</b> " + "; ".join(P.ATTACH[kind]) + ".")
        self.text.setPlainText(self.prompt)
        self.count.setText(f"{len(self.prompt):,} characters")

    def _copy(self):
        QGuiApplication.clipboard().setText(self.prompt)
        self.count.setText(f"{len(self.prompt):,} characters · copied")

    def _save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Download the Prompt", f"{self.name} Prompt ({self.assistant.currentText()}).md", "Markdown (*.md)")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self.prompt)
            except OSError as e:
                QMessageBox.warning(self, "Prompt for AI", f"The file could not be saved: {e}")
