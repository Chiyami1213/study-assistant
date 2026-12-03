"""The Note Reader (native): up to three windows side by side, each reading a Library file. A Notes window shows one of the course's HTML notes with a tab for each part it has (notes, mind map, equation sheet,
assumptions, quiz, errata); a Reference window shows any file of the Library: a PDF in the native reader, an HTML page in a web view. What is open is remembered (the same saved state as the classic reader).
A slide number in a note and a click on an equation open the source (the lecture slides, the lecture notes or the textbook) in a Reference window (`library/sourcelinks.py`).
Not native yet: the errata marks on a PDF, full screen, and dragging a window out."""
import json
import re
import urllib.parse

from PySide6.QtCore import QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QCursor
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLabel, QMenu, QPushButton, QSplitter, QStackedWidget, QTabBar, QToolButton, QToolTip, QVBoxLayout, QWidget)

from core import crud, settings
from core.database import data_path
from library import naming
from qtui import notehtml
from qtui.pages.pdf_page import PdfPage
from study import outline
from study import labstate as LS

BASE = QUrl("https://localhost/")
KIND_ORDER = ["Textbook", "Lecture Notes", "Notes", "Homework", "Homework Solution", "Exam", "Graded Homework", "Practice Exam", "Exam Solution", "Graded Exam", "Exam Preparation", "Exam Reflection"]


class NoteView(QWebEngineView):
    """A web view that reports the highlights of a guide (Qt WebChannel)."""

    def __init__(self):
        super().__init__()
        self.channel = QWebChannel(self)
        self.bridge = notehtml.HighlightBridge()
        self.channel.registerObject("bridge", self.bridge)
        self.page().setWebChannel(self.channel)


def _course_name(courses, i):
    return (crud.show_code(courses[i]["code"]) or courses[i]["name"]) if i in courses else "No Course"


class ReaderWindow(QFrame):
    """One window of the reader. `kind` is 'notes' or 'reference'; `changed` is emitted when it should be remembered."""
    changed = Signal()
    close_requested = Signal(str)
    open_requested = Signal(int, int, object)     # a note asked for a page of a file of the Library: book id, page, the box to draw on it (a mark of the PDF reader) or None

    def __init__(self, win, closable):
        super().__init__()
        self.win = win
        self.setObjectName("card")
        self.book = None
        self.parts = []
        self.text = ""
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(6)
        bar = QHBoxLayout()
        self.course = QComboBox()
        self.kind = QComboBox()
        self.file = QComboBox()
        self.file.setMinimumWidth(90)
        self.file.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)     # only the file box (long titles) shrinks with the window, so a window can be made narrow
        self.file.setMinimumContentsLength(6)
        for box in (self.course, self.kind):                  # the course (its code) and the kind hold short text: as wide as their longest item, never cut
            box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.kind.setVisible(win["type"] == "reference")
        for w in (self.course, self.kind):
            bar.addWidget(w)
        bar.addWidget(self.file, 1)
        close = QToolButton()
        close.setText("✕")
        close.setToolTip("close this window")
        close.setVisible(closable)
        close.clicked.connect(lambda: self.close_requested.emit(win["id"]))
        bar.addWidget(close)
        lay.addLayout(bar)
        self.tabs = QTabBar()
        self.tabs.setExpanding(False)
        self.tabs.setVisible(win["type"] == "notes")
        self.tabs.currentChanged.connect(self._tab)
        lay.addWidget(self.tabs)
        self.stack = QStackedWidget()
        self.web = NoteView()
        self.web.bridge.message.connect(self._message)
        self.pdf = PdfPage(has_back=False, margins=(0, 0, 0, 0))
        self.pdf.page_changed.connect(self._remember_page)
        self.empty = QLabel()
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setWordWrap(True)
        for w in (self.web, self.pdf, self.empty):
            self.stack.addWidget(w)
        lay.addWidget(self.stack, 1)
        self._loading = True
        self._fill_courses()
        self.course.currentIndexChanged.connect(self._course_changed)
        self.kind.currentIndexChanged.connect(self._kind_changed)
        self.file.currentIndexChanged.connect(self._file_changed)
        self._loading = False
        self._file_changed()

    # ---------------------------------------------------------------- the pickers
    def _courses(self):
        return {c["id"]: c for s in crud.STATUSES for c in crud.courses_by_status(s)}

    def _books(self):
        return crud.list_books()

    def _fill_courses(self):
        courses = {c["id"]: c for c in crud.list_courses(section=None)}
        self.courses_by_id = courses
        order = {c["id"]: n for n, c in enumerate(c for s in crud.STATUSES for c in crud.courses_by_status(s))}
        if self.win["type"] == "notes":
            books = self._books()
            ids = [i for i in order if LS._course_notes(i, books)]
        else:
            own = lambda b: next((i for i in b["course_ids"] if i in courses), 0)
            ids = sorted({own(b) for b in self._books()}, key=lambda i: (order.get(i, 999), i))
        self.course.blockSignals(True)
        self.course.clear()
        for i in ids:
            self.course.addItem(_course_name(courses, i), i)
        want = None
        lab = settings.get_lab()
        if self.win["type"] == "notes":
            want = lab.get("course")
        elif self.win.get("book"):
            b = crud.get_book(self.win["book"])
            if b:
                want = next((i for i in b["course_ids"] if i in courses), 0)
        if self.course.findData(want) >= 0:
            self.course.setCurrentIndex(self.course.findData(want))
        self.course.blockSignals(False)
        self._fill_kinds()

    def _fill_kinds(self):
        if self.win["type"] != "reference":
            self._fill_files()
            return
        cid = self.course.currentData()
        own = lambda b: next((i for i in b["course_ids"] if i in self.courses_by_id), 0)
        in_course = [b for b in self._books() if own(b) == cid]
        kinds = [k for k in KIND_ORDER if any(b["kind"] == k for b in in_course)] + sorted({b["kind"] for b in in_course} - set(KIND_ORDER))
        self.kind.blockSignals(True)
        self.kind.clear()
        self.kind.addItems(kinds)
        cur = crud.get_book(self.win.get("book")) if self.win.get("book") else None
        if cur and cur["kind"] in kinds:
            self.kind.setCurrentText(cur["kind"])
        self.kind.blockSignals(False)
        self._fill_files()

    def _fill_files(self):
        cid = self.course.currentData()
        self.file.blockSignals(True)
        self.file.clear()
        if self.win["type"] == "notes":
            files = LS._course_notes(cid)
            label = naming.note_name
        else:
            own = lambda b: next((i for i in b["course_ids"] if i in self.courses_by_id), 0)
            lec = lambda b: (tuple(int(n) for n in re.findall(r"\d+", b.get("lecture") or "")), b["title"].lower())
            files = sorted((b for b in self._books() if own(b) == cid and b["kind"] == self.kind.currentText()), key=lec)
            label = lambda b: (("HW " if b["kind"] == "Homework" else "Lec ") + b["lecture"] + " · " if b.get("lecture") else "") + b["title"]
        for b in files:
            self.file.addItem(label(b), b["id"])
        want = self.win.get("book") if self.win["type"] == "reference" else settings.get_lab().get("notes", {}).get(str(cid))
        if self.file.findData(want) >= 0:
            self.file.setCurrentIndex(self.file.findData(want))
        self.file.blockSignals(False)

    def _course_changed(self, *_):
        if self._loading:
            return
        self._fill_kinds()
        self._file_changed()

    def _kind_changed(self, *_):
        if self._loading:
            return
        self._fill_files()
        self._file_changed()

    # ---------------------------------------------------------------- what the page of a note asks for
    def _message(self, text):
        """A slide number ("slide:<note>:<lecture>:<page>") or an equation ("eq:<json>") was clicked in the note: its source is shown."""
        from library import sourcelinks
        kind, _, rest = text.partition(":")
        mark = None
        try:
            if kind == "slide":
                found, miss = sourcelinks.slide_target(text), "these slides are not in the library."
            elif kind == "eq":
                payload = json.loads(urllib.parse.unquote(rest))
                miss = "this source is not in the library, or it names no page." if payload.get("chip") else "no source page is listed for this equation."
                if payload.get("chip"):
                    found = sourcelinks.equation_target(payload)
                else:                                                            # Shift + click on an equation: its page, and where the equation is on it
                    place = sourcelinks.equation_place(payload)
                    found = (place["book"], place["page"]) if place else None
                    if place and place["rect"]:
                        mark = {"n": 1, "label": "Equation " + str(payload.get("eq") or "").strip(), "page": place["page"] - 1, "size": place["size"], "rect": place["rect"],
                                "active": True, "chip": True, "color": "#e0a100"}
                    elif place:
                        QToolTip.showText(QCursor.pos(), "this is its page; the equation could not be found in the text of the page (a picture, handwriting or a scan).", self)
            else:
                return
        except Exception:                                                        # a damaged pdf or an odd source line: nothing opens, the click is not an error
            QToolTip.showText(QCursor.pos(), "this source could not be opened.", self)
            return
        if not found:
            QToolTip.showText(QCursor.pos(), miss, self)
            return
        self.open_requested.emit(found[0]["id"], found[1], mark)

    def show_reference(self, book, page, mark=None):
        """This window shows page `page` of the file `book` (a Library PDF), with `mark` (a box of the PDF reader: an equation found on the page) drawn on it."""
        if self.win["type"] != "reference":
            self.win["type"] = "reference"
            self.kind.setVisible(True)
            self.tabs.setVisible(False)
        pages = settings.get_lab().get("pages", {})
        LS._remember(pages={**pages, str(book["id"]): page})
        if self.book and self.book["id"] == book["id"] and self.stack.currentWidget() is self.pdf:
            self.pdf.go(page)
            self.pdf.set_marks([mark] if mark else [], show=bool(mark))
            return
        self.win["book"] = book["id"]
        self._loading = True
        self._fill_courses()
        self._loading = False
        self._file_changed()
        if mark and self.stack.currentWidget() is self.pdf:
            self.pdf.set_marks([mark], show=False)
            QTimer.singleShot(250, lambda: self.pdf.set_marks([mark]))          # once the pages are laid out: scroll to the box
        self.changed.emit()

    # ---------------------------------------------------------------- showing a file
    def _file_changed(self, *_):
        if self._loading:
            return
        bid = self.file.currentData()
        book = crud.get_book(bid) if bid else None
        self.book = book
        if not book:
            self.tabs.blockSignals(True)
            while self.tabs.count():
                self.tabs.removeTab(0)
            self.tabs.blockSignals(False)
            self.empty.setText("This course has no HTML notes yet. Add a note to the Library (type Notes) and it can be read here." if self.win["type"] == "notes" else "Add a file in the Library to read it here.")
            self.stack.setCurrentWidget(self.empty)
            return
        path = data_path(book["pdf_path"])
        if not path.exists():
            self.empty.setText("The stored file is missing.")
            self.stack.setCurrentWidget(self.empty)
            return
        if self.win["type"] == "notes":
            LS._remember(course=self.course.currentData(), notes={**settings.get_lab().get("notes", {}), str(self.course.currentData()): book["id"]})
        else:
            self.win["book"] = book["id"]
            self.changed.emit()
        if book["pdf_path"].lower().endswith((".html", ".htm")):
            self.text = path.read_text(encoding="utf-8", errors="replace")
            if self.win["type"] == "notes":
                self.parts = outline.parts(self.text)
                last = settings.get_lab().get("tabs", {}).get(str(book["id"]))
                self.tabs.blockSignals(True)
                while self.tabs.count():
                    self.tabs.removeTab(0)
                for p in self.parts:
                    self.tabs.addTab(p["label"])
                labels = [p["label"] for p in self.parts]
                self.tabs.setCurrentIndex(labels.index(last) if last in labels else 0)
                self.tabs.blockSignals(False)
                self._show_part()
            else:
                self.web.setHtml(notehtml.note_html(book, self.text), BASE)
                self.stack.setCurrentWidget(self.web)
        else:
            page = settings.get_lab().get("pages", {}).get(str(book["id"]), 1)
            self.pdf.open(book, page)
            self.stack.setCurrentWidget(self.pdf)

    def _show_part(self):
        i = self.tabs.currentIndex()
        if self.book is None or not (0 <= i < len(self.parts)):
            return
        part = self.parts[i]
        self.web.setHtml(notehtml.note_html(self.book, self.text, part["section"]), BASE)
        self.stack.setCurrentWidget(self.web)

    def _tab(self, i):
        if self.book is None or not (0 <= i < len(self.parts)):
            return
        lab = settings.get_lab()
        LS._remember(tabs={**lab.get("tabs", {}), str(self.book["id"]): self.parts[i]["label"]})
        self._show_part()

    def _remember_page(self, page):
        if self.book is None:
            return
        pages = settings.get_lab().get("pages", {})
        if pages.get(str(self.book["id"])) != page:
            LS._remember(pages={**pages, str(self.book["id"]): page})


class NoteReaderPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 12)
        top = QHBoxLayout()
        title = QLabel("Note Reader")
        title.setObjectName("h1")
        top.addWidget(title)
        top.addStretch(1)
        self.add = QToolButton()
        self.add.setText("+ Add Window")
        self.add.setPopupMode(QToolButton.InstantPopup)
        self.add.setStyleSheet("QToolButton { border: 1px solid rgba(128,128,128,0.5); border-radius: 8px; padding: 7px 16px; } QToolButton::menu-indicator { image: none; }")
        menu = QMenu(self.add)
        menu.addAction("Reference Window (Any File)", lambda: self._add("reference"))
        menu.addAction("Notes Window (a Course's Notes)", lambda: self._add("notes"))
        self.add.setMenu(menu)
        top.addWidget(self.add)
        root.addLayout(top)
        self.split = QSplitter(Qt.Horizontal)
        self.split.setChildrenCollapsible(False)
        self.split.splitterMoved.connect(self._moved)
        root.addWidget(self.split, 1)
        self.windows = []
        self.reload()

    def reload(self):
        """Opens the windows that were left open."""
        for w in self.windows:
            w.hide()
            w.setParent(None)
            w.deleteLater()
        self.windows = []
        wins = LS._windows()
        for win in wins[:LS.MAX_WINDOWS]:
            self._build(dict(win), len(wins) > 1)
        self._sizes()
        self.add.setEnabled(len(self.windows) < LS.MAX_WINDOWS)

    def _build(self, win, closable):
        w = ReaderWindow(win, closable)
        w.changed.connect(self._save)
        w.close_requested.connect(self._close)
        w.open_requested.connect(self._open_pdf)
        self.split.addWidget(w)
        self.windows.append(w)

    def _sizes(self):
        weights = LS._weights([w.win for w in self.windows])
        total = sum(weights) or 1
        width = max(self.split.width(), 1200)
        self.split.setSizes([int(width * x / total) for x in weights])

    def _moved(self, *_):
        sizes = self.split.sizes()
        total = sum(sizes) or 1
        lab = settings.get_lab()
        LS._remember(widths={**lab.get("widths", {}), **{w.win["id"]: round(s * len(sizes) / total, 3) for w, s in zip(self.windows, sizes)}})

    def _save(self):
        LS._save_windows([w.win for w in self.windows])

    def _add(self, kind):
        if len(self.windows) >= LS.MAX_WINDOWS:
            return
        ids = {w.win["id"] for w in self.windows}
        n = 1
        while f"{kind[0]}{n}" in ids:
            n += 1
        self._build({"id": f"{kind[0]}{n}", "type": kind, **({"book": None} if kind == "reference" else {})}, True)
        self._save()
        self._sizes()
        self.add.setEnabled(len(self.windows) < LS.MAX_WINDOWS)

    def _open_pdf(self, book_id, page, mark=None):
        """Shows a page of a PDF: in the window that has the file open; else in a new Reference window at the right; with three windows already, in the first Reference window. `mark`: a box to draw on the page."""
        book = crud.get_book(book_id)
        if not book:
            return
        for w in self.windows:
            if w.win["type"] == "reference" and w.win.get("book") == book_id:
                w.show_reference(book, page, mark)
                return
        if len(self.windows) < LS.MAX_WINDOWS:
            self._add("reference")
            target = self.windows[-1]
        else:
            target = next((w for w in self.windows if w.win["type"] == "reference"), self.windows[-1])
        target.show_reference(book, page, mark)
        self._save()

    def _close(self, wid):
        if len(self.windows) <= 1:
            return
        for w in list(self.windows):
            if w.win["id"] == wid:
                self.windows.remove(w)
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self._save()
        self._sizes()
        self.add.setEnabled(True)
