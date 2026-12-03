"""The menu on the left: a rail of icons that opens to the full menu when the mouse is over it. Courses has its list below it (Active, Self-Study, Completed) beside thin grey lines."""
from PySide6.QtCore import Property, QEasingCurve, QEvent, QPropertyAnimation, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from core import crud, settings
from qtui import anim, courseicon, icons
from qtui.theme import MENU_W, RAIL_W, SIDEBAR

TOP = ["Home", "Calendar", "Library", "Note Reader", "Quiz", "Courses"]
SECTIONS = ["Active", "Self-Study", "Completed"]


def _repolish(w):
    w.style().unpolish(w)
    w.style().polish(w)


class _MenuBody(QWidget):
    """The scrolling part of the menu. It is never wider than the menu: a long course name would otherwise make it wider than the scroll area shows, and the outline of the current item lost its right edge."""

    def minimumSizeHint(self):
        return QSize(0, super().minimumSizeHint().height())


class CourseList(QWidget):
    """The courses under Courses: a line down from the icon of the group, and a shorter line beside the courses of each section."""

    def __init__(self, on_section, on_course):
        super().__init__()
        self._on_section, self._on_course = on_section, on_course
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(0)
        self.spans = []                                   # (first row, last row) of each section, for its line
        self.course_buttons = {}
        self.sections = {}
        self.hover_opened = set()                         # the sections the mouse opened (they close again when it leaves the menu; a click keeps one open)

    def fill(self, current_course, page):
        while self.lay.count():
            item = self.lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self.spans, self.course_buttons, self.sections = [], {}, {}
        self.hover_opened = set()
        collapsed = set(settings.get_collapsed())
        for status in SECTIONS:
            items = crud.courses_by_status(status)
            if not items:
                continue
            head = QPushButton(status)
            head.setObjectName("navsec")
            head.setCursor(Qt.PointingHandCursor)
            head.setToolTip("click to fold or unfold this list")
            head.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
            head.clicked.connect(lambda _=False, s=status: self._on_section(s))
            head.setProperty("section", status)
            head.installEventFilter(self)                          # the mouse on the name opens a folded list
            arrow = QPushButton()                                  # the arrow beside the name: > while the list is folded, v while it is open
            arrow.setObjectName("navarrow")
            arrow.setCursor(Qt.PointingHandCursor)
            arrow.setToolTip("click to fold or unfold this list")
            arrow.setFixedSize(24, 24)
            arrow.setIcon(icons.icon("chev_right" if status in collapsed else "chev_down", SIDEBAR["muted"], 16))
            arrow.setIconSize(QSize(16, 16))
            arrow.clicked.connect(lambda _=False, s=status: self._on_section(s))
            arrow.setProperty("section", status)
            arrow.installEventFilter(self)
            row = QWidget()
            row.setFixedHeight(32)
            h = QHBoxLayout(row); h.setContentsMargins(47, 0, 8, 0); h.setSpacing(0)
            h.addWidget(head)
            h.addWidget(arrow)
            h.addStretch(1)
            self.lay.addWidget(row)
            body = QWidget()                                        # the courses of the section in a widget of their own, so that folding slides them shut and open
            bl = QVBoxLayout(body)
            bl.setContentsMargins(0, 0, 0, 0)
            bl.setSpacing(0)
            rows = []
            for c in items:
                b = QPushButton("  " + (crud.show_code(c["code"]) or c["name"]))
                b.setObjectName("navsub")
                b.setIcon(courseicon.icon(c.get("icon"), 22, SIDEBAR["text"]))
                b.setCursor(Qt.PointingHandCursor)
                b.setProperty("current", page == "Courses" and current_course == c["id"])
                b.setStyleSheet("padding-left: 14px;")
                b.clicked.connect(lambda _=False, cid=c["id"]: self._on_course(cid))
                r = QWidget()
                r.setFixedHeight(40)
                b.setMinimumHeight(36)
                hh = QHBoxLayout(r); hh.setContentsMargins(60, 0, 8, 0); hh.addWidget(b)
                bl.addWidget(r)
                rows.append(r)
                self.course_buttons[c["id"]] = b
            self.lay.addWidget(body)
            body.setVisible(status not in collapsed)
            self.sections[status] = (body, arrow)
            if rows:
                self.spans.append((body, rows[0], rows[-1]))
        self.updateGeometry()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Enter and obj.property("section"):
            self.hover_open(obj.property("section"))
        return super().eventFilter(obj, event)

    def hover_open(self, status):
        """The mouse is on the name of a folded section: its courses slide open (only while the mouse stays in the menu; the saved fold state is not changed)."""
        if status in set(settings.get_collapsed()) and status not in self.hover_opened and status in self.sections:
            self.hover_opened.add(status)
            self.toggle(status, True)

    def release_hover(self):
        """The mouse left the menu: the sections it opened fold again, unless a click has kept them open since."""
        folded = set(settings.get_collapsed())
        for status in self.hover_opened:
            if status in folded:
                self.toggle(status, False)
        self.hover_opened = set()

    def toggle(self, status, opened):
        """Fold or unfold one section: its arrow turns and its courses slide shut or open (the line beside them follows)."""
        got = self.sections.get(status)
        if got is None:
            return
        body, arrow = got
        arrow.setIcon(icons.icon("chev_down" if opened else "chev_right", SIDEBAR["muted"], 16))
        anim.slide(body, opened)
        a = getattr(body, "_sa_anim", None)
        if a is not None:
            a.valueChanged.connect(lambda _v: self.update())
            a.finished.connect(self.update)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setPen(QColor(SIDEBAR["line"]))
        p.drawLine(26, 2, 26, self.height() - 2)           # from the middle of the icon of Courses
        for body, first, last in self.spans:
            if body.isVisible():                                  # while a section slides, the line follows it
                top = first.mapTo(self, first.rect().topLeft()).y()
                bottom = min(last.mapTo(self, last.rect().bottomLeft()).y(), body.mapTo(self, body.rect().bottomLeft()).y())
                p.drawLine(51, top, 51, bottom)
        p.end()


class Sidebar(QFrame):
    navigate = Signal(str)
    course_chosen = Signal(int)
    rest_now = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(RAIL_W)
        self._width = RAIL_W
        self._anim = QPropertyAnimation(self, b"railWidth", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.page, self.course = "Home", None
        self.hover_courses = False                     # the mouse is on Courses: its list is open whatever page is shown
        self.inner = QWidget(self)
        outer = QVBoxLayout(self.inner)
        outer.setContentsMargins(10, 18, 10, 14)
        outer.setSpacing(4)
        self.buttons = {}
        scroll = QScrollArea()                       # the top of the menu scrolls when there are many courses; Rest Now and Settings stay at the bottom
        scroll.setObjectName("navscroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)       # the mouse wheel still scrolls
        body = _MenuBody()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(1, 1, 4, 1)                # room for the outline of the current item: the scroll area clips its last pixel row and column (more so at a fractional display scale)
        lay.setSpacing(4)
        for name in TOP:
            lay.addWidget(self._nav(name, lambda _=False, n=name: self._go(n)))
            if name == "Courses":
                self.courses = CourseList(self._fold, self._choose)
                self.courses.hide()
                lay.addWidget(self.courses)
        lay.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)
        lay = outer
        lay.addWidget(self._nav("Rest Now", lambda _=False: self.rest_now.emit(), tip="start an eye rest now: it counts as your eye rest and the 20-minute reminder starts again"))
        lay.addWidget(self._nav("Settings", lambda _=False: self._go("Settings")))
        self.set_current("Home", None)
        self.setProperty("rail", True)
        for b in self.buttons.values():                        # the closed rail: a button is as wide as its icon box (the outline of the current page closes around it)
            b.setMaximumWidth(RAIL_W - 20)
            b.installEventFilter(self)                         # the mouse on Courses opens its list, on any other item closes it again
        self.courses.hide()

    # ---- the width of the rail (grows while the mouse is over the menu) ----
    def _get_w(self):
        return self._width

    def _set_w(self, w):
        self._width = int(w)
        self.setFixedWidth(self._width)
        self._set_rail(self._width <= RAIL_W + 6)

    def _set_rail(self, rail):
        """While only the rail shows, the labels are transparent (the first letter of a label sits near the edge of the rail, more with a wider font) and the current item has no outline that the rail would cut off."""
        if bool(self.property("rail")) == rail:
            return
        self.setProperty("rail", rail)
        anim.slide(self.courses, self._courses_wanted() and not rail, animate=False)   # the list of courses is only in the open menu; a slide still running is stopped (it would show the list in the closed rail when it ends)
        for name, b in self.buttons.items():                     # the closed rail: a button is just as wide as its icon box, so the outline of the current page closes around it
            b.setMaximumWidth(RAIL_W - 20 if rail else 16777215)
        for w in [self] + self.findChildren(QWidget):
            _repolish(w)

    railWidth = Property(int, _get_w, _set_w)

    def _slide(self, w):
        self._anim.stop()
        self._anim.setStartValue(self._width)
        self._anim.setEndValue(w)
        self._anim.start()

    def enterEvent(self, e):
        self._slide(MENU_W)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.hover_courses = False
        self.courses.release_hover()
        self._slide(RAIL_W)
        super().leaveEvent(e)

    def _courses_wanted(self):
        """The list of courses is shown on the Courses page, and while the mouse is on Courses."""
        return self.page == "Courses" or self.hover_courses

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Enter and obj in self.buttons.values():
            self._hover(obj is self.buttons["Courses"])
        return super().eventFilter(obj, event)

    def _hover(self, on_courses):
        """The mouse came onto an item of the menu: Courses opens its list (it slides open), any other item closes a list that only the mouse had opened."""
        self.hover_courses = on_courses
        if self.property("rail"):
            return                                        # the menu is still opening: `_set_rail` shows the list when it is open
        if self._courses_wanted():
            if self.courses.isHidden():
                self.courses.fill(self.course, self.page)
                anim.slide(self.courses, True)
        elif not self.courses.isHidden():
            anim.slide(self.courses, False)

    def resizeEvent(self, e):
        self.inner.setGeometry(0, 0, MENU_W, self.height())
        super().resizeEvent(e)

    # ---- items ----
    def _nav(self, name, slot, tip=None):
        b = QPushButton("   " + name)
        b.setObjectName("nav")
        b.setIcon(icons.icon(name, SIDEBAR["text"], 24))
        b.setIconSize(QSize(24, 24))
        b.setCursor(Qt.PointingHandCursor)
        b.setStyleSheet("padding-left: 16px;")
        if tip:
            b.setToolTip(tip)
        b.clicked.connect(slot)
        self.buttons[name] = b
        return b

    def _go(self, name):
        self.navigate.emit(name)

    def _fold(self, status):
        collapsed = set(settings.get_collapsed())
        collapsed.symmetric_difference_update({status})
        settings.set_collapsed(collapsed)
        self.courses.toggle(status, status not in collapsed)

    def _choose(self, cid):
        self.course_chosen.emit(cid)

    def refresh_courses(self):
        self.courses.fill(self.course, self.page)

    def set_current(self, page, course_id):
        self.page, self.course = page, course_id
        for name, b in self.buttons.items():
            b.setProperty("current", name == page)
            _repolish(b)
        anim.slide(self.courses, self._courses_wanted() and not self.property("rail"), animate=False)
        if page == "Courses" or not self.courses.isHidden():
            self.courses.fill(course_id, page)
