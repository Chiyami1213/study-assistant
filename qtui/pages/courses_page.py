"""Courses (native): the course tiles (Recent, All, Active, Self-Study, Completed; category and sort), the page of one course with its Overview, Homework, Exams, Outline, Resources and Quiz, and adding, editing and deleting
courses, merging courses, adding and editing the syllabus, the outline editor and the equation sheets (qtui/course_editors.py). The tree of knowledge and the guided tour are pages of their own (signals)."""
import re
from datetime import date
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QLabel, QMessageBox, QProgressBar, QMenu, QPushButton, QScrollArea, QTabWidget, QTableWidget, QToolButton,
                               QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from core import crud, settings
from library import coursedata as cd
from library import photos, syllabus
from qtui.course_dialogs import AddCourseDialog, AddLinkDialog, EditCourseDialog, GradeDialog
from qtui.course_editors import EquationSheets, MergeDialog, OutlineDialog, SyllabusAddDialog, SyllabusEditDialog, auto_build
from qtui.covers import CoverCache
from qtui.flow import FlowLayout
from qtui.library_dialogs import ImportDialog
from qtui.pages.library_page import BookCard
from qtui.widgets import MenuChoice, Segmented
from study import quizrun
from library import importer as LI

STATUS_COLORS = {"done": "#2e9e5b", "late": "#d64545", "open": "#3b82f6", "none": "#6b7280"}
FILTERS = ["Recent", "All"] + list(crud.STATUSES)
_PIX = {}


def _part_name(course, tag):
    """The code of a part as the titles of that part wrote it: MA266 becomes MA 266."""
    for b in crud.list_books():
        if course["id"] in b["course_ids"]:
            m = crud._PART.search(b["title"])
            if m and crud.part_tag(b["title"]) == tag:
                return m.group(1).upper()
    return tag


def _clear(layout):
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.hide()
            w.setParent(None)
            w.deleteLater()
        elif item.layout() is not None:
            _clear(item.layout())


def _photo(course_id, width):
    p = photos.photo_path(course_id)
    if not p:
        return None
    key = (str(p), p.stat().st_mtime, width)
    if key not in _PIX:
        pm = QPixmap(str(p))
        _PIX[key] = None if pm.isNull() else pm.scaledToWidth(width, Qt.SmoothTransformation)
    return _PIX[key]


def _white(text, css=""):
    lab = QLabel(text)
    lab.setStyleSheet(f"color: #ffffff; background: transparent; {css}")
    lab.setWordWrap(True)
    return lab


def _chart_colors():
    """The palette of the chart colors (s1 to s8) and the page color for the open appearance (what the window uses)."""
    from PySide6.QtGui import QGuiApplication
    from qtui import theme
    return theme.colors(system_dark=QGuiApplication.styleHints().colorScheme().name == "Dark")


class PhotoCard(QFrame):
    """A rounded card in the color of a course, with its photo showing through a tint (the tile of the list and the banner of a course page)."""

    def __init__(self, course, w, h, hero=False):
        super().__init__()
        self.course, self.hero = course, hero
        self.color = crud.course_color(course)
        self.dark = crud.darken(self.color)
        self.photo = _photo(course["id"], 1600 if hero else 500)
        if w:
            self.setFixedSize(w, h)
        else:
            self.setFixedHeight(h)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(r, 14, 14)
        p.setClipPath(path)
        if self.photo:
            pm = self.photo
            scale = max(r.width() / pm.width(), r.height() / pm.height())
            w, h = pm.width() * scale, pm.height() * scale
            p.drawPixmap(QRectF((r.width() - w) / 2, (r.height() - h) / 2, w, h).toRect(), pm)
            g = QLinearGradient(0, r.height(), 0, 0) if self.hero else QLinearGradient(0, 0, r.width(), r.height())
            if self.hero:
                g.setColorAt(0, QColor(0, 0, 0, 184))
                g.setColorAt(1, QColor(0, 0, 0, 30))
            else:
                a, b = QColor(self.color), QColor(self.dark)
                a.setAlpha(196)
                b.setAlpha(230)
                g.setColorAt(0, a)
                g.setColorAt(1, b)
            p.fillRect(self.rect(), QBrush(g))
        else:
            g = QLinearGradient(0, 0, r.width(), r.height())
            g.setColorAt(0, QColor(self.color))
            g.setColorAt(1, QColor(self.dark))
            p.fillRect(self.rect(), QBrush(g))
        p.end()


class CourseTile(PhotoCard):
    clicked = Signal(int)

    edit_requested = Signal(int)

    def __init__(self, course):
        super().__init__(course, 236, 236)
        from qtui import courseicon
        self.setCursor(Qt.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 14, 12)
        lay.setSpacing(2)
        code = crud.show_code(course["code"])
        top = QHBoxLayout()
        top.addWidget(_white(code or course["name"], "font-size: 21px; font-weight: 700;"), 1, Qt.AlignTop)
        pic = QLabel()
        pic.setPixmap(courseicon.pixmap(course.get("icon"), 30, "#ffffff"))
        pic.setStyleSheet("background: transparent;")
        top.addWidget(pic, 0, Qt.AlignTop)
        lay.addLayout(top)
        if code and course["name"] and course["name"] != course["code"]:
            name = _white(course["name"], "font-size: 16px; font-weight: 600;")
            name.setWordWrap(True)
            lay.addWidget(name)
        lay.addStretch(1)
        bottom = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(0)
        if course.get("category"):
            col.addWidget(_white(course["category"], "font-size: 12px; font-weight: 700;"))
        for x in (course["semester"], course.get("school")):
            if x:
                col.addWidget(_white(x, "font-size: 13px;"))
        bottom.addLayout(col, 1)
        more = QToolButton()
        more.setText("⋯")
        more.setToolTip("more")
        more.setPopupMode(QToolButton.InstantPopup)
        more.setStyleSheet("QToolButton { border: none; background: transparent; color: #ffffff; font-size: 22px; font-weight: 700; } QToolButton::menu-indicator { image: none; }")
        menu = QMenu(more)
        menu.addAction("Open", lambda: self.clicked.emit(self.course["id"]))
        menu.addAction("Edit Course…", lambda: self.edit_requested.emit(self.course["id"]))
        more.setMenu(menu)
        bottom.addWidget(more, 0, Qt.AlignBottom)
        lay.addLayout(bottom)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self.course["id"])


class Banner(PhotoCard):
    """The top of a course page."""

    def __init__(self, course):
        super().__init__(course, 0, 170, hero=True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 18, 26, 18)
        lay.addStretch(1)
        row = QHBoxLayout()
        for x in (crud.course_status(course), course.get("category")):
            if x:
                chip = _white(x, "font-size: 12px; font-weight: 700; padding: 0 12px; border-radius: 11px; background: rgba(255,255,255,0.28);")
                chip.setWordWrap(False)
                chip.setFixedHeight(22)
                row.addWidget(chip)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(_white(crud.label(course), "font-size: 40px; font-weight: 700;"))
        meta = crud.term_label(course)
        if meta:
            lay.addWidget(_white(meta, "font-size: 14px;"))


HOMEWORK_SLOTS = ["Problem", "Solution", "Graded", "Helper"]
EXAM_SLOTS = ["Exam", "Solution", "Graded", "Preparation", "Reflection", "Statistics"]


class Row(QFrame):
    """A line of a list: the title (with the files that belong to it as links), the date, a status and the grade."""
    open_book = Signal(int)
    open_alone = Signal(int)                                           # a link that shows the file by itself, with nothing beside it

    grade_requested = Signal()                                         # the Add Grade / Edit Grade button

    def __init__(self, title, when="", status="", css="none", detail="", links=(), grade="", sub="", can_grade=False, slots=None, widest_title=None, widest_when=None):
        """`slots`: the names of the links a list has in their order (Problem, Solution, Graded, Helper ...): every link keeps its own column, and a row without one leaves its place empty, so the links of
        all the rows line up. `widest_title`: the longest title of the list (the titles take the same width)."""
        super().__init__()
        self._widest, self._widest_when = widest_title, widest_when
        self.setObjectName("listrow")                                  # rows of one list join into one bordered box (see CoursesPage._group_rows)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 10, 16, 10)
        lay.setSpacing(16)                                             # the same gap between the grade button, the date and the status
        col = QVBoxLayout()
        col.setSpacing(2)
        head = QHBoxLayout()
        name = QLabel(f"<b>{title}</b>")
        self._name = name
        head.addWidget(name)
        have = {label: (book_id, bool(alone and alone[0])) for label, book_id, *alone in links}
        order = list(slots or []) + [label for label, *_ in links if label not in (slots or [])]
        for label in order:
            b = QPushButton(label)
            b.setCursor(Qt.PointingHandCursor)
            b.setFlat(True)
            b.setStyleSheet("QPushButton { border: none; color: #4c8dff; padding: 0 6px; background: transparent; } QPushButton:hover { text-decoration: underline; }")
            if label in have:
                b.clicked.connect(lambda _=False, i=have[label][0], a=have[label][1]: (self.open_alone if a else self.open_book).emit(i))
            else:                                                      # this row has no such link: its place stays empty
                policy = b.sizePolicy()
                policy.setRetainSizeWhenHidden(True)
                b.setSizePolicy(policy)
                b.hide()
            head.addWidget(b)
        head.addStretch(1)
        col.addLayout(head)
        for text in (detail, sub, grade):
            if text:
                lab = QLabel(text)
                lab.setObjectName("muted")
                lab.setWordWrap(True)
                col.addWidget(lab)
        lay.addLayout(col, 1)
        if can_grade:
            graded = bool(grade) and grade != "Not graded"
            btn = QPushButton("Edit Grade" if graded else "Add Grade")
            btn.setToolTip("change the score of this one" if graded else "type the score you got for this one")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(self.grade_requested.emit)
            self._grade_btn = btn
            lay.addWidget(btn, 0, Qt.AlignVCenter)                     # centered at its own height: never stretched with a tall row
        if when:
            date = QLabel(when)
            date.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)              # the dates of a list start in one column
            self._date = date
            lay.addWidget(date, 0, Qt.AlignVCenter)
        if status:
            pill = QLabel(status)
            pill.setAlignment(Qt.AlignCenter)
            self._pill = pill
            pill.setStyleSheet(f"border: 1px solid {STATUS_COLORS.get(css, '#6b7280')}; color: {STATUS_COLORS.get(css, '#6b7280')}; border-radius: 10px; padding: 3px 12px;")
            lay.addWidget(pill, 0, Qt.AlignVCenter)


    _grade_btn = _date = _pill = None

    def showEvent(self, e):
        """The button, the date and the status get the same width on every row, so they line up. Measured here, when the fonts and paddings of the app's style are known."""
        super().showEvent(e)
        if self._widest:                                              # every title of the list as wide as the longest, so the links start in the same place
            text, width = self._name.text(), 0
            self._name.ensurePolished()
            for t in ([self._widest] if isinstance(self._widest, str) else self._widest):
                self._name.setText(f"<b>{t}</b>")
                width = max(width, self._name.sizeHint().width())
            self._name.setText(text)
            self._name.setMinimumWidth(width + 8)
        if self._grade_btn is not None:
            b, text, width = self._grade_btn, self._grade_btn.text(), 0
            b.ensurePolished()
            for t in ("Edit Grade", "Add Grade"):
                b.setText(t)
                width = max(width, b.sizeHint().width())
            b.setText(text)
            b.setFixedWidth(width + 4)
        for lab, wide in ((self._date, self._widest_when or ["Wed, Sep 30 · 11:59 PM"]), (self._pill, ["Upcoming"])):
            if lab is not None:
                text, width = lab.text(), 0
                lab.ensurePolished()
                for t in ([wide] if isinstance(wide, str) else wide):          # the widest text of the list, measured in pixels (not by its letters)
                    lab.setText(t)
                    width = max(width, lab.sizeHint().width())
                lab.setText(text)
                lab.setFixedWidth(max(width, lab.sizeHint().width()) + 4)


def _fit_now(table):
    table.ensurePolished()
    header = table.horizontalHeader()
    table.resizeRowsToContents()
    rows = sum(table.rowHeight(r) for r in range(table.rowCount()))
    table.setFixedHeight(max(header.height(), header.sizeHint().height()) + rows + 2 * table.frameWidth() + 2)


class _TableFit(QObject):
    """Measures a table again when it is shown and when its font or style changes (the rows and the header are only as high as they will be once the table is on screen), so every row shows."""

    def __init__(self, table):
        super().__init__(table)
        self.busy = False
        table.installEventFilter(self)

    def eventFilter(self, obj, event):
        if not self.busy and event.type() in (QEvent.Show, QEvent.FontChange, QEvent.StyleChange, QEvent.LayoutRequest):
            self.busy = True
            try:
                before = obj.height()
                _fit_now(obj)
                if obj.height() != before:
                    obj.updateGeometry()
            finally:
                self.busy = False
        return False


def _fit_table(table):
    """A table as tall as its rows, so all of it shows and nothing scrolls (the rows are as high as their text and padding need; measured again when the table is shown)."""
    table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    _fit_now(table)
    _TableFit(table)


def _grade_text(item):
    if item.get("score") is None or not item.get("points"):
        return "Not graded"
    n = lambda x: f"{x:g}"
    text = f"Grade {n(item['score'])}/{n(item['points'])} ({item['score'] / item['points']:.0%})"
    notes = [ln.strip() for ln in (item.get("grade_note") or "").splitlines() if ln.strip()]
    return text + ("\n" + "\n".join(notes) if notes else "")


class CoursesPage(QWidget):
    open_book = Signal(int)
    open_book_alone = Signal(int)                          # a problem file or a graded paper without its helper or grade explanation beside it
    quiz_requested = Signal(int)
    tree_requested = Signal()
    tour_requested = Signal(int)
    open_book_page = Signal(int, int)
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        self.cache = CoverCache()
        self.filter, self.category, self.sort = "Active", "All Categories", "Default"
        self.part_choice = {}                                  # the part of a merged course each course was left on
        self.course = None
        self.outer = QVBoxLayout(self)
        self.outer.setContentsMargins(40, 76, 40, 16)
        self.holder = QWidget()
        self.outer.addWidget(self.holder)
        self.show_grid()

    def _reset(self):
        old = self.holder
        self.outer.removeWidget(old)
        old.hide()
        old.setParent(None)
        old.deleteLater()
        self.holder = QWidget()
        self.outer.addWidget(self.holder, 1)
        lay = QVBoxLayout(self.holder)
        lay.setContentsMargins(0, 0, 0, 0)
        return lay

    # ---------------------------------------------------------------- the list of courses
    def show_grid(self):
        self.course = None
        lay = self._reset()
        top = QHBoxLayout()
        title = QLabel("Courses")
        title.setObjectName("h1")
        top.addWidget(title)
        top.addStretch(1)
        merge = QPushButton("Merge Courses")
        merge.setToolTip("make two or more courses one (MA 266 / MA 303), with each part's files, homework and exams kept apart by a tag")
        merge.clicked.connect(self.merge_courses)
        add = QPushButton("Add Course")
        add.setProperty("tour", "add_course")
        add.clicked.connect(self.add_course)
        top.addWidget(merge)
        top.addWidget(add)
        lay.addLayout(top)
        groups = {s: crud.courses_by_status(s) for s in crud.STATUSES}
        everyone = [c for s in crud.STATUSES for c in groups[s]]
        opened = settings.get_recent_courses()
        recent = sorted((c for c in everyone if str(c["id"]) in opened), key=lambda c: opened[str(c["id"])], reverse=True)
        groups = {"Recent": recent, "All": everyone, **groups}
        bar = QHBoxLayout()
        seg = Segmented([(k, f"{k} ({len(groups[k])})") for k in FILTERS], self.filter)
        seg.changed.connect(self._set_filter)
        bar.addWidget(seg)
        bar.addStretch(1)
        cat = QComboBox()
        cat.addItems(["All Categories"] + crud.all_categories())
        cat.setCurrentText(self.category if self.category in ["All Categories"] + crud.all_categories() else "All Categories")
        cat.currentTextChanged.connect(self._set_category)
        srt = MenuChoice("Sort", [(s, s) for s in cd.SORTS], self.sort)                 # the list does not repeat "Sort:"
        srt.changed.connect(self._set_sort)
        bar.addWidget(cat)
        bar.addWidget(srt)
        lay.addLayout(bar)
        courses = groups[self.filter]
        if self.category != "All Categories":
            courses = [c for c in courses if c.get("category") == self.category]
        if self.filter == "All":
            tree = QPushButton("Tree of Knowledge")
            tree.clicked.connect(self.tree_requested.emit)
            lay.addWidget(tree, 0, Qt.AlignLeft)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        body.setObjectName("page")
        blay = QVBoxLayout(body)
        blay.setContentsMargins(0, 0, 0, 0)
        if not courses:
            blay.addWidget(QLabel("No courses opened yet." if self.filter == "Recent" and self.category == "All Categories"
                                  else f"No {self.filter.lower()} courses" + ("" if self.category == "All Categories" else f" in {self.category}") + "."))
        for heading, items in ([("", courses)] if self.filter == "Recent" else cd._sorted_groups(courses, self.sort)):
            if heading:
                h = QLabel(f"{heading} ({len(items)})")
                h.setObjectName("h2")
                blay.addWidget(h)
            host = QWidget()
            flow = FlowLayout(host, 16, 16)
            for c in items:
                t = CourseTile(c)
                t.clicked.connect(self.open_course)
                t.edit_requested.connect(self._edit_from_tile)
                flow.addWidget(t)
            blay.addWidget(host)
        blay.addStretch(1)
        scroll.setWidget(body)
        lay.addWidget(scroll, 1)

    def _edit_from_tile(self, course_id):
        course = crud.get_course(course_id)
        if course and EditCourseDialog(course, self.window()).exec():
            self.changed.emit()
            self.show_grid()

    def _set_filter(self, key):
        self.filter = key
        self.show_grid()

    def _set_category(self, text):
        self.category = text
        self.show_grid()

    def _set_sort(self, text):
        self.sort = text
        self.show_grid()

    def add_course(self):
        dlg = AddCourseDialog(self.window())
        if dlg.exec() and dlg.course_id:
            c = crud.get_course(dlg.course_id)
            self.filter = crud.course_status(c)
            self.changed.emit()
            self.open_course(dlg.course_id)

    # ---------------------------------------------------------------- one course
    def open_course(self, course_id):
        course = crud.get_course(course_id)
        if not course:
            self.show_grid()
            return
        settings.touch_course(course_id)
        self.course = course
        lay = self._reset()
        bar = QHBoxLayout()
        back = QPushButton("← All Courses")
        back.clicked.connect(self.show_grid)
        update = QPushButton("Update Files")
        update.setProperty("tour", "update_files")
        update.setToolTip("reads the folder your files are kept in and lists the new and the changed ones for this course")
        update.clicked.connect(self.update_files)
        edit = QPushButton("Edit Course")
        edit.clicked.connect(self.edit_course)
        tour = QPushButton("Set Up Tour")
        tour.setToolTip("a guided tour: add the syllabus, bring in the files and make helpers with your ai")
        tour.clicked.connect(lambda: self.tour_requested.emit(course_id))
        for w in (back, update, edit, tour):
            bar.addWidget(w)
        bar.addStretch(1)
        lay.addLayout(bar)
        lay.addWidget(Banner(course))
        parts = crud.course_parts(course_id)
        if parts:                                            # a merged course (MA 266 / 303, Calculus): one part at a time on every tab
            names = {t: _part_name(course, t) for t in parts}
            choice = self.part_choice.get(course_id, parts[0])
            row = QHBoxLayout()
            row.addWidget(QLabel("Part of This Course"))
            seg = Segmented([(t, names[t]) for t in parts] + [("ALL", "All Parts")], choice)
            seg.setToolTip("the course is made of several courses: choose which one the tabs below show")
            seg.changed.connect(self._set_part)
            row.addWidget(seg, 1)
            lay.addLayout(row)
            self.course = {**course, "parts": parts, "part": choice if choice in parts else None}
        self.tabs = QTabWidget()
        self.tab_scrolls = {}
        for name in ("Overview", "Homework", "Exams", "Outline", "Resources", "Quiz"):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            body = QWidget()
            body.setObjectName("page")
            QVBoxLayout(body).setContentsMargins(4, 14, 14, 20)
            scroll.setWidget(body)
            self.tabs.addTab(scroll, name)
            self.tab_scrolls[name] = body
        self.tabs.currentChanged.connect(self._build_tab)
        lay.addWidget(self.tabs, 1)
        self._build_tab(0)

    def _set_part(self, key):
        parts = self.course.get("parts") or []
        self.part_choice[self.course["id"]] = key
        self.course = {**self.course, "part": key if key in parts else None}
        self._build_tab(self.tabs.currentIndex())

    def refresh_current_tab(self):
        self._build_tab(self.tabs.currentIndex())

    def merge_courses(self):
        dlg = MergeDialog(self.window())
        if dlg.exec() and dlg.merged_into:
            self.changed.emit()
            QMessageBox.information(self.window(), "Merge Courses", dlg.message)
            self.open_course(dlg.merged_into)

    def edit_course(self):
        dlg = EditCourseDialog(self.course, self.window())
        if dlg.exec():
            self.changed.emit()
            if dlg.deleted:
                self.show_grid()
            else:
                self.open_course(self.course["id"])

    def update_files(self):
        folder = QFileDialog.getExistingDirectory(self.window(), "Update Files", str(Path.home()))
        if not folder:
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            candidates = LI.folder_candidates(folder, self.course["id"])
        finally:
            QApplication.restoreOverrideCursor()
        if not candidates:
            QMessageBox.information(self.window(), "Update Files", "No files were found.")
            return
        dlg = ImportDialog(candidates, self.window(), "Update Files")
        if dlg.exec():
            chosen = dlg.chosen()
            if chosen:
                notices = []
                added, replaced, problems = LI.import_all(chosen, True, self.course["id"], [], notices)
                QMessageBox.information(self.window(), "Update Files", f"Imported {added} file{'s' if added != 1 else ''}" + (f" and replaced {replaced}" if replaced else "") + "."
                                        + (("\n\nNot imported:\n" + "\n".join(problems[:6])) if problems else "")
                                        + (("\n\nQuiz changes found:\n" + "\n".join(notices)) if notices else ""))
                self.open_course(self.course["id"])

    def _build_tab(self, index):
        name = self.tabs.tabText(index)
        body = self.tab_scrolls[name]
        lay = body.layout()
        _clear(lay)
        getattr(self, "_tab_" + name.lower())(lay, self.course)
        self._group_rows(lay)
        lay.addStretch(1)

    @staticmethod
    def _group_rows(lay):
        """Marks where each row stands in a run of rows (`pos`: first, mid, last, only). Every row is drawn as a complete box of its own (theme `QFrame#listrow`)."""
        run = []
        items = [lay.itemAt(i).widget() for i in range(lay.count())] + [None]
        for w in items:
            if isinstance(w, Row):
                run.append(w)
                continue
            for n, r in enumerate(run):
                r.setProperty("pos", "only" if len(run) == 1 else "first" if n == 0 else "last" if n == len(run) - 1 else "mid")
                r.style().unpolish(r)
                r.style().polish(r)
            run = []

    def _h(self, text):
        lab = QLabel(text)
        lab.setObjectName("h2")
        return lab

    def _row(self, *args, **kw):
        r = Row(*args, **kw)
        r.open_book.connect(self.open_book)
        r.open_alone.connect(self.open_book_alone)
        return r

    def _grade_row(self, kind, item, *args, **kw):
        """A homework or exam row with its Add Grade / Edit Grade button."""
        r = self._row(*args, can_grade=True, **kw)
        r.grade_requested.connect(lambda: self._edit_grade(kind, item))
        return r

    def _edit_grade(self, kind, item):
        if GradeDialog(kind, item, self.window()).exec():
            self.changed.emit()
            self.refresh_current_tab()

    # ---- Overview
    def _goals(self, lay, data, homework, events, assumed):
        """What the work still to come must average to finish with an A, a B or a C (the cutoffs of the syllabus)."""
        scale = {r["grade"]: r["min"] for r in data.get("scale") or [] if r.get("min") is not None} or dict(syllabus.DEFAULT_SCALE)
        left_hw = sum(1 for h in homework if h.get("score") is None)
        left_ex = sum(1 for e in events if e.get("score") is None)
        rows, hw_avg = [], None

        def show(x):
            if x is None:
                return "None"
            if x <= 0:
                return "Already secured"
            return f"{x:.0%}" if x <= 1 else f"Not reachable ({x:.0%} needed)"

        for grade, low in syllabus.goal_grades(scale):                       # A, B and C (at least three), the highest first
            got = syllabus.needed(data, homework, events, low / 100)
            if not got:
                return
            every, exams_only, hw_avg = got
            rows.append((f"{grade} ({low:g}% or more)", show(every), show(exams_only)))
        if not rows:
            return
        table = QTableWidget(len(rows), 3)
        table.setHorizontalHeaderLabels(["To Finish With", "Least on Every Remaining Item", "Least on Remaining Exams" + (f"{chr(10)}if Homework Stays at {hw_avg:.0%}" if hw_avg is not None else "")])
        table.verticalHeader().hide()
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for r, row in enumerate(rows):
            for c, text in enumerate(row):
                table.setItem(r, c, QTableWidgetItem(text))
        table.horizontalHeader().setFixedHeight(52)
        _fit_table(table)
        lay.addWidget(table)
        note = QLabel(f"Still to come: {left_hw} homework, {left_ex} exam{'' if left_ex == 1 else 's'}, and any other part of the grade not yet graded. Each remaining item counts the same within its part."
                      + (" The syllabus lists no cutoffs, so 90 / 80 is assumed." if assumed else ""))
        note.setObjectName("caption")
        note.setWordWrap(True)
        lay.addWidget(note)

    def _tab_overview(self, lay, course):
        homework, exams = cd._homework_items(course), cd._exam_items(course)
        data = cd._syllabus_data(course)
        finished = crud.course_status(course) == "Completed"
        rows = [] if finished else cd.coming_up(course)
        try:
            from planner import task_store
            open_tasks = len(task_store.list_tasks(course_id=course["id"], include_done=False))
        except Exception:
            open_tasks = 0
        graded = sum(1 for h in homework if h.get("score") is not None) + sum(1 for e in exams if e.get("score") is not None)
        est = syllabus.standing(data, homework, exams) if data else None
        nxt = rows[0] if rows else None
        glance = QHBoxLayout()
        for label, value in (("Next Due", cd._when(nxt[0], nxt[1]).split(" · ")[0] if nxt else "Nothing"), ("Open Tasks", str(open_tasks)),
                             ("Graded", f"{graded} of {len(homework) + len(exams)}"), ("Grade So Far", f"{syllabus.letter(est[0], data)[0]}  ({est[0]:.1f}%)" if est else "None")):
            box = QFrame()
            box.setObjectName("plain")
            bl = QVBoxLayout(box)
            bl.setContentsMargins(0, 6, 0, 6)
            bl.setSpacing(0)
            small = QLabel(label)
            small.setStyleSheet("font-size: 13px; font-weight: 600;")
            bl.addWidget(small)
            big = QLabel(value)
            big.setStyleSheet("font-size: 34px; font-weight: 400; background: transparent;")
            bl.addWidget(big)
            glance.addWidget(box)
        lay.addLayout(glance)
        if not finished:
            lay.addWidget(self._h("Coming Up"))
            if rows:
                for day, time, title, kind in rows:
                    lay.addWidget(self._row(title, cd._when(day, time), kind, "none"))
            else:
                lay.addWidget(QLabel("Nothing is due soon."))
        lay.addWidget(self._h("Grades"))
        hw_avg, ex_avg = cd._percent(homework), cd._percent(exams)
        cols = QHBoxLayout()                                                    # three columns: what you have and what is needed, the donut of what each part is worth, the table of the parts
        cols.setSpacing(30)
        left, middle, right = QVBoxLayout(), QVBoxLayout(), QVBoxLayout()
        left.setSpacing(10)
        cols.addLayout(left, 5)
        cols.addLayout(middle, 2)
        cols.addLayout(right, 3)
        lay.addLayout(cols)
        if hw_avg is None and ex_avg is None:
            left.addWidget(QLabel("No grades yet. Homework and exam grades appear here."))
        else:
            g = QHBoxLayout()
            items = [("Homework Average", f"{hw_avg:.0%}" if hw_avg is not None else "None"), ("Exam Average", f"{ex_avg:.0%}" if ex_avg is not None else "None")]
            assumed = False
            if est:
                grade, assumed = syllabus.letter(est[0], data)
                items.append(("Estimated Letter Grade", f"{grade}  ({est[0]:.1f}%)"))
            for label, value in items:
                box = QFrame()
                box.setObjectName("card")
                bl = QVBoxLayout(box)
                bl.addWidget(QLabel(label))
                big = QLabel(value)
                big.setStyleSheet("font-size: 22px; font-weight: 700; background: transparent;")
                bl.addWidget(big)
                g.addWidget(box)
            left.addLayout(g)
            if est:
                self._goals(left, data, homework, exams, assumed)
        left.addStretch(1)
        if data and data.get("rows"):
            from PySide6.QtGui import QIcon
            from qtui.widgets import GradePie
            top, bottom = ("100%", "of the grade") if not est else (syllabus.letter(est[0], data)[0], f"{est[0]:.1f}% now")
            pie = GradePie(data["rows"], top, bottom, _chart_colors())
            middle.addWidget(pie, 0, Qt.AlignHCenter | Qt.AlignTop)             # the donut of what each part is worth, its table in the next column (one color for each part)
            middle.addStretch(1)
            t = QTableWidget(len(data["rows"]), 3)
            t.setHorizontalHeaderLabels(["Part of the Grade", "Weight", "Your Score So Far"])
            t.verticalHeader().hide()
            t.setEditTriggers(QTableWidget.NoEditTriggers)
            t.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
            t.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
            t.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
            t.horizontalHeader().setStretchLastSection(False)
            t.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            for i, r in enumerate(data["rows"]):
                got = syllabus.score(r.get("kind"), homework, exams)
                for c, text in enumerate((r["item"], f"{r['percent']:g}%", f"{got:.0%}" if got is not None else ("Not graded" if r.get("kind") else "None"))):
                    item = QTableWidgetItem(text)
                    if c == 0:
                        sw = QPixmap(14, 14)
                        sw.fill(pie.slice_color(i))
                        item.setIcon(QIcon(sw))
                    t.setItem(i, c, item)
            _fit_table(t)
            right.addWidget(t)
            right.addStretch(1)
        lay.addWidget(self._h("Syllabus"))
        files = [b for b in crud.list_books() if course["id"] in b["course_ids"] and b["kind"] == "Syllabus" and crud.in_part(b["title"], course.get("part"))]
        row = QHBoxLayout()
        for b in files:
            btn = QPushButton(f"Open {b['title']}")
            btn.clicked.connect(lambda _=False, i=b["id"]: self.open_book.emit(i))
            row.addWidget(btn)
        if course.get("parts") and not course.get("part"):
            row.addWidget(QLabel("This course has more than one syllabus. Choose a part above to see its syllabus and what each part of the grade is worth."))
        else:
            add = QPushButton("Add Syllabus")
            add.setProperty("tour", "syl_add")
            add.setToolTip("add the syllabus pdf to the Library and read it: grading, letter grades, instructor and outline")
            add.clicked.connect(lambda: self._syllabus_add(course))
            edit = QPushButton("Edit Syllabus")
            edit.setProperty("tour", "syl_edit")
            edit.setToolTip("change anything that was read from the syllabus, or type it in")
            edit.setEnabled(bool(data))
            edit.clicked.connect(lambda: self._syllabus_edit(course))
            row.addWidget(add)
            row.addWidget(edit)
        row.addStretch(1)
        lay.addLayout(row)
        self._understanding(lay, course)

    def _understanding(self, lay, course):
        chapters = quizrun.course_chapters(course)
        if not chapters:
            return
        stats = crud.quiz_stats(course["id"])
        taken = [stats[c["book"]["id"]] for c in chapters if c["book"]["id"] in stats]
        lay.addWidget(self._h("Understanding"))
        if taken:
            avg = round(sum(quizrun._pct(quizrun._unaided(s), s["last_total"]) for s in taken) / len(taken))
            cap = f"{avg}% average unaided score · {len(taken)} of {len(chapters)} chapters quizzed. Answers that used the notes are recorded and do not count."
        else:
            cap = "No quizzes taken yet. Take one in the Quiz tab to see how well you know each chapter."
        c = QLabel(cap)
        c.setObjectName("muted")
        c.setWordWrap(True)
        lay.addWidget(c)
        for ch in chapters:
            s = stats.get(ch["book"]["id"])
            frame = QFrame()
            frame.setObjectName("card")
            h = QHBoxLayout(frame)
            if s:
                pct = quizrun._pct(quizrun._unaided(s), s["last_total"])
                level = quizrun._level(pct)[0]
                detail = f"{quizrun._unaided(s)}/{s['last_total']} unaided · best {s['best']}% · {s['attempts']} attempt{'s' if s['attempts'] != 1 else ''}"
            else:
                pct, level = 0, "Not Taken"
                detail = f"{sum(quizrun._count(ch, p, q) for p, q in quizrun.chapter_parts(ch).items())} questions"
            name = QLabel(f"<b>{ch['name']}</b><br><span style='opacity:0.7'>{detail}</span>")
            h.addWidget(name, 3)
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(pct)
            bar.setTextVisible(False)
            bar.setFixedHeight(8)
            h.addWidget(bar, 2)
            h.addWidget(QLabel(f"{pct}%"))
            pill = QLabel(level)
            color = {"Strong": "#2e9e5b", "Passed": "#3b82f6", "Failed": "#d64545"}.get(level, "#6b7280")
            bar.setStyleSheet(f"QProgressBar::chunk {{ background: {color}; border-radius: 4px; }}")     # the bar in the color of its status (Strong green, Passed blue, Failed red)
            pill.setStyleSheet(f"border: 1px solid {color}; color: {color}; border-radius: 10px; padding: 1px 10px;")
            h.addWidget(pill)
            lay.addWidget(frame)

    # ---- Homework and Exams
    def _tab_homework(self, lay, course):
        today = date.today().isoformat()
        homework = cd._homework_items(course)
        if not homework:
            lay.addWidget(self._h("Homework"))
            lay.addWidget(QLabel("No homework yet."))
            return
        finished = crud.course_status(course) == "Completed"
        upcoming, not_graded, past = cd.homework_groups(homework, today, finished)

        widest = [h["title"] for h in homework]
        widest_when = [cd._when(h["due_date"], h.get("due_time")) for h in homework]

        def row(h, can_grade=True):
            status, css = cd._homework_status(h, today)
            links = []
            for label, kind, opens, alone in (("Problem", "Homework", "Homework", True), ("Solution", "Homework Solution", None, False), ("Graded", "Graded Homework", "Graded Homework", False),
                                              ("Helper", "Homework Helper", "Homework", False)):
                b = cd._homework_book(course["id"], h["title"], kind)
                if not b and kind == "Graded Homework":
                    b = cd._homework_book(course["id"], h["title"], "Grade Explanation")          # Graded: the graded paper beside the grade explanation (the paper as handed in when there is no graded one)
                if not b:
                    continue
                target = b if opens is None else (cd._homework_book(course["id"], h["title"], opens) or b)       # a helper opens the problem file with the helper beside it
                links.append((label, target["id"], alone))
            args = (h["title"], cd._when(h["due_date"], h.get("due_time")), status, css, (h.get("problem_md") or "").strip(), links, _grade_text(h))
            opts = dict(slots=HOMEWORK_SLOTS, widest_title=widest, widest_when=widest_when)                      # every link in its own column
            return self._grade_row("homework", h, *args, **opts) if can_grade else self._row(*args, **opts)

        if not finished:
            lay.addWidget(self._h(f"Upcoming Homework ({len(upcoming)})"))
            for h in upcoming:
                lay.addWidget(row(h, can_grade=bool(h.get("score") is not None)))          # not due yet: only a grade it already has can be changed
            if not upcoming:
                lay.addWidget(QLabel("Nothing due."))
        if not_graded:                                                         # handed in, waiting for a grade
            lay.addWidget(self._h(f"Not Graded ({len(not_graded)})"))
            for h in not_graded:
                lay.addWidget(row(h))
        lay.addWidget(self._h(f"Past Homework ({len(past)})"))
        for h in reversed(past):
            lay.addWidget(row(h))
        if not past:
            lay.addWidget(QLabel("None yet."))

    def _tab_exams(self, lay, course):
        today = date.today().isoformat()
        exams = cd._exam_items(course)
        finished = crud.course_status(course) == "Completed"
        upcoming = [] if finished else [e for e in exams if e["date"] >= today and not e.get("done")]
        past = list(exams) if finished else [e for e in exams if e["date"] < today or e.get("done")]

        widest = [e["title"] for e in exams]
        widest_when = [cd._when(e["date"], e.get("time")) for e in exams]

        def row(e, done):
            links = []
            for label, kind, word in (("Exam", "Exam", None), ("Solution", "Exam Solution", None), ("Graded", "Graded Exam", None), ("Preparation", "Exam Preparation", None),
                                      ("Reflection", "Exam Reflection", "Reflection"), ("Statistics", "Exam Reflection", "Statistics")):
                if word and not done:
                    continue
                b = cd._exam_book(course["id"], e["title"], kind, word)
                if not b and kind == "Graded Exam":
                    b = cd._exam_book(course["id"], e["title"], "Exam Grade Explanation", None)
                if b:
                    links.append((label, b["id"]))
            args = (e["title"], cd._when(e["date"], e.get("time")), "Done" if done else "Upcoming", "done" if done else "open", f"Covers {e['covers']}" if e.get("covers") else "", links, _grade_text(e))
            opts = dict(slots=EXAM_SLOTS, widest_title=widest, widest_when=widest_when)
            return self._grade_row("exam", e, *args, **opts) if done or e.get("score") is not None else self._row(*args, **opts)

        if not exams:
            lay.addWidget(self._h("Exams"))
            lay.addWidget(QLabel("No midterms or finals yet."))
        else:
            if not finished:
                lay.addWidget(self._h(f"Upcoming Exams ({len(upcoming)})"))
                for e in upcoming:
                    lay.addWidget(row(e, False))
                if not upcoming:
                    lay.addWidget(QLabel("No exams left this term."))
            if past:                                                           # no exam has happened yet (a course with only a final ahead): no empty Past Exams heading
                lay.addWidget(self._h(f"Past Exams ({len(past)})"))
                for e in reversed(past):
                    lay.addWidget(row(e, True))
        practice = [b for b in crud.list_books() if b["kind"] == "Practice Exam" and course["id"] in b["course_ids"] and crud.in_part(b["title"], course.get("part"))]
        if practice:
            lay.addWidget(self._h(f"Practice Exams ({len(practice)})"))
            for b in sorted(practice, key=lambda b: crud._natural_key(b["title"])):
                lay.addWidget(self._row(b["title"], "", "", "none", "", [("Open", b["id"])]))
        if exams:
            lay.addWidget(EquationSheets(course, exams, self.open_book.emit))

    def _syllabus_add(self, course):
        dlg = SyllabusAddDialog(course, self.window())
        if dlg.exec():
            QMessageBox.information(self.window(), "Add Syllabus", dlg.message)
            self.changed.emit()
            self.refresh_current_tab()

    def _syllabus_edit(self, course):
        if SyllabusEditDialog(course, self.window()).exec():
            self.refresh_current_tab()

    def _outline_edit(self, course):
        if OutlineDialog(course, self.window()).exec():
            self.refresh_current_tab()

    def _auto_build(self, course, mine, source):
        if mine:                                              # an outline of the user's own is only replaced after they confirm
            ask = QMessageBox.question(self.window(), "Auto Build", "Replace your outline with one built from the " + ("syllabus topics" if source == "syllabus" else "lecture titles")
                                       + "? Your current outline is copied to the outlines folder first.")
            if ask != QMessageBox.Yes:
                return
        message = auto_build(course)
        if message:
            QMessageBox.information(self.window(), "Auto Build", message)
        self.refresh_current_tab()

    # ---- Outline
    def _tab_outline(self, lay, course):
        from library import courseoutline
        part = course.get("part")
        state = courseoutline.ensure(course["id"], part)
        items = crud.list_outline(course["id"], part)
        made = {"syllabus": "Built from the syllabus", "titles": "Built from the lecture and chapter titles"}.get(state.get("source"))
        note = (f"{made}. It follows your Library until you edit it." if made else "Edited by you." if items else
                "No outline yet: add lectures or a syllabus with a topic list to the Library, or build one with Edit Outline.")
        row = QHBoxLayout()
        cap = QLabel(note)
        cap.setObjectName("muted")
        cap.setWordWrap(True)
        row.addWidget(cap, 1)
        built, source = courseoutline.auto_items(course["id"], part)
        auto = QPushButton("Auto Build")
        auto.setToolTip("builds the outline from the syllabus topics or, if it lists none, the lecture titles")
        auto.setEnabled(bool(built))
        auto.clicked.connect(lambda: self._auto_build(course, bool(items) and state.get("source") in ("manual", None), source))
        edit = QPushButton("Edit Outline")
        edit.setToolTip("write your own outline, or start from the syllabus topics or the lecture titles")
        edit.clicked.connect(lambda: self._outline_edit(course))
        row.addWidget(auto)
        row.addWidget(edit)
        lay.addLayout(row)
        if not items:
            return
        tree = QTreeWidget()
        tree.setHeaderHidden(True)
        tree.setStyleSheet("QTreeWidget { background: transparent; border: none; }")
        stack = []

        def make(it, parent):
            marker = it["marker"] + ("." if re.fullmatch(r"[IVXLCDM]+|[A-Z]|\d+|[a-z]", it["marker"]) else "")
            node = QTreeWidgetItem(parent or tree, [f"{marker}  {it['title']}"])
            node.setData(0, Qt.UserRole, (it.get("book_id"), it.get("page"), it.get("url")))
            return node

        depth = {"I": 0, "L": 0, "A": 1, "1": 2, "a": 3}
        for it in items:
            d = depth.get(it["level"], 0)
            parent = stack[d - 1] if d and len(stack) >= d else None
            node = make(it, parent)
            del stack[d:]
            stack.append(node)
        tree.expandToDepth(0)
        tree.setMinimumHeight(560)

        def clicked(node, _col):
            book_id, page, url = node.data(0, Qt.UserRole)
            if book_id:
                self.open_book_page.emit(book_id, int(page or 1))
            elif url:
                from PySide6.QtCore import QUrl
                from PySide6.QtGui import QDesktopServices
                QDesktopServices.openUrl(QUrl(url))
        tree.itemClicked.connect(clicked)
        lay.addWidget(tree)

    # ---- Resources and Quiz
    def _tab_resources(self, lay, course):
        links = crud.list_links(course["id"])
        lay.addWidget(self._h(f"Links ({len(links)})"))
        if not links:
            lay.addWidget(QLabel("No links yet."))
        for ln in links:
            row = QHBoxLayout()
            b = QPushButton(ln["title"])
            b.setFlat(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet("QPushButton { border: none; color: #4c8dff; text-align: left; } QPushButton:hover { text-decoration: underline; }")
            b.setToolTip(ln["url"])
            b.clicked.connect(lambda _=False, u=ln["url"]: self._open_url(u))
            rm = QPushButton("Remove")
            rm.clicked.connect(lambda _=False, i=ln["id"]: (crud.delete_link(i), self._build_tab(self.tabs.currentIndex())))
            row.addWidget(b, 1)
            row.addWidget(rm)
            holder = QWidget()
            holder.setLayout(row)
            lay.addWidget(holder)
        add = QPushButton("Add Link")
        add.clicked.connect(self._add_link)
        lay.addWidget(add, 0, Qt.AlignLeft)
        files = [b for b in crud.list_books() if course["id"] in b["course_ids"] and crud.in_part(b["title"], course.get("part"))]
        order = lambda b: ((0, crud._natural_key(b["lecture"])) if b.get("lecture") else (1, []), crud._natural_key(b["title"]))
        courses = {c["id"]: c for c in crud.list_courses(section=None)}
        from library import browse
        for heading, kinds, empty in (("Course Notes", ("Lecture Notes",), "No course notes yet."), ("Study Guides", (browse.STUDY_GUIDE,), "No study guides yet."), ("Notes", ("Notes",), "No notes yet."),
                                      ("Textbooks", ("Textbook",), "No textbooks yet.")):
            items = sorted((b for b in files if browse.category(b) in kinds), key=order)
            if not items and heading == "Notes":
                continue                                                        # most courses keep their notes as study guides: no empty Notes heading
            lay.addWidget(self._h(f"{heading} ({len(items)})"))
            if not items:
                lay.addWidget(QLabel(f"{empty} Add a file in the Library and choose this course."))
                continue
            host = QWidget()
            flow = FlowLayout(host, 14, 14)
            for b in items:
                card = BookCard(b, courses, self.cache)
                card.open_requested.connect(self.open_book)
                card.edit_requested.connect(lambda _=None: None)
                card.remove_requested.connect(lambda _=None: None)
                flow.addWidget(card)
            lay.addWidget(host)

    def _open_url(self, url):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(url))

    def _add_link(self):
        if AddLinkDialog(self.course["id"], self.window()).exec():
            self._build_tab(self.tabs.currentIndex())

    def _tab_quiz(self, lay, course):
        lay.addWidget(self._h("Quiz"))
        chapters = quizrun.course_chapters(course)
        lay.addWidget(QLabel(f"{len(chapters)} chapter{'s' if len(chapters) != 1 else ''} with questions." if chapters else
                             "No quiz questions yet. Quizzes come from the conceptual checks and the Self-check section of this course's HTML notes in the Library."))
        go = QPushButton("Open Quiz")
        go.setObjectName("primary")
        go.setEnabled(bool(chapters))
        go.clicked.connect(lambda: self.quiz_requested.emit(course["id"]))
        lay.addWidget(go, 0, Qt.AlignLeft)
