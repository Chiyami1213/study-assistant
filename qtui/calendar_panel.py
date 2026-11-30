"""The blocks on the left of the Calendar (native): the Custom Event block, the courses of the active term, the activities, the other courses (folded) and the hidden ones. A block is dragged onto the grid
(a course or an activity becomes a weekly time, the Custom Event opens the new-event form); the menu of a block has details, rename (a double-click too), change color, hide and delete, and moves it up or down
in the list. What the user did with the blocks is kept in the settings file, as the classic panel kept it (`calendar_blocks`)."""
from PySide6.QtCore import QMimeData, QPoint, Qt, Signal
from PySide6.QtGui import QColor, QDrag
from PySide6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QMenu, QPushButton, QScrollArea, QToolButton, QVBoxLayout, QWidget

from core import crud, settings
from qtui import anim
from planner import actions as A
from planner import commit_store
from planner import plan_grid

MIME = "application/x-study-assistant-block"


class BlockItem(QFrame):
    """One block: a colored edge, its name, and the ⋯ menu; it can be dragged onto the grid."""

    def __init__(self, panel, ref, label, color, draggable=True, hidden=False):
        super().__init__()
        self.panel, self.ref, self.draggable = panel, ref, draggable and not hidden
        self.setObjectName("block")
        c = QColor(color)
        self.setStyleSheet(f"QFrame#block {{ border: 1px solid rgba(128,128,128,0.3); border-left: 4px solid {color}; border-radius: 8px; background: rgba({c.red()}, {c.green()}, {c.blue()}, 0.17); }}")
        self.setCursor(Qt.OpenHandCursor if self.draggable else Qt.ArrowCursor)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 4, 4, 4)
        self.name = QLabel(label)
        self.name.setStyleSheet("font-weight: 700; background: transparent; border: none;")
        self.name.setToolTip("double-click to rename" if ref != "event:0" else "drag it onto the calendar to add an event of your own")
        lay.addWidget(self.name, 1)
        self.press = None
        if ref == "event:0":
            return
        if hidden:
            show = QPushButton("Show")
            show.setToolTip("show it in the panel again")
            show.clicked.connect(lambda: panel.act("show", ref))
            lay.addWidget(show)
            return
        more = QToolButton()
        more.setText("⋯")
        more.setToolTip("more")
        more.setPopupMode(QToolButton.InstantPopup)
        more.setStyleSheet("QToolButton { border: none; background: transparent; font-size: 16px; } QToolButton::menu-indicator { image: none; }")
        menu = QMenu(more)
        for text, action in (("Details…", "details"), ("Rename…", "rename"), ("Change Color…", "color"), ("Hide", "hide")):
            menu.addAction(text, lambda a=action: panel.act(a, ref))
        menu.addSeparator()
        menu.addAction("Move Up", lambda: panel.act("up", ref))
        menu.addAction("Move Down", lambda: panel.act("down", ref))
        menu.addSeparator()
        menu.addAction("Delete…", lambda: panel.act("delete", ref))
        more.setMenu(menu)
        lay.addWidget(more)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.press = e.position().toPoint()

    def mouseMoveEvent(self, e):
        if not (self.draggable and self.press is not None and e.buttons() & Qt.LeftButton):
            return
        if (e.position().toPoint() - self.press).manhattanLength() < QApplication.startDragDistance():
            return
        self.press = None
        drag = QDrag(self)
        data = QMimeData()
        data.setText(self.ref)
        data.setData(MIME, self.ref.encode())
        drag.setMimeData(data)
        drag.setPixmap(self.grab())
        drag.setHotSpot(QPoint(20, 12))
        drag.exec(Qt.CopyAction)

    def mouseReleaseEvent(self, e):
        self.press = None

    def mouseDoubleClickEvent(self, e):
        if self.ref != "event:0" and not self.ref.endswith(":hidden"):
            self.panel.act("rename", self.ref)


class Fold(QWidget):
    """A heading with a list that opens and closes (Other Courses, Hidden)."""

    def __init__(self, title, items, open_=False):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.title, self.body = title, QWidget()
        bl = QVBoxLayout(self.body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(4)
        for w in items:
            bl.addWidget(w)
        self.head = QPushButton()
        self.head.setStyleSheet("QPushButton { border: none; background: transparent; text-align: left; font-weight: 700; padding: 4px 0; }")
        self.head.setCursor(Qt.PointingHandCursor)
        self.head.clicked.connect(self._toggle)
        self.body.setVisible(open_)
        self._text()
        lay.addWidget(self.head)
        lay.addWidget(self.body)

    def _text(self):
        self.head.setText(f"{'▾' if anim.is_open(self.body) else '▸'}  {self.title}")

    def _toggle(self):
        anim.slide(self.body, not anim.is_open(self.body))
        self._text()


class BlocksPanel(QWidget):
    changed = Signal()                       # something about the blocks changed (the Calendar draws again)
    course_requested = Signal(int)
    message = Signal(str)
    add_task = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 6, 0)
        root.setSpacing(6)
        top = QHBoxLayout()
        task, act = QPushButton("+ Task"), QPushButton("+ Activity")
        task.clicked.connect(self.add_task.emit)
        act.clicked.connect(self._add_activity)
        top.addWidget(task)
        top.addWidget(act)
        root.addLayout(top)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.body = QWidget()
        self.body.setObjectName("page")
        self.lay = QVBoxLayout(self.body)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(5)
        self.scroll.setWidget(self.body)
        root.addWidget(self.scroll, 1)
        self.refresh()

    # ---------------------------------------------------------------- drawing
    def _head(self, text):
        lab = QLabel(text)
        lab.setObjectName("muted")
        lab.setStyleSheet("font-weight: 700; padding-top: 8px;")
        return lab

    def refresh(self):
        while self.lay.count():
            item = self.lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        courses = A._courses()
        term = settings.get_active_term()
        term_name = term["name"] if term else None
        hidden, names, colors, order = settings.get_hidden_blocks(), settings.get_block_names(), settings.get_block_colors(), settings.get_block_order()
        activities = A.in_saved_order(commit_store.list_activities(), lambda a: f"activity:{a['id']}", order)
        in_term = dict(A.in_saved_order(list(A.term_courses(courses, term_name).items()), lambda kv: f"course:{kv[0]}", order))
        self.lay.addWidget(BlockItem(self, "event:0", "Custom Event", "#4c8dff"))

        def course_block(c, is_hidden=False):
            ref = f"course:{c['id']}"
            return BlockItem(self, ref, names.get(ref) or crud.show_code(c["code"]) or c["name"], colors.get(ref) or crud.course_color(c), hidden=is_hidden)

        self.lay.addWidget(self._head("Courses" + (f" · {term_name}" if term_name else "")))
        shown = [course_block(c) for cid, c in in_term.items() if f"course:{cid}" not in hidden]
        for w in shown:
            self.lay.addWidget(w)
        if not shown:
            self.lay.addWidget(QLabel("No active courses."))
        acts = [a for a in activities if f"activity:{a['id']}" not in hidden]
        if acts:
            self.lay.addWidget(self._head("Activities"))
            for a in acts:
                ref = f"activity:{a['id']}"
                self.lay.addWidget(BlockItem(self, ref, names.get(ref) or a["name"], colors.get(ref) or a["color"] or plan_grid.ACTIVITY_COLOR))
        others = A.in_saved_order([c for cid, c in courses.items() if cid not in in_term and crud.course_status(c) == "Active" and f"course:{cid}" not in hidden], lambda c: f"course:{c['id']}", order)
        if others:
            self.lay.addWidget(Fold(f"Other Courses ({len(others)})", [course_block(c) for c in others]))
        gone = []
        for ref in sorted(hidden):
            kind, _, raw = ref.partition(":")
            if kind == "course" and raw.isdigit() and int(raw) in courses:
                gone.append(course_block(courses[int(raw)], True))
            elif kind == "activity":
                a = next((x for x in activities if f"activity:{x['id']}" == ref), None)
                if a:
                    gone.append(BlockItem(self, ref, a["name"], a["color"] or plan_grid.ACTIVITY_COLOR, hidden=True))
        if gone:
            self.lay.addWidget(Fold(f"Hidden ({len(gone)})", gone))
        self.lay.addStretch(1)

    # ---------------------------------------------------------------- the menu of a block
    def _add_activity(self):
        from qtui.planner_dialogs import ActivityDialog
        dlg = ActivityDialog(self.window())
        if dlg.exec() and dlg.changed:
            self.refresh()
            self.changed.emit()

    def _order_refs(self):
        courses = A._courses()
        term = settings.get_active_term()
        order = settings.get_block_order()
        hidden = settings.get_hidden_blocks()
        in_term = [f"course:{cid}" for cid, _c in A.in_saved_order(list(A.term_courses(courses, term["name"] if term else None).items()), lambda kv: f"course:{kv[0]}", order)]
        acts = [f"activity:{a['id']}" for a in A.in_saved_order(commit_store.list_activities(), lambda a: f"activity:{a['id']}", order)]
        return [r for r in in_term if r not in hidden], [r for r in acts if r not in hidden]

    def act(self, action, ref):
        from qtui import planner_dialogs as PD
        try:
            A._ref(ref)
        except ValueError:
            self.message.emit("That block could not be found.")
            return
        changed = False
        if action == "hide":
            A.hide_block(ref, True)
            self.message.emit("Hidden. It is in the Hidden section at the bottom of the panel.")
            changed = True
        elif action == "show":
            A.hide_block(ref, False)
            changed = True
        elif action in ("up", "down"):
            courses, acts = self._order_refs()
            group = courses if ref in courses else acts
            if ref in group:
                i = group.index(ref)
                j = i - 1 if action == "up" else i + 1
                if 0 <= j < len(group):
                    group[i], group[j] = group[j], group[i]
                    settings.set_block_order(courses + acts)
                    changed = True
        elif action == "details":
            dlg = PD.BlockDetailsDialog(ref, self.window())
            dlg.exec()
            if dlg.open_course:
                self.course_requested.emit(dlg.open_course)
        elif action == "rename":
            dlg = PD.RenameDialog(ref, self.window())
            dlg.exec()
            changed = dlg.changed
        elif action == "color":
            dlg = PD.ColorBlockDialog(ref, self.window())
            dlg.exec()
            changed = dlg.changed
        elif action == "delete":
            changed = PD.delete_block_dialog(self.window(), ref)
        if changed:
            self.refresh()
            self.changed.emit()
