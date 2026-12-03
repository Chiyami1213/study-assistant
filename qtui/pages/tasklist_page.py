"""The Task List (native): every task in one list, by course, grouped and sorted, with a check to mark it done (the homework or exam of Home follows), the time left and the cushion before the deadline.
Importing tasks from a syllabus or a calendar and the default estimates are in `qtui/import_dialogs.py` and `qtui/planner_dialogs.py`."""
from datetime import datetime, timezone

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDateTimeEdit, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton, QScrollArea, QStackedLayout, QToolButton, QVBoxLayout, QWidget)

from core import crud, settings
from planner import linkdone, service, session_store, store as planner_store, task_store, timeutil, track_store
from planner.models import PlannerError
from planner import tasklist as TL
from planner.tasks import CATEGORIES as TL_CATEGORIES
from qtui import anim, theme
from qtui.widgets import MenuChoice
from qtui.task_dialogs import TaskDialog
from planner import plan_grid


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


def _cushion_text(minutes):
    return ("+" if minutes > 0 else "") + plan_grid.fmt_minutes(minutes)


COLUMNS = [("Name", 5), ("Course/Activity", 2), ("Category", 2), ("Due", 2), ("Still Needed", 3), ("Cushion", 2)]     # the header and every row use the same stretch, so the columns line up
SORT_COLUMN = {"Title": "Name", "Course": "Course/Activity", "Category": "Category", "Due Date": "Due", "Time Left": "Still Needed", "Cushion": "Cushion"}


def _tint(color, alpha):
    from PySide6.QtGui import QColor
    c = QColor(color)
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {alpha})"


class NameCell(QWidget):
    """The name of a task: a click turns it into a box to type in; Enter or leaving the box saves the new name, Esc keeps the old one. `renamed(text)` is emitted only when the name really changed."""
    renamed = Signal(str)

    def __init__(self, text, done=False):
        super().__init__()
        self.text = text
        self.stack = QStackedLayout(self)
        self.stack.setContentsMargins(0, 0, 0, 0)
        self.label = QLabel(f"<s>{text}</s>" if done else text)
        self.label.setStyleSheet("font-size: 16px; font-weight: 700; background: transparent;" + (" opacity: 0.6;" if done else ""))
        self.label.setCursor(Qt.IBeamCursor)
        self.label.setToolTip("click to rename")
        self.label.mousePressEvent = lambda e: self.start()
        self.edit = QLineEdit(text)
        self.edit.setStyleSheet("font-size: 16px; font-weight: 700; padding: 4px 8px; min-height: 0;")
        self.edit.editingFinished.connect(self._finish)
        self.edit.installEventFilter(self)
        self.stack.addWidget(self.label)
        self.stack.addWidget(self.edit)
        self._open = False

    def start(self):
        self._open = True
        self.edit.setText(self.text)
        self.stack.setCurrentWidget(self.edit)
        self.edit.setFocus()
        self.edit.selectAll()

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj is self.edit and event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape:
            self._open = False                                            # Esc: keep the old name
            self.stack.setCurrentWidget(self.label)
            return True
        return False

    def _finish(self):
        if not self._open:
            return
        self._open = False
        new = self.edit.text().strip()
        self.stack.setCurrentWidget(self.label)
        if new and new != self.text:
            self.renamed.emit(new)


class EditCell(QWidget):
    """A box of a task row that is edited where it stands: a click shows `editor` in place of the text; Enter or leaving it saves (`committed(value)`), Esc keeps the old value.
    `read()` gives the editor's value; a pop-up of the editor (a list, a calendar) does not count as leaving it."""
    committed = Signal(object)

    def __init__(self, text, editor, read, tip="click to change"):
        super().__init__()
        self.editor, self.read = editor, read
        self.stack = QStackedLayout(self)
        self.stack.setContentsMargins(0, 0, 0, 0)
        self.label = QLabel(text)
        self.label.setCursor(Qt.PointingHandCursor)
        self.label.setToolTip(tip)
        self.label.mousePressEvent = lambda e: self.start()
        self.stack.addWidget(self.label)
        self.holder = QWidget()                                                # the editor keeps its own height in the middle of the row (it does not stretch to the row)
        hl = QVBoxLayout(self.holder)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addStretch(1)
        hl.addWidget(editor)
        hl.addStretch(1)
        self.stack.addWidget(self.holder)
        editor.setFixedHeight(34)
        editor.setStyleSheet("padding: 2px 8px; min-height: 0;")
        editor.installEventFilter(self)
        self._open = False

    def start(self):
        self._open = True
        self.stack.setCurrentWidget(self.holder)
        self.editor.setFocus()
        if isinstance(self.editor, QLineEdit):
            self.editor.selectAll()

    def close_editor(self, save):
        if not self._open:
            return
        self._open = False
        self.stack.setCurrentWidget(self.label)
        if save:
            self.committed.emit(self.read())

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj is not self.editor or not self._open:
            return False
        if event.type() == QEvent.KeyPress:
            if event.key() == Qt.Key_Escape:
                self.close_editor(False)
                return True
            if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not isinstance(self.editor, QComboBox):
                self.close_editor(True)
                return True
        if event.type() == QEvent.FocusOut and event.reason() != Qt.PopupFocusReason:
            self.close_editor(not isinstance(self.editor, QComboBox))            # leaving a typed box saves it; leaving an open list does not change anything
        return False


def parse_minutes(text):
    """'2h 30m', '2 h 30 min', '1.5h', '90' (minutes), '2:30' -> minutes; None when it is not a length of time."""
    import re
    s = text.strip().lower().replace("hours", "h").replace("hour", "h").replace("hrs", "h").replace("minutes", "m").replace("min", "m")
    if not s:
        return None
    m = re.fullmatch(r"(\d+):(\d{1,2})", s)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    m = re.fullmatch(r"(?:(\d+(?:\.\d+)?)\s*h)?\s*(?:(\d+)\s*m?)?", s)
    if not m or not (m.group(1) or m.group(2)):
        return None
    return int(round(float(m.group(1) or 0) * 60)) + int(m.group(2) or 0)


class SideRow(QPushButton):
    """One entry of the list on the left: All Tasks, a course in its color with the number of its open tasks in a round badge, or Other."""

    def __init__(self, key, text, count, color, colors):
        super().__init__()
        self.key = key
        self.setCursor(Qt.PointingHandCursor)
        self.setObjectName("sidebtn")
        h = QHBoxLayout(self)
        h.setContentsMargins(14, 0, 12, 0)
        label = QLabel(text)
        label.setAttribute(Qt.WA_TransparentForMouseEvents)
        label.setStyleSheet(f"font-size: 16px; font-weight: 700; color: {color or colors['text']}; background: transparent;")
        h.addWidget(label, 1)
        if count is not None:
            badge = QLabel(str(count))
            badge.setAttribute(Qt.WA_TransparentForMouseEvents)
            badge.setAlignment(Qt.AlignCenter)
            badge.setFixedSize(24, 24)
            base = color or colors["text"]
            badge.setStyleSheet(f"background: {_tint(base, 0.22)}; color: {base}; border-radius: 12px; font-size: 12px; font-weight: 700;")
            h.addWidget(badge)
        self.setFixedHeight(42)

    def set_chosen(self, chosen):
        self.setProperty("chosen", chosen)
        self.style().unpolish(self)
        self.style().polish(self)


class TaskListPage(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        self.which = "all"
        self.group, self.sort, self.desc, self.query = "None", "Due Date", False, ""
        self.open_done = False
        self.folded = set()
        self.bodies, self.arrows = {}, {}
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(18)
        self.side_scroll = QScrollArea()                                    # the courses on the left, as in Shovel: All Tasks, then each course in its own color with its count
        self.side_scroll.setWidgetResizable(True)
        self.side_scroll.setFrameShape(QFrame.NoFrame)
        self.side_scroll.setFixedWidth(250)
        self.side_body = QWidget()
        self.side_body.setObjectName("page")
        self.side_lay = QVBoxLayout(self.side_body)
        self.side_lay.setContentsMargins(0, 0, 6, 0)
        self.side_lay.setSpacing(2)
        self.side_scroll.setWidget(self.side_body)
        root.addWidget(self.side_scroll)
        main = QVBoxLayout()
        main.setSpacing(8)
        head = QHBoxLayout()
        head.setSpacing(14)
        self.title = QLabel()
        self.title.setObjectName("h1")
        head.addWidget(self.title)
        add = QPushButton("+ Add New Task")
        add.setObjectName("linkbtn")
        add.setCursor(Qt.PointingHandCursor)
        add.clicked.connect(self.add_task)
        head.addWidget(add, 0, Qt.AlignVCenter)
        head.addStretch(1)
        self.group_box = MenuChoice("Group By", [("All" if g == "None" else g, g) for g in TL.GROUPS], self.group)
        self.group_box.changed.connect(lambda k: self._set("group", k))
        self.sort_box = MenuChoice("Sort By", [(sname, sname) for sname in TL.SORTS], self.sort)
        self.sort_box.changed.connect(lambda k: self._set("sort", k))
        self.desc_btn = QPushButton("↑")
        self.desc_btn.setFixedWidth(40)
        self.desc_btn.setToolTip("reverse the order")
        self.desc_btn.clicked.connect(self._reverse)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search Tasks")
        self.search.setFixedWidth(180)
        self.search.textChanged.connect(lambda t: self._set("query", t))
        more = QToolButton()
        more.setText("Import and Defaults")
        more.setProperty("tour", "tk_import")
        more.setPopupMode(QToolButton.InstantPopup)
        more.setCursor(Qt.PointingHandCursor)
        more.setStyleSheet("QToolButton { border: 1px solid rgba(128,128,128,0.5); border-radius: 8px; padding: 7px 16px; } QToolButton::menu-indicator { image: none; }")
        menu = QMenu(more)
        menu.addAction("Import From Syllabus…", self.import_syllabus)
        menu.addAction("Import From Calendar…", self.import_calendar)
        menu.addSeparator()
        menu.addAction("Default Estimates…", self.default_estimates)
        more.setMenu(menu)
        head.setSpacing(8)
        for w in (self.group_box, self.sort_box, self.desc_btn, self.search, more):                # the controls are in the row of the title
            head.addWidget(w)
        main.addLayout(head)
        self.header = QFrame()                                              # the names of the columns above the rows
        self.header.setObjectName("thead")
        self.header_lay = QHBoxLayout(self.header)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.body = QWidget()
        self.body.setObjectName("page")
        self.lay = QVBoxLayout(self.body)
        self.lay.setContentsMargins(0, 0, 14, 0)
        self.lay.setSpacing(0)
        self.scroll.setWidget(self.body)
        main.addWidget(self.scroll, 1)
        root.addLayout(main, 1)
        self._filling = False

    @staticmethod
    def _fmt_due(due, tz):
        if due is None:
            return "No due date"
        local = timeutil.to_local(due, tz)
        return f"{local:%b} {local.day}" + ("" if (local.hour, local.minute) == (23, 59) else f", {settings.fmt_clock(local.hour, local.minute)}")

    def _set(self, name, value):
        if self._filling:
            return
        setattr(self, name, value)
        self.refresh()

    def _reverse(self):
        self.desc = not self.desc
        self.refresh()

    def _pick(self, key):
        self.which = key
        self.refresh()

    def _term_courses(self, courses):
        term = settings.get_active_term()
        active = {cid: c for cid, c in courses.items() if crud.course_status(c) == "Active"}
        named = {cid: c for cid, c in active.items() if term and (c.get("semester") or "").strip().lower() == term["name"].strip().lower()}
        return named or active

    def _fill_side(self, shown_courses, open_tasks, colors):
        _clear(self.side_lay)
        rows = [("all", "All Tasks", None, None)]
        rows += [(f"course:{cid}", crud.show_code(c["code"]) or c["name"], sum(1 for t in open_tasks if t.course_id == cid), crud.course_color(c)) for cid, c in shown_courses.items()]
        rows.append(("personal", "Other", sum(1 for t in open_tasks if t.personal or t.course_id is None), None))
        if self.which not in [r[0] for r in rows]:
            self.which = "all"
        for n, (key, text, count, color) in enumerate(rows):
            if n == 1 or key == "personal":
                lab = QLabel("Courses" if n == 1 else "Personal")
                lab.setStyleSheet("font-size: 14px; font-weight: 700; padding: 14px 14px 4px 14px; background: transparent;")
                self.side_lay.addWidget(lab)
            row = SideRow(key, text, count, color, colors)
            row.clicked.connect(lambda _=False, k=key: self._pick(k))
            row.set_chosen(key == self.which)
            self.side_lay.addWidget(row)
        self.side_lay.addStretch(1)

    def _fill_header(self, colors):
        _clear(self.header_lay)
        self.header_lay.setContentsMargins(12, 0, 12, 0)
        self.header_lay.addSpacing(34)
        column = SORT_COLUMN.get(self.sort)
        for label, stretch in COLUMNS:
            arrow = (" ↓" if self.desc else " ↑") if label == column else ""
            lab = QLabel(label + arrow)
            lab.setStyleSheet("font-size: 14px; font-weight: 700; background: transparent;")
            self.header_lay.addWidget(lab, stretch)
        self.header_lay.addSpacing(30)
        self.header.setFixedHeight(40)

    def refresh(self):
        from qtui.widgets import page_colors
        colors = page_colors()
        courses = {c["id"]: c for c in crud.list_courses(section=None)}
        shown_courses = self._term_courses(courses)
        tasks = task_store.list_tasks()
        open_tasks = [t for t in tasks if not t.is_done]
        prefs = settings.get_block_colors()
        self._filling = True
        self._fill_side(shown_courses, open_tasks, colors)
        self.group_box.set_key(self.group)
        self.sort_box.set_key(self.sort)
        self.desc_btn.setText("↓" if self.desc else "↑")
        self._filling = False
        course_id = int(self.which.split(":")[1]) if self.which.startswith("course:") else None
        self.title.setText("Other" if self.which == "personal" else (crud.show_code(courses[course_id]["code"]) or courses[course_id]["name"]) if course_id else "All Tasks")
        try:
            report = service.cushion_report()
        except Exception:
            report = None
        cushions = {c.task_id: c for c in report.items} if report else {}
        tz = planner_store.get_term().zone
        now = datetime.now(timezone.utc)
        sessions = session_store.list_sessions()
        shown = TL.sort_tasks(TL.filter_tasks(tasks, courses, self.which, self.query, False), self.sort, self.desc, courses, {k: v.cushion_minutes for k, v in cushions.items()})
        finished = TL.sort_tasks([t for t in TL.filter_tasks(tasks, courses, self.which, self.query, True) if t.is_done], "Due Date", True, courses)
        self.header.setParent(None)                                          # _clear would delete it with the rows
        _clear(self.lay)
        self.bodies, self.arrows = {}, {}
        self._fill_header(colors)
        if not shown and not finished:
            self.lay.addWidget(QLabel("No tasks here. Add one with + Add New Task, or read them from a course syllabus with Import and Defaults." if not tasks else "No task matches."))
        else:
            self.lay.addWidget(self.header)
        for heading, rows in TL.group_tasks(shown, self.group, courses, tz, timeutil.local_day(now, tz)):
            name = heading or "All"
            self.lay.addWidget(self._group_chip(name, len(rows)))
            self._group_body(name, rows, name not in self.folded, courses, prefs, cushions, sessions, tz, now)
        if finished:
            self.lay.addWidget(self._group_chip("Completed", len(finished), folded=not self.open_done))
            self._group_body("Completed", finished, self.open_done, courses, prefs, cushions, sessions, tz, now)
        self.lay.addStretch(1)

    def _group_body(self, name, rows, opened, courses, prefs, cushions, sessions, tz, now):
        """The rows of a group in a widget of their own, so that folding can slide them shut and open."""
        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(0)
        for t in rows:
            bl.addWidget(self._row(t, courses, prefs, cushions, sessions, tz, now))
        body.setVisible(opened)
        self.bodies[name] = body
        self.lay.addWidget(body)

    def _group_chip(self, name, count, folded=None):
        """The heading of a group: an arrow, its name and its number of tasks, in a soft rounded box; a click folds the group."""
        folded = name in self.folded if folded is None else folded
        from qtui import icons
        arrow = QPushButton()                                                # the arrow stands apart from the name, as in Shovel
        arrow.setObjectName("navarrow")
        arrow.setIcon(icons.themed("chev_right" if folded else "chev_down", 18))
        arrow.setFixedSize(30, 30)
        arrow.setCursor(Qt.PointingHandCursor)
        arrow.setToolTip("shows or hides the tasks of this group")
        arrow.clicked.connect(lambda _=False, k=name: self._fold(k))
        self.arrows[name] = arrow
        chip = QPushButton(f"{name} ({count} task{'s' if count != 1 else ''})")
        chip.setObjectName("groupchip")
        chip.setCursor(Qt.PointingHandCursor)
        chip.clicked.connect(lambda _=False, k=name: self._fold(k))
        wrap = QWidget()
        h = QHBoxLayout(wrap)
        h.setContentsMargins(0, 10, 0, 6)
        h.setSpacing(8)
        h.addWidget(arrow)
        h.addWidget(chip)
        if name != "Completed":
            plus = QPushButton()                                             # a new task, beside the name of the group
            plus.setObjectName("navarrow")
            plus.setIcon(icons.themed("plus", 20))
            plus.setFixedSize(32, 32)
            plus.setCursor(Qt.PointingHandCursor)
            plus.setToolTip("add a new task")
            plus.clicked.connect(self.add_task)
            h.addWidget(plus)
        h.addStretch(1)
        return wrap

    def _fold(self, key):
        if key == "Completed":
            self.open_done = not self.open_done
        elif key in self.folded:
            self.folded.discard(key)
        else:
            self.folded.add(key)
        opened = self.open_done if key == "Completed" else key not in self.folded
        body, arrow = self.bodies.get(key), self.arrows.get(key)
        if body is None or arrow is None:
            self.refresh()
            return
        from qtui import icons
        arrow.setIcon(icons.themed("chev_down" if opened else "chev_right", 18))
        anim.slide(body, opened)

    def _toggle_done(self):
        self.open_done = not self.open_done
        self.refresh()

    def _row(self, t, courses, prefs, cushions, sessions, tz, now):
        frame = QFrame()
        frame.setObjectName("trow")
        h = QHBoxLayout(frame)
        h.setContentsMargins(12, 0, 12, 0)
        color = prefs.get(f"task:{t.id}") or (crud.course_color(courses[t.course_id]) if t.course_id in courses else "#6b7280")
        box = QCheckBox()                                                    # a round check in the color of the course
        box.setChecked(t.is_done)
        box.setToolTip("open it again" if t.is_done else "mark it done")
        box.setStyleSheet(f"QCheckBox::indicator {{ width: 20px; height: 20px; border-radius: 12px; border: 2px solid {color}; background: transparent; }}"
                          f"QCheckBox::indicator:checked {{ background: {color}; }} QCheckBox::indicator:hover {{ background: {_tint(color, 0.25)}; }}")
        box.toggled.connect(lambda on, task=t: self._done(task, on))
        box.setFixedWidth(34)
        h.addWidget(box)
        title = NameCell(t.title, t.is_done)
        title.renamed.connect(lambda name, task=t: self._rename(task, name))
        h.addWidget(title, COLUMNS[0][1])
        course = QLabel(TL.course_label(courses, t) or "-")
        course.setStyleSheet(f"font-size: 15px; font-weight: 600; color: {color}; background: transparent;")
        h.addWidget(course, COLUMNS[1][1])
        h.addWidget(self._category_cell(t), COLUMNS[2][1])
        h.addWidget(self._due_cell(t, tz), COLUMNS[3][1])
        planned = sum(s.minutes for s in sessions if s.task_id == t.id and s.end > now)
        left = (plan_grid.fmt_minutes(t.remaining_minutes) if t.remaining_minutes else "0 min") + " left"
        need = self._need_cell(t, left)
        if planned or t.logged_minutes:
            need.label.setToolTip("click to change · " + (f"{plan_grid.fmt_minutes(planned)} planned" if planned else "") + (" · " if planned and t.logged_minutes else "") + (f"{plan_grid.fmt_minutes(t.logged_minutes)} used" if t.logged_minutes else ""))
        h.addWidget(need, COLUMNS[4][1])
        c = cushions.get(t.id)
        if c is not None and not t.is_done:
            pill = QLabel(_cushion_text(c.cushion_minutes))
            pill.setAlignment(Qt.AlignCenter)
            pill.setFixedHeight(24)
            tone = theme.cushion(c.level)
            pill.setStyleSheet(f"background: {tone}; color: {theme.text_on(tone)}; border-radius: 12px; padding: 0 12px; font-size: 13px; font-weight: 700;")
            pill.setToolTip("the free time left before the deadline, after the work that is due by then")
            cell = QWidget()
            cl = QHBoxLayout(cell)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.addWidget(pill)
            cl.addStretch(1)
            h.addWidget(cell, COLUMNS[5][1])
        else:
            h.addWidget(QLabel(f"{t.start_ahead_days} days ahead" if t.start_ahead_days is not None else ""), COLUMNS[5][1])
        menu = QToolButton()
        menu.setText("···")
        menu.setPopupMode(QToolButton.InstantPopup)
        menu.setFixedWidth(30)
        menu.setStyleSheet("QToolButton { border: none; background: transparent; font-size: 16px; } QToolButton::menu-indicator { image: none; }")
        pop = QMenu(menu)
        pop.addAction("Edit Task…", lambda task=t: self.edit_task(task.id))
        start = pop.addAction("Start Timer", lambda task=t: self.start_timer(task.id))
        start.setEnabled(track_store.running_timer() is None and not t.is_done)
        pop.addAction("Log Time…", lambda task=t: self.log_time(task.id))
        if planned:
            pop.addAction("Remove Planned Sessions", lambda task=t: self._unplan(task.id))
        pop.addAction("Delete Task…", lambda task=t: self.delete_task(task))
        menu.setMenu(pop)
        h.addWidget(menu)
        frame.setFixedHeight(58)
        return frame

    # ---- the boxes of a row that are edited in place
    def _category_cell(self, t):
        box = QComboBox()
        box.addItems(list(TL_CATEGORIES))
        box.setCurrentText(t.category)
        cell = EditCell(t.category or "-", box, box.currentText, "click to change the category")
        box.activated.connect(lambda _=0: cell.close_editor(True))
        cell.committed.connect(lambda v, task=t: self._edit(task, category=v) if v != task.category else None)
        return cell

    def _due_cell(self, t, tz):
        from PySide6.QtCore import QDate, QDateTime, QTime
        from qtui.widgets import pick_date
        local = timeutil.to_local(t.due, tz) if t.due else None
        box = QDateTimeEdit(QDateTime(QDate(local.year, local.month, local.day), QTime(local.hour, local.minute)) if local else QDateTime.currentDateTime().addDays(7))
        box.setDisplayFormat("MMM d, " + settings.qt_time_format())
        pick_date(box)

        def read():
            d, tm = box.date().toPython(), box.time().toPython()
            return timeutil.to_utc(d, tm, tz)
        cell = EditCell(self._fmt_due(t.due, tz), box, read, "click to change the due date and time")
        cell.committed.connect(lambda v, task=t: self._edit(task, due=v) if v != task.due else None)
        return cell

    def _need_cell(self, t, left):
        box = QLineEdit(plan_grid.fmt_minutes(t.remaining_minutes) if t.remaining_minutes else "0 min")
        box.setPlaceholderText("2 h 30 min")
        cell = EditCell(left, box, box.text, "click to change how long is still needed")

        def commit(text, task=t):
            minutes = parse_minutes(text)
            if minutes is None or minutes <= 0:
                self.say_problem("Type a time such as 2 h 30 min, 1.5 h or 90.")
                return
            if minutes != task.remaining_minutes:
                self._edit(task, estimate=task.logged_minutes + minutes)               # the time still needed is the estimate less what was used
        cell.committed.connect(commit)
        return cell

    def say_problem(self, text):
        QMessageBox.information(self.window(), "Task", text)

    def _edit(self, task, **fields):
        try:
            task_store.update_task(task.id, **fields)
        except PlannerError as e:
            self.say_problem(str(e))
            return
        self.refresh()
        self.changed.emit()

    def _rename(self, task, name):
        task_store.update_task(task.id, title=name)
        self.refresh()
        self.changed.emit()

    def _done(self, task, on):
        task_store.set_done(task.id, on)
        linkdone.from_task(task, on)
        self.refresh()
        self.changed.emit()

    def add_task(self):
        course = int(self.which.split(":")[1]) if self.which.startswith("course:") else None
        if TaskDialog(None, course, self.which == "personal", self.window()).exec():
            self.refresh()
            self.changed.emit()

    def edit_task(self, task_id):
        if TaskDialog(task_id, None, False, self.window()).exec():
            self.refresh()
            self.changed.emit()

    def delete_task(self, task):
        if QMessageBox.question(self.window(), "Delete Task", f"Delete “{task.title}”? Its planned study sessions go with it.") == QMessageBox.Yes:
            task_store.delete_task(task.id)
            self.refresh()
            self.changed.emit()

    def start_timer(self, task_id):
        try:
            service.start_timer(task_id)
        except PlannerError as e:
            QMessageBox.warning(self.window(), "Timer", str(e))
            return
        self.refresh()
        self.changed.emit()

    def log_time(self, task_id):
        from qtui.planner_dialogs import LogTimeDialog
        dlg = LogTimeDialog(task_id, self.window())
        dlg.exec()
        if dlg.changed:
            self.refresh()
            self.changed.emit()

    def import_syllabus(self):
        from qtui.import_dialogs import SyllabusImportDialog
        dlg = SyllabusImportDialog(self.window())
        dlg.exec()
        if dlg.changed:
            self.refresh()
            self.changed.emit()

    def import_calendar(self):
        from qtui.import_dialogs import CalendarImportDialog
        dlg = CalendarImportDialog(self.window())
        dlg.exec()
        if dlg.changed:
            self.refresh()
            self.changed.emit()

    def default_estimates(self):
        from qtui.planner_dialogs import DefaultsDialog
        DefaultsDialog(self.window()).exec()

    def _unplan(self, task_id):
        service.unplan_task(task_id)
        self.refresh()
        self.changed.emit()
