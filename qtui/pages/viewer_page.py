"""The viewer of a Library file (native): a PDF in the reader, an HTML page (the interactive notes, a preparation or reflection page) in a web view, and the pairs of the course side by side:
a homework or exam beside its helper (written outside the app, or the automatic one), a graded paper beside its grade explanation. A click on a problem or a comment in the page on the right marks the
place on the paper on the left; a link in it opens the notes at that section or another page of the course. The same behavior as the classic Library viewer."""
import re
from pathlib import Path

from PySide6.QtCore import QMarginsF, QSizeF, QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices, QKeySequence, QPageLayout, QPageSize, QShortcut
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QMessageBox, QProgressBar, QProgressDialog, QPushButton, QSplitter, QVBoxLayout, QWidget

from core import crud, settings
from core.database import data_path
from library import pdfpages
from library import viewerdata as vd
from qtui import notehtml, panelhtml
from qtui.pages.notereader_page import NoteView
from qtui.pages.pdf_page import PdfPage
from study import gradereport

BASE = QUrl("https://localhost/")


class PdfLayoutDialog(QDialog):
    """Asks how the page is laid out on paper: upright, on its side, or on its side with two pages side by side. The choice is remembered."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Save as PDF")
        form = QFormLayout(self)
        self.box = QComboBox()
        self.box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        for key, label in pdfpages.LAYOUTS:
            self.box.addItem(label, key)
        self.box.setCurrentIndex(pdfpages.KEYS.index(settings.get_pdf_layout()))
        self.box.setToolTip("how the pages lie on the paper")
        form.addRow("Page Layout", self.box)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Continue")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def value(self):
        return self.box.currentData()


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
        self._progress = self._creep = None                                # the progress window of a PDF being written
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
        self.pdf_btn = QPushButton("Save as PDF")                           # an html page (an equation sheet, a guide): Qt's web view has no print window, so the page is written to a PDF
        self.pdf_btn.setToolTip("save this page as a pdf file to print or keep (ctrl+p)")
        self.pdf_btn.clicked.connect(self.save_pdf)
        self.pdf_btn.hide()
        bar.addWidget(self.pdf_btn)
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
        self.place_hint = QLabel()                                           # a paper with no grade report: what to do when the place of the picked problem is not known
        self.place_hint.setObjectName("muted")
        hl.addWidget(self.place_hint)
        self.place_btn = QPushButton("Set Place on Paper")
        self.place_btn.setToolTip("click a problem or a comment in the page on the right, scroll the paper to the page it is on, then press this: the app remembers the place")
        self.place_btn.clicked.connect(self._set_place)
        self.place_btn.hide()
        hl.addWidget(self.place_btn)
        rl.addWidget(self.head)
        self.web = NoteView()
        self.web.bridge.message.connect(self.on_message)
        self.web.page().printRequested.connect(self.save_pdf)               # the page's own Print button (window.print())
        self.web.page().pdfPrintingFinished.connect(self._pdf_done)
        QShortcut(QKeySequence.Print, self, self._ctrl_p, context=Qt.WidgetWithChildrenShortcut)
        rl.addWidget(self.web, 1)
        self.split.addWidget(right)
        self.split.setStretchFactor(0, 1)
        self.split.setStretchFactor(1, 1)
        root.addWidget(self.split, 1)

    def set_colors(self, colors):
        self.colors = colors

    # ---------------------------------------------------------------- an html page as a PDF
    def _ctrl_p(self):
        if self.mode == "html":
            self.save_pdf()

    def pdf_name(self):
        """The file name offered for the PDF: the page's title without the characters Windows does not allow."""
        name = re.sub(r'[\\/:*?"<>|]+', " ", (self.book or {}).get("title") or "Page").strip() or "Page"
        return re.sub(r"\s+", " ", name) + ".pdf"

    def save_pdf(self, *_):
        """Asks where to save, then writes the page as it is shown (its print style: white paper, black ink) to a PDF; the PDF can then be printed or kept.
        A progress window is shown while it is written."""
        if self.book is None or getattr(self, "_progress", None) is not None:      # one PDF at a time
            return
        kind = self.ask_layout()
        if kind is None:
            return
        start = Path.home() / "Documents" / self.pdf_name()
        path, _ = QFileDialog.getSaveFileName(self, "Save as PDF", str(start), "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        self._pdf_final = None
        if kind == "side":                                               # written on half sheets first (the text keeps its size), then two of them are put on each sheet
            layout = QPageLayout(QPageSize(QSizeF(*pdfpages.HALF_MM), QPageSize.Millimeter), QPageLayout.Portrait, QMarginsF(8, 8, 8, 8), QPageLayout.Millimeter)
            self._pdf_final, path = path, path + ".pages"
        else:
            layout = QPageLayout(QPageSize(QPageSize.Letter), QPageLayout.Landscape if kind == "landscape" else QPageLayout.Portrait,
                                 QMarginsF(10, 10, 10, 10), QPageLayout.Millimeter)
        self._start_progress(Path(self._pdf_final or path).name)
        if self.book.get("kind") == "Equation Sheet":
            from study import eqsheet
            css = eqsheet.PRINT_FIX.replace("'", "\\'")
            self.web.page().runJavaScript(f"(function(){{var s=document.createElement('style');s.textContent='{css}';document.head.appendChild(s);}})();",
                                          lambda *_: self._write_pdf(path, layout))
            return
        self._write_pdf(path, layout)

    def ask_layout(self):
        """The page layout the student picks for the PDF (None = cancelled); it is the choice offered the next time."""
        ask = PdfLayoutDialog(self)
        if ask.exec() != QDialog.Accepted:
            return None
        settings.set_pdf_layout(ask.value())
        return ask.value()

    def _write_pdf(self, path, layout):
        if self._progress is not None:
            self._pdf_step = f"Writing {Path(getattr(self, '_pdf_final', None) or path).name}…"
            self._set_pdf_progress(max(self._progress.value(), 20))
        self.web.page().printToPdf(path, layout)

    def _start_progress(self, name):
        """The progress window of a PDF being written. Qt tells only when the PDF is done, so the bar moves on by itself (slower and slower, never past 90%) and fills when it is."""
        bar = QProgressDialog("Preparing the page…", None, 0, 100, self)
        line = QProgressBar()
        line.setTextVisible(False)                                       # the app's thin bar has no room for a percent: it is written in the line above
        bar.setBar(line)
        self._pdf_step = "Preparing the page…"
        bar.setWindowTitle("Save as PDF")
        bar.setWindowModality(Qt.WindowModal)
        bar.setMinimumDuration(0)
        bar.setAutoClose(False)
        bar.setAutoReset(False)
        bar.setMinimumWidth(380)
        self._progress = bar
        self._set_pdf_progress(5)
        bar.show()
        self.pdf_btn.setEnabled(False)
        self._creep = QTimer(self)
        self._creep.timeout.connect(lambda: self._set_pdf_progress(min(90, bar.value() + max(1, (90 - bar.value()) // 8))))
        self._creep.start(250)

    def _set_pdf_progress(self, value):
        if self._progress is not None:
            self._progress.setValue(value)
            self._progress.setLabelText(f"{self._pdf_step} {value}%")

    def _stop_progress(self):
        if getattr(self, "_creep", None) is not None:
            self._creep.stop()
            self._creep = None
        if getattr(self, "_progress", None) is not None:
            self._progress.setValue(100)
            self._progress.close()
            self._progress = None
        self.pdf_btn.setEnabled(True)

    def _pdf_done(self, path, ok):
        final = getattr(self, "_pdf_final", None)
        self._pdf_final = None
        if final:                                                         # the half sheets are put two on a sheet; the file of single pages is only a step
            try:
                if ok:
                    pdfpages.side_by_side(path, final)
            except Exception:
                ok = False
            try:
                Path(path).unlink()
            except OSError:
                pass
            path = final
        self._stop_progress()
        if not ok:
            QMessageBox.warning(self, "Save as PDF", "The PDF could not be written there. Choose another folder and try again.")
            return
        box = QMessageBox(QMessageBox.Information, "Save as PDF", f"Saved as {Path(path).name}.", parent=self)
        open_btn = box.addButton("Open PDF", QMessageBox.AcceptRole)
        box.addButton(QMessageBox.Close)
        box.exec()
        if box.clickedButton() is open_btn:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    # ---------------------------------------------------------------- showing a file
    def show_book(self, book, page=None, goto=None, alone=False, explanation=None):
        """`alone`: a paper is shown without its helper or grade explanation beside it. `explanation`: the written grade explanation that goes beside this paper (set when a grade explanation
        was opened: it is shown with the graded paper, or with the paper as it was handed in when there is no graded one)."""
        self.book, self.sel, self.panel_book, self.open_flags = book, None, None, set()
        self.page_places = {}
        self.places = {}                                                     # what a written grade explanation says about a paper with no grade report: {key: (page, y, x)}
        self.title.setText(book["title"] + (" (As Handed In)" if explanation is not None and book["kind"] in ("Homework", "Exam") else ""))
        self.message.hide()
        self.head.hide()
        self.pdf_btn.hide()
        path = data_path(book["pdf_path"])
        if not path.exists():
            self._only_message("The stored file is missing.")
            return
        if path.suffix.lower() in (".html", ".htm"):
            paper = vd.graded_paper(book) if book["kind"] in vd.EXPLANATIONS and not alone else None
            if paper is not None:                                            # a grade explanation: the graded paper (or the paper as handed in) on the left, the page on the right
                self.show_book(paper, page, goto, explanation=book)
                return
            self.mode = "html"
            self.pdf_btn.show()
            self.pdf.hide()
            self.split.widget(1).show()
            self.web.setHtml(notehtml.viewer_html(book, path.read_text(encoding="utf-8", errors="replace"), goto=goto, links=True, resume=None if goto else "library"), BASE)
            return
        kind = book["kind"]
        helper = grade = None
        if alone:
            self.mode = "paper"
        elif explanation is None and kind in ("Homework", "Exam", "Practice Exam") and book["course_ids"]:
            helper = vd.sibling(book, ("Homework Helper",) if kind == "Homework" else ("Exam Helper",))
            self.mode = "helper_written" if helper else "helper_auto"
        elif explanation is not None or kind in ("Graded Homework", "Graded Exam"):
            graded = kind in ("Graded Homework", "Graded Exam")
            grade = explanation or vd.sibling(book, ("Grade Explanation",) if kind == "Graded Homework" else ("Exam Grade Explanation",))
            if graded and gradereport.load(book["id"]) is None:              # a Gradescope graded copy carries its own report: read it once
                try:
                    gradereport.read_into(book["id"], path)
                except Exception:
                    pass
            self.mode = "grade_written" if grade else "grade_auto"
        else:
            self.mode = "paper"
        self.pdf.show()
        self.pdf.open(book, page or 1)
        self.place_btn.hide()
        self.place_hint.setText("")
        if kind in ("Graded Homework", "Graded Exam") and not alone:
            if self._has_report():
                self.pdf.set_marks(vd.grade_marks(book, path), show=False)   # the grader's marks (the score of each problem, the numbered comments) are on the paper from the start
            else:                                                            # a scan the grader marked: the places the student set by hand (the written page adds its own when it loads)
                self.places = vd.stored_places(book["id"])
                self.pdf.set_marks(vd.place_marks(path, self.places), show=False)
                self.place_btn.setVisible(self.mode == "grade_written")
                self.place_btn.setEnabled(False)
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
            self._load_written(grade, marks=True)                           # a click marks the paper: from its grade report, from the places the page names, or by the text of the paper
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
        exam = self.book["kind"] in ("Graded Exam", "Exam")
        problem, solution = (vd.sibling(self.book, k) for k in (("Exam",) if exam else ("Homework",), ("Exam Solution",) if exam else ("Homework Solution",)))
        for label, target in (("Open Exam" if exam else "Open Homework", problem), ("Open Solution", solution)):
            if target:
                b = QPushButton(label)
                b.clicked.connect(lambda _=False, t=target: self.open_requested.emit(t["id"], 1, None))
                self.head_buttons.addWidget(b)
        _links, total = panelhtml.grade_header(self.book)
        if total is None:                                                    # no report with the paper: the grade typed in the app
            rec = vd.recorded_grade(self.book)
            total = f"{rec[0]:g} / {rec[1]:g} ({rec[0] / rec[1]:.0%})" if rec else None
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
        elif action == "places":                                              # a written grade explanation names the places on the graded paper (a paper with no grade report)
            self._places(rest)
        elif action == "mark" and re.fullmatch(r"(?:[pc]\d+[a-z]?|ec)(?:@[\d.,]+)?", rest):      # a problem, a part or a comment of the written page ("ec": its extra credit), with its place if the page names it
            key, _, at = rest.partition("@")
            place = vd.parse_place("@" + at) if at else None
            self._mark(key, place[1:] if place else None)

    def _has_report(self):
        data = gradereport.load(self.book["id"]) or {}
        return bool(data.get("problems") or data.get("comments"))

    def _places(self, text):
        """The places the written page names: drawn on a graded paper that has no grade report of its own (a report is exact, so it wins)."""
        if self.book["kind"] not in ("Graded Homework", "Graded Exam") or self._has_report():
            return
        self.page_places = vd.parse_places(text)
        self.places = {**self.page_places, **vd.stored_places(self.book["id"])}        # a place the student set by hand corrects the page's
        self.pdf.set_marks(vd.place_marks(data_path(self.book["pdf_path"]), self.places, self.sel), show=False)

    def _set_place(self):
        """The picked problem or comment is on the page of the paper that is showing: remembered with the paper's grade data."""
        if not self.sel or self.book is None:
            return
        page = self.pdf.canvas.current + 1
        vd.save_place(self.book["id"], self.sel, page)
        self.places[self.sel] = (page, None, None)
        self.place_hint.setText(f"Saved: page {page}")
        self.pdf.set_marks(vd.place_marks(data_path(self.book["pdf_path"]), self.places, self.sel), show=False)

    def _mark(self, rest, place=None):
        book = self.book
        if book["kind"] in ("Graded Homework", "Graded Exam") and not self._has_report():       # a scan the grader marked: the places come from the written page
            if place is not None and tuple(place) == getattr(self, "page_places", {}).get(rest):
                place = None                                                  # the card's own place: the one in `places` (the student may have corrected it) is used
            known = self.places.get(rest) or place
            self.sel = rest
            self.place_btn.setEnabled(True)
            self.place_hint.setText("" if known else "Not placed yet: scroll the paper to it, then")
            if known:
                self.pdf.go(known[0] if place is None else place[0])
                self.pdf.set_marks(vd.place_marks(data_path(book["pdf_path"]), self.places, rest, place), show=False)
            else:                                                             # the page names no place: the heading of the problem, if the paper has text to find it by
                self.select(rest if rest != "ec" else None, None) if rest[0] == "p" else None
            return
        if book["kind"] in ("Graded Homework", "Graded Exam"):
            data = gradereport.load(book["id"]) or {}
            if rest == "ec":                                                  # the extra credit card: the report's problem of that name (or the one worth 0 points)
                extra = next((x for x in data.get("problems") or [] if re.search(r"extra credit|EC", x.get("title") or "", re.I) or x.get("max") == 0), None)
                if extra is None:
                    return
                rest = f"p{extra['n']}"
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
        if book["kind"] in ("Graded Homework", "Graded Exam") and self._has_report():
            marks = vd.grade_marks(book, path, sel)
            if page:
                page += vd.report_offset(path)                               # the pages of the grade report count from the student's first page, the report pages come before it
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
