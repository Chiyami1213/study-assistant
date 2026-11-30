"""The viewer of a Library file (native): a PDF in the reader, an HTML page (the interactive notes, a preparation or reflection page) in a web view, and the pairs of the course side by side:
a homework or exam beside its helper (written outside the app, or the automatic one), a graded paper beside its grade explanation. A click on a problem or a comment in the page on the right marks the
place on the paper on the left; a link in it opens the notes at that section or another page of the course. The same behavior as the classic Library viewer."""
import re

from PySide6.QtCore import QUrl, Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSplitter, QVBoxLayout, QWidget

from core import crud
from core.database import data_path
from library import viewerdata as vd
from qtui import notehtml, panelhtml
from qtui.pages.notereader_page import NoteView
from qtui.pages.pdf_page import PdfPage
from study import gradereport

BASE = QUrl("https://localhost/")


class ViewerPage(QWidget):
    back_requested = Signal()
    open_requested = Signal(int, object, object)          # a Library file, a page of it, a section of it (any may be None)

    def __init__(self, colors):
        super().__init__()
        self.setObjectName("page")
        self.colors = colors
        self.book = None
        self.mode = "paper"
        self.panel_book = None
        self.sel = None
        self.open_flags = set()
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 16, 24, 8)
        root.setSpacing(6)
        bar = QHBoxLayout()
        back = QPushButton("‹ Back")
        back.clicked.connect(self.back_requested.emit)
        bar.addWidget(back)
        self.title = QLabel()
        self.title.setStyleSheet("font-size: 20px; font-weight: 700; background: transparent;")
        bar.addWidget(self.title, 1)
        root.addLayout(bar)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.hide()
        root.addWidget(self.message)
        self.split = QSplitter(Qt.Horizontal)
        self.split.setChildrenCollapsible(False)
        self.pdf = PdfPage(has_back=False, margins=(0, 0, 0, 0))
        self.pdf.title.hide()
        self.split.addWidget(self.pdf)
        right = QWidget()
        right.setObjectName("page")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(8, 0, 0, 0)
        rl.setSpacing(4)
        self.head = QWidget()
        hl = QHBoxLayout(self.head)
        hl.setContentsMargins(0, 0, 0, 0)
        self.head_buttons = QHBoxLayout()
        hl.addLayout(self.head_buttons)
        self.total = QLabel()
        self.total.setStyleSheet("font-size: 20px; font-weight: 700; background: transparent;")
        hl.addWidget(self.total)
        hl.addStretch(1)
        rl.addWidget(self.head)
        self.web = NoteView()
        self.web.bridge.message.connect(self.on_message)
        rl.addWidget(self.web, 1)
        self.split.addWidget(right)
        self.split.setStretchFactor(0, 1)
        self.split.setStretchFactor(1, 1)
        root.addWidget(self.split, 1)

    def set_colors(self, colors):
        self.colors = colors

    # ---------------------------------------------------------------- showing a file
    def show_book(self, book, page=None, goto=None, alone=False):
        """`alone`: a paper is shown without its helper or grade explanation beside it."""
        self.book, self.sel, self.panel_book, self.open_flags = book, None, None, set()
        self.title.setText(book["title"])
        self.message.hide()
        self.head.hide()
        path = data_path(book["pdf_path"])
        if not path.exists():
            self._only_message("The stored file is missing.")
            return
        if path.suffix.lower() in (".html", ".htm"):
            self.mode = "html"
            self.pdf.hide()
            self.split.widget(1).show()
            self.web.setHtml(notehtml.viewer_html(book, path.read_text(encoding="utf-8", errors="replace"), goto=goto, links=True, resume=None if goto else "library"), BASE)
            return
        kind = book["kind"]
        helper = grade = None
        if alone:
            self.mode = "paper"
        elif kind in ("Homework", "Exam", "Practice Exam") and book["course_ids"]:
            helper = vd.sibling(book, ("Homework Helper",) if kind == "Homework" else ("Exam Helper",))
            self.mode = "helper_written" if helper else "helper_auto"
        elif kind in ("Graded Homework", "Graded Exam"):
            grade = vd.sibling(book, ("Grade Explanation",) if kind == "Graded Homework" else ("Exam Grade Explanation",))
            if gradereport.load(book["id"]) is None:                         # a Gradescope graded copy carries its own report: read it once
                try:
                    gradereport.read_into(book["id"], path)
                except Exception:
                    pass
            self.mode = "grade_written" if grade else "grade_auto"
        else:
            self.mode = "paper"
        self.pdf.show()
        self.pdf.open(book, page or 1)
        side = self.mode != "paper"
        self.split.widget(1).setVisible(side)
        if self.mode == "helper_written":
            self.panel_book = helper
            self._load_written(helper, marks=True)
        elif self.mode == "helper_auto":
            self._load_panel(panelhtml.helper_body(book))
        elif self.mode == "grade_written":
            self.panel_book = grade
            self._grade_header()
            data = gradereport.load(book["id"])
            self._load_written(grade, marks=bool(data and data.get("total")))
        elif self.mode == "grade_auto":
            self._load_panel(panelhtml.grade_body(book, self.open_flags))
        if side:
            total = self.split.width() or 1000
            self.split.setSizes([total // 2, total // 2])

    def _only_message(self, text):
        self.pdf.hide()
        self.split.widget(1).hide()
        self.message.setText(text)
        self.message.show()

    def _load_written(self, doc, marks):
        path = data_path(doc["pdf_path"])
        if not path.exists():
            self.web.setHtml(panelhtml.wrap("<div class='cap'>The stored file is missing.</div>", self.colors), BASE)
            return
        self.web.setHtml(notehtml.viewer_html(doc, path.read_text(encoding="utf-8", errors="replace"), links=True, marks=marks, resume=f"doc{doc['id']}"), BASE)

    def _load_panel(self, body):
        self.web.setHtml(panelhtml.wrap(body, self.colors), BASE)

    def _grade_header(self):
        """Above a written grade explanation: the links to the problem file and the solution, and the grade."""
        while self.head_buttons.count():
            w = self.head_buttons.takeAt(0).widget()
            if w:
                w.deleteLater()
        problem, solution = (vd.sibling(self.book, k) for k in (("Exam",) if self.book["kind"] == "Graded Exam" else ("Homework",), ("Exam Solution",) if self.book["kind"] == "Graded Exam" else ("Homework Solution",)))
        for label, target in (("Open Exam" if self.book["kind"] == "Graded Exam" else "Open Homework", problem), ("Open Solution", solution)):
            if target:
                b = QPushButton(label)
                b.clicked.connect(lambda _=False, t=target: self.open_requested.emit(t["id"], 1, None))
                self.head_buttons.addWidget(b)
        _links, total = panelhtml.grade_header(self.book)
        self.total.setText(total or "Not graded yet.")
        self.head.show()

    # ---------------------------------------------------------------- what a click in the page on the right means
    def on_message(self, text):
        action, _, rest = text.split("|")[0].partition(":")
        book = self.book
        if book is None:
            return
        if action == "note":                                                  # a link of a written page: "note:<lecture>:<section>"
            lecture, _, anchor = rest.partition(":")
            note = vd.lecture_note(book, lecture) if lecture else None
            if note:
                self.open_requested.emit(note["id"], None, None if anchor in ("", "top") else anchor)
        elif action == "doc":                                                 # another page of the course, by its name
            target = vd.doc_target(book, rest)
            if target:
                self.open_requested.emit(target["id"], 1, None)
        elif action == "open":
            note_id, _, section = rest.partition(":")
            self.open_requested.emit(int(note_id), None, section or None)
        elif action == "file":
            file_id, _, page = rest.partition(":")
            self.open_requested.emit(int(file_id), int(page) if page.isdigit() and int(page) else 1, None)
        elif action == "page" and rest.isdigit():
            self.pdf.go(int(rest))
        elif action == "toggle":
            self.open_flags ^= {rest}
            self._rerender_grade()
        elif action == "select":
            sel, _, page = rest.partition(":")
            self.select(sel, int(page) if page.isdigit() and int(page) else None)
        elif action == "mark" and re.fullmatch(r"[pc]\d+[a-z]?", rest):      # a problem, a part or a comment of the written page
            self._mark(rest)

    def _mark(self, rest):
        book = self.book
        if book["kind"] in ("Graded Homework", "Graded Exam"):
            data = gradereport.load(book["id"]) or {}
            if rest[0] == "c":
                page = next((c.get("page") for c in data.get("comments") or [] if c["id"] == int(rest[1:])), None)
                if not any(c["id"] == int(rest[1:]) for c in data.get("comments") or []):
                    return
            else:
                page = next((x.get("page") for x in data.get("problems") or [] if x["n"] == int(rest[1:])), None)
            self.select(rest, page)
        elif rest[0] == "p":                                                  # a problem or a part of a written helper
            found = vd.problem_info(book).get(re.match(r"p(\d+)", rest).group(1))
            part = next((q for q in (found or {}).get("parts") or [] if q["id"] == rest[-1]), None) if rest[-1].isalpha() else None
            self.select(rest, (part or found)["page"] if found else None)

    def select(self, sel, page):
        """Marks a problem, a part or a comment on the paper and shows its page."""
        book = self.book
        self.sel = sel
        path = data_path(book["pdf_path"])
        if book["kind"] in ("Graded Homework", "Graded Exam"):
            marks = vd.grade_marks(book, path, sel)
        else:
            marks = vd.problem_marks(book, path, sel)
        if page:
            self.pdf.go(page)
        self.pdf.set_marks(marks, show=not page)

    def _rerender_grade(self):
        """A corrected answer was opened or closed: the panel is drawn again where it was scrolled to."""
        self.web.page().runJavaScript("window.scrollY", self._redraw_at)

    def _redraw_at(self, y):
        self._load_panel(panelhtml.grade_body(self.book, self.open_flags))
        self.web.loadFinished.connect(lambda _ok, y=y or 0: self.web.page().runJavaScript(f"window.scrollTo(0, {int(y)})"), Qt.SingleShotConnection)
