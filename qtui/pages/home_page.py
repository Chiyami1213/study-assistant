"""Home (native): the getting-started checklist of a new student, the week of the term, the countdown tiles of the exams, the progress of each course, the work that is due next (a check marks it
done, in the Task List too) and what was completed lately. The checklist starts the guided tour (`qtui/tour.py`)."""
from datetime import date

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QSizePolicy, QLabel, QMessageBox, QProgressBar, QPushButton, QScrollArea, QToolButton, QVBoxLayout, QWidget

from core import crud, settings
from library import homedata as hd
from qtui import anim, icons
from qtui.flow import FlowLayout
from study import tutorialdata as TD

PILL = {"late": "#d64545", "open": "#3b82f6"}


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


class HomePage(QWidget):
    course_requested = Signal(int)
    tutorial_requested = Signal(object)                    # the step of the checklist to start the tour from, or None for the welcome
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        self.open_completed = False
        root = QVBoxLayout(self)
        root.setContentsMargins(40, 76, 40, 16)
        top = QHBoxLayout()
        title = QLabel("Home")
        title.setObjectName("h1")
        top.addWidget(title)
        top.addStretch(1)
        self.tut = QPushButton("Show the Tutorial")
        self.tut.setToolTip("the getting-started checklist and the guided tour")
        self.tut.clicked.connect(self._reopen_tutorial)
        top.addWidget(self.tut)
        from qtui.page_settings import gear_button
        self.gear = gear_button(self.open_settings, "home settings: when the exam countdown tiles start")
        top.addWidget(self.gear)
        root.addLayout(top)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)        # the page fits its width: a long line wraps or is cut, the page never scrolls sideways
        self.body = QWidget()
        self.body.setObjectName("page")
        self.lay = QVBoxLayout(self.body)
        self.lay.setContentsMargins(0, 0, 14, 0)
        self.lay.setSpacing(10)
        self.scroll.setWidget(self.body)
        root.addWidget(self.scroll, 1)
        self.refresh()

    def _h(self, text):
        lab = QLabel(text)
        lab.setObjectName("h2")
        return lab

    def open_settings(self):
        """The gear: Home Settings (qtui/page_settings.py); Home is drawn again with them."""
        from qtui import theme
        from qtui.page_settings import HomeSettingsDialog
        HomeSettingsDialog(theme.colors(), self.window()).exec()
        self.refresh()

    def _reopen_tutorial(self):
        settings.set_tutorial(mode="active", welcomed=True)
        self.refresh()

    def _welcome_when_ready(self, tries=0):
        """The welcome box waits until the window is on the screen and the loading screen (always on top) has gone: Home is drawn while the window is still being made, and a box opened then
        would sit behind the loading screen, with nothing to click."""
        from PySide6.QtWidgets import QApplication
        splash = any(w.isVisible() and (w.windowFlags() & Qt.SplashScreen) == Qt.SplashScreen for w in QApplication.topLevelWidgets())
        if self.window().isVisible() and not splash:
            QTimer.singleShot(300, self._welcome)
        elif tries < 600:                                                 # at most about two minutes
            QTimer.singleShot(200, lambda: self._welcome_when_ready(tries + 1))

    def _welcome(self):
        box = QMessageBox(self.window())
        box.setWindowTitle("Welcome to Study Assistant")
        box.setText("Study Assistant keeps your courses, files, notes, homework and study schedule in one place. A short guided tour shows you where to click for the first things to do; "
                    "it takes a few minutes, and the checklist on this page ticks each step off when you have done it.\n\nYou can skip it now and start it again later from Home or Settings > Help.")
        start = box.addButton("Start the Tour", QMessageBox.AcceptRole)
        skip = box.addButton("Skip the Tutorial", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is start:
            self.tutorial_requested.emit(None)
        elif box.clickedButton() is skip:
            settings.set_tutorial(mode="dismissed")
            self.refresh()

    def _checklist(self):
        """The getting-started checklist: a chain of seven steps with a tick for each one that is done (counted from the student's own data), and a Show Me button for each."""
        state = TD.ensure_state()
        self.tut.setVisible(state.get("mode") != "active")
        if state.get("mode") != "active":
            return
        if not state.get("welcomed"):
            settings.set_tutorial(welcomed=True)
            self._welcome_when_ready()
        flags = TD.done_flags(TD.facts())
        done = sum(flags.values())
        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 12, 16, 14)
        head = QHBoxLayout()
        title = QLabel("Getting Started")
        title.setObjectName("h2")
        head.addWidget(title, 1)
        tour, skip = QPushButton("Start the Tour"), QPushButton("Close Tutorial")
        tour.setObjectName("primary")
        tour.setToolTip("the guided tour: it shows you where to click")
        skip.setToolTip("hide this checklist; it can be shown again from home or in settings > help")
        tour.clicked.connect(lambda: self.tutorial_requested.emit(None))
        skip.clicked.connect(self._skip)
        head.addWidget(tour)
        head.addWidget(skip)
        cl.addLayout(head)
        first_open = next((k for k, *_ in TD.STEPS if not flags[k]), None)
        chain = QHBoxLayout()
        for n, (key, _title, _why, _button, short) in enumerate(TD.STEPS, 1):
            state_ = "done" if flags[key] else "now" if key == first_open else "todo"
            color = {"done": "#2e9e5b", "now": "#3b82f6", "todo": "#6b7280"}[state_]
            dot = QLabel("✓" if state_ == "done" else str(n))
            dot.setAlignment(Qt.AlignCenter)
            dot.setFixedSize(26, 26)
            dot.setStyleSheet(f"background: {color}; color: #ffffff; border-radius: 13px; font-weight: 700;")
            name = QLabel(short)
            name.setStyleSheet(f"color: {color}; font-size: 12px; font-weight: 600; background: transparent;")
            col = QVBoxLayout()
            col.setSpacing(2)
            col.addWidget(dot, 0, Qt.AlignHCenter)
            col.addWidget(name, 0, Qt.AlignHCenter)
            chain.addLayout(col)
            if n < len(TD.STEPS):
                line = QFrame()
                line.setFixedHeight(2)
                line.setStyleSheet(f"background: {'#2e9e5b' if flags[key] else '#6b7280'}; border: none;")
                chain.addWidget(line, 1)
        cl.addLayout(chain)
        count = QLabel(f"{done} of {len(TD.STEPS)} steps done")
        count.setObjectName("muted")
        cl.addWidget(count)
        for number, (key, step_title, why, button, _short) in enumerate(TD.STEPS, 1):
            row = QHBoxLayout()
            mark = QLabel("✓" if flags[key] else str(number))
            mark.setAlignment(Qt.AlignCenter)
            mark.setFixedSize(24, 24)
            mark.setStyleSheet(f"background: {'#2e9e5b' if flags[key] else 'rgba(128,128,128,0.35)'}; color: #ffffff; border-radius: 12px; font-weight: 700;")
            text = QLabel(f"<b>{step_title}</b>" + (" · done" if flags[key] else "") + f"<br><span style='font-size:12px'>{why}</span>")
            text.setWordWrap(True)
            go = QPushButton("Show Me" if not flags[key] else "Show Me Again")
            go.setToolTip(button.lower())
            if key == first_open:
                go.setObjectName("primary")
            go.clicked.connect(lambda _=False, k=key: self.tutorial_requested.emit(k))
            row.addWidget(mark)
            row.addWidget(text, 1)
            row.addWidget(go)
            cl.addLayout(row)
        if done == len(TD.STEPS):
            ok = QLabel("Everything is set up. Open the Note Reader to read your guides next to their slides, and use Home to see what is due.")
            ok.setStyleSheet("color: #3fb870; background: transparent;")
            ok.setWordWrap(True)
            cl.addWidget(ok)                                                  # Close Tutorial is the button at the top
        self.lay.addWidget(card)

    def _completion_cards(self, today):
        """A card for each active course that looks finished (the term is over, or all its work is done): Mark Completed moves it to Completed, Not Yet hides the card for that reason."""
        for course, reason, text in hd.completion_suggestions(crud.list_courses(active_only=True), today):
            card = QFrame()
            card.setObjectName("card")
            row = QHBoxLayout(card)
            row.setContentsMargins(16, 10, 12, 10)
            label = QLabel(f"<b>{crud.show_code(course['code']) or course['name']}</b> looks finished. {text} Mark it Completed?")
            label.setWordWrap(True)
            row.addWidget(label, 1)
            done = QPushButton("Mark Completed")
            done.setToolTip("moves the course to completed; its files, grades and quizzes stay")
            done.clicked.connect(lambda _=False, cid=course["id"]: self._mark_completed(cid))
            later = QPushButton("Not Yet")
            later.setToolTip("hides this suggestion; it is not asked again for the same reason")
            later.clicked.connect(lambda _=False, cid=course["id"], r=reason: self._not_yet(cid, r))
            row.addWidget(done)
            row.addWidget(later)
            self.lay.addWidget(card)

    def _mark_completed(self, course_id):
        crud.set_course_status(course_id, "Completed")
        self.changed.emit()
        QTimer.singleShot(0, self.refresh)                                     # after the click: the card it came from is replaced

    def _not_yet(self, course_id, reason):
        settings.dismiss_completion(course_id, reason)
        QTimer.singleShot(0, self.refresh)

    def _skip(self):
        settings.set_tutorial(mode="dismissed")
        self.refresh()

    def refresh(self):
        _clear(self.lay)
        today = date.today()
        self._checklist()
        self._completion_cards(today)
        top = QHBoxLayout()                                                    # the term tiles and the exam countdown at the left, Course Status at the right (the same 4 : 5 as the columns below)
        top.setSpacing(30)
        tl, tr = QVBoxLayout(), QVBoxLayout()
        if settings.semester_set():
            row = QHBoxLayout()
            for big, small in hd._term_stats(today):
                box = QFrame()
                box.setObjectName("statchip")
                bl = QVBoxLayout(box)
                bl.setContentsMargins(18, 10, 18, 10)
                bl.setSpacing(0)
                b = QLabel(big)
                b.setStyleSheet("font-size: 26px; font-weight: 700; background: transparent;")
                bl.addWidget(b)
                s = QLabel(small)
                s.setStyleSheet("font-size: 12px; font-weight: 600; background: transparent;")
                bl.addWidget(s)
                row.addWidget(box)
            row.addStretch(1)
            tl.addLayout(row)
        courses = crud.list_courses(active_only=True)
        exams = hd.exam_countdowns(courses, today) if courses else []
        if exams:                                                              # a tile for each exam that is near (the gear of Home: how near), in the course's color
            tl.addWidget(self._h("Exam Countdown"))
            holder = QWidget()
            holder.setObjectName("page")
            row = FlowLayout(holder, 12, 12)                                   # a new line when the tiles do not fit
            for f in exams:
                box = QFrame()
                box.setObjectName("card")
                box.setStyleSheet(f"QFrame#card {{ background: {f['color']}; border: none; }}")
                box.setCursor(Qt.PointingHandCursor)
                box.setToolTip("open the course")
                box.mousePressEvent = lambda e, cid=f["course"]["id"]: self.course_requested.emit(cid)
                bl = QVBoxLayout(box)
                bl.setContentsMargins(16, 8, 16, 8)
                b = QLabel(f["big"])
                b.setStyleSheet("font-size: 26px; font-weight: 700; background: transparent; color: #ffffff;")
                bl.addWidget(b)
                bl.setSpacing(0)
                for text in (f["small"], f["when"]):
                    s = QLabel(text)
                    s.setStyleSheet("font-size: 12px; font-weight: 600; background: transparent; color: rgba(255, 255, 255, 0.88);")
                    bl.addWidget(s)
                row.addWidget(box)
            tl.addWidget(holder)
        if courses:
            self._course_status(tr, courses)
        tl.addStretch(1)
        tr.addStretch(1)
        top.addLayout(tl, 4)
        top.addLayout(tr, 5)
        self.lay.addLayout(top)
        if not courses:
            hint = QLabel("Add a course under Courses to get started. Set the term dates in the Calendar (Edit Schedule) to see the week and the days left in the term.")
            hint.setWordWrap(True)
            self.lay.addWidget(hint)
            self.lay.addStretch(1)
            return
        homework = {c["id"]: crud.list_homework(c["id"]) for c in courses}
        cols = QHBoxLayout()
        cols.setSpacing(30)
        left, right = QVBoxLayout(), QVBoxLayout()
        left.setSpacing(2)
        if exams:                                                              # the review of each exam of the countdown, above the homework (study/examprep.py)
            left.addWidget(self._h("Exam Preparation"))
            for f, status in hd.exam_preparation(exams):
                text, pct, level = hd.prep_line(status)
                self._progress_row(left, f"{f['course']['code']} · {f['title']}", text, pct, f["course"]["id"],
                                   "how many study guide quizzes of the exam's scope you took and how ready you are; set the scope with edit on the course's exams tab")
            left.addSpacing(8)
        left.addWidget(self._h("Homework Progress"))
        for c, done, total in hd.progress(courses, homework):
            self._progress_row(left, f"{c['code']}: {c['name']}", f"{done}/{total} homework" if total else "no homework yet", round(100 * done / total) if total else 0, c["id"])
        left.addStretch(1)
        right.addWidget(self._h("Upcoming Work"))
        items = hd.upcoming_items(courses, homework, today)
        if not items:
            right.addWidget(QLabel("Nothing due. Enjoy the free time."))
        else:
            box = QFrame()                                                     # one box with a thin line between the rows, as the old page drew it
            box.setObjectName("box")
            bl = QVBoxLayout(box)
            bl.setContentsMargins(0, 0, 0, 0)
            bl.setSpacing(0)
            shown = items[:hd.SHOWN]
            self._cols = ([], [])                                              # the chip and label cells of Upcoming Work and Completed: one width a column (`_line_up`)
            for n, (day, time, title, kind, c, covers, item_id) in enumerate(shown):
                bl.addWidget(self._item(day, time, title, kind, c, covers, item_id, today))
                if n < len(shown) - 1:
                    line = QFrame()
                    line.setObjectName("rowline")
                    bl.addWidget(line)
            right.addWidget(box)
            if len(items) > hd.SHOWN:
                more = QLabel(f"{len(items) - hd.SHOWN} more in the Calendar and on each course page.")
                more.setObjectName("muted")
                right.addWidget(more)
        if getattr(self, "_cols", None) is None:
            self._cols = ([], [])
        self._completed(right, courses, homework, today)
        self._line_up()
        right.addStretch(1)
        cols.addLayout(left, 4)
        cols.addLayout(right, 5)
        self.lay.addLayout(cols)
        self.lay.addStretch(1)

    def _course_status(self, lay, courses):
        """Course Status: the grade so far of each course (the letter in a pill, green for an A, yellow for a B, red for a C and below, in the theme's meaning colors) and its percent."""
        rows = hd.course_grades(courses)
        lay.addWidget(self._h("Course Status"))
        if not rows:
            none = QLabel("No grades yet. A course shows here once its syllabus grading is added and something is graded.")
            none.setObjectName("muted")
            none.setWordWrap(True)
            lay.addWidget(none)
            return
        from qtui import theme
        for c, pct, letter, meaning, share in rows:
            row = QWidget()
            row.setCursor(Qt.PointingHandCursor)
            row.mousePressEvent = lambda e, cid=c["id"]: self.course_requested.emit(cid)
            row.setToolTip(f"grade so far from the graded work ({share * 100:.0f}% of the course graded), weighted as the syllabus says".lower())
            line = QHBoxLayout(row)
            line.setContentsMargins(0, 0, 0, 0)
            name = QLabel(f"{c['code']}: {c['name']}")
            name.setStyleSheet("font-size: 14px; font-weight: 600;")
            line.addWidget(name, 1)
            color = theme.status(meaning)
            pill = QLabel(letter)
            pill.setAlignment(Qt.AlignCenter)
            pill.setStyleSheet(f"background: {color}; color: {theme.text_on(color)}; border-radius: 10px; padding: 0 10px; font-size: 13px; font-weight: 700;")
            pill.setFixedHeight(22)
            pill.setMinimumWidth(40)
            pill.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            line.addWidget(pill)
            percent = QLabel(f"{pct:.1f}%")
            percent.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {color};")
            percent.setMinimumWidth(56)
            percent.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            line.addWidget(percent)
            lay.addWidget(row)
            lay.addSpacing(10)

    def _progress_row(self, lay, left_text, right_text, pct, cid, tip=""):
        """A line of Exam Preparation or Homework Progress: the name at the left, the count at the right, a bar under them in the color of its percent (`homedata.progress_color`, the same in every color theme). A click opens the course."""
        lab = QWidget()
        lab.setCursor(Qt.PointingHandCursor)
        lab.mousePressEvent = lambda e, c=cid: self.course_requested.emit(c)
        if tip:
            lab.setToolTip(tip)
        line = QHBoxLayout(lab)
        line.setContentsMargins(0, 0, 0, 0)
        for text, align in ((left_text, Qt.AlignLeft), (right_text, Qt.AlignRight)):
            part = QLabel(text)
            part.setStyleSheet("font-size: 14px; font-weight: 600;")
            part.setAlignment(align | Qt.AlignVCenter)
            line.addWidget(part, 1 if align == Qt.AlignLeft else 0)
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(pct)
        bar.setTextVisible(False)
        bar.setFixedHeight(8)
        from qtui import theme
        bar.setStyleSheet(f"QProgressBar::chunk {{ background: {hd.progress_color(pct, theme.scale())}; border-radius: 4px; }}")
        lay.addWidget(lab)
        lay.addWidget(bar)
        lay.addSpacing(16)

    def _item(self, day, time, title, kind, course, covers, item_id, today):
        label, css = hd._countdown(day, today)
        frame = QFrame()
        h = QHBoxLayout(frame)
        h.setContentsMargins(18, 14, 14, 14)
        col = QVBoxLayout()
        col.setSpacing(2)
        name = QLabel(f"<b>{title}</b>")
        name.setCursor(Qt.PointingHandCursor)
        name.mousePressEvent = lambda e, cid=course["id"]: self.course_requested.emit(cid)
        col.addWidget(name)
        meta = QHBoxLayout()
        meta.setSpacing(8)
        color = crud.course_color(course)
        chip = QLabel(crud.show_code(course["code"]) or course["name"])
        chip.setStyleSheet(f"background: {color}; color: #ffffff; border-radius: 10px; padding: 0 10px; font-size: 12px; font-weight: 700;")
        chip.setFixedHeight(20)
        meta.addWidget(chip)
        self._pill_column(meta, chip, kind)
        when = QLabel(hd._when(day, time))
        when.setObjectName("muted")
        meta.addWidget(when)
        meta.addStretch(1)
        col.addLayout(meta)
        if covers:                                                         # what an exam covers is on its course page; here only when the mouse is on its name (a long scope made the page scroll)
            name.setToolTip(f"covers {covers}".lower())
        h.addLayout(col, 1)
        pill = QLabel(label)
        pill.setStyleSheet(f"border: 1px solid {PILL[css]}; color: {PILL[css]}; border-radius: 10px; padding: 0 9px; font-size: 12px; font-weight: 600;")
        pill.setFixedHeight(21)
        h.addWidget(pill)
        check = QPushButton()
        check.setObjectName("circle")
        check.setIcon(icons.icon("check", "#e8e9ec", 20))
        check.setFixedSize(36, 36)
        check.setToolTip(f"mark this {kind.lower()} as complete")
        check.clicked.connect(lambda _=False, k=kind, i=item_id: self._complete(k, i))
        h.addWidget(check)
        return frame

    def _pill_column(self, meta, chip, kind):
        """The course chip and the grey kind label (Homework, Exam, Project ...) of a row, each in a cell of its column: the chip and the label are as wide as their own text and sit at
        the left of the cell, and `_line_up` makes every cell of a column as wide as the widest, so the labels and the dates of all rows (Upcoming Work and Completed) start in one line."""
        k = QLabel(kind)
        k.setAlignment(Qt.AlignCenter)
        k.setStyleSheet("border: 1px solid rgba(128,128,128,0.5); border-radius: 10px; padding: 0 9px; font-size: 12px;")
        k.setFixedHeight(20)
        chip.setAlignment(Qt.AlignCenter)
        meta.removeWidget(chip)
        cells = []
        for w in (chip, k):
            w.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)              # never squeezed below its text
            cell = QWidget()
            cl = QHBoxLayout(cell)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.addWidget(w)
            cl.addStretch(1)
            meta.insertWidget(len(cells), cell)
            cells.append((cell, w))
        cols = getattr(self, "_cols", None)
        if cols is not None:
            cols[0].append(cells[0])
            cols[1].append(cells[1])

    def _line_up(self):
        """Every cell of a column as wide as the widest chip or label in it (measured with its style applied: font size and padding)."""
        for col in getattr(self, "_cols", None) or ():
            width = 0
            for _cell, w in col:
                w.ensurePolished()
                width = max(width, w.sizeHint().width())
            for cell, _w in col:
                cell.setFixedWidth(width)
        self._cols = None

    def _completed(self, lay, courses, homework, today):
        rows = hd.completed_items(courses, homework, today)
        if not rows:
            return
        head = QToolButton()
        head.setStyleSheet("QToolButton { border: none; background: transparent; font-weight: 700; font-size: 15px; padding: 6px 0; }")
        head.setCursor(Qt.PointingHandCursor)
        self.done_head, self.done_count = head, len(rows)
        head.setText(f"{'▾' if self.open_completed else '▸'}  Completed ({len(rows)})")
        head.clicked.connect(self._toggle_completed)
        lay.addWidget(head, 0, Qt.AlignLeft)
        box = QFrame()                                                         # the same box as Upcoming Work: one frame, a thin line between the rows
        box.setObjectName("box")
        bl = QVBoxLayout(box)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(0)
        for n, (day, title, kind, c, item_id) in enumerate(rows):
            bl.addWidget(self._done_item(day, title, kind, c, item_id))
            if n < len(rows) - 1:
                line = QFrame()
                line.setObjectName("rowline")
                bl.addWidget(line)
        lay.addWidget(box)
        box.setVisible(self.open_completed)                                   # built always, so it can slide open and shut
        self.done_box = box

    def _done_item(self, day, title, kind, course, item_id):
        frame = QFrame()
        h = QHBoxLayout(frame)
        h.setContentsMargins(18, 14, 14, 14)
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(QLabel(f"<b>{title}</b>"))
        meta = QHBoxLayout()
        meta.setSpacing(8)
        chip = QLabel(crud.show_code(course["code"]) or course["name"])
        chip.setStyleSheet(f"background: {crud.course_color(course)}; color: #ffffff; border-radius: 10px; padding: 0 10px; font-size: 12px; font-weight: 700;")
        chip.setFixedHeight(20)
        meta.addWidget(chip)
        self._pill_column(meta, chip, kind)
        when = QLabel(hd._when(day, ""))
        when.setObjectName("muted")
        meta.addWidget(when)
        meta.addStretch(1)
        col.addLayout(meta)
        h.addLayout(col, 1)
        undo = QPushButton("Undo")
        undo.setToolTip(f"put this {kind.lower()} back in the list")
        undo.clicked.connect(lambda _=False, k=kind, i=item_id: self._undo(k, i))
        h.addWidget(undo)
        return frame

    def _toggle_completed(self):
        self.open_completed = not self.open_completed
        box = getattr(self, "done_box", None)
        try:
            self.done_head.setText(f"{'▾' if self.open_completed else '▸'}  Completed ({self.done_count})")
            anim.slide(box, self.open_completed)
        except (AttributeError, RuntimeError):                                 # nothing built yet or the page was redrawn: draw it again
            self.refresh()

    def _complete(self, kind, item_id):
        hd._complete(kind, item_id)
        self.refresh()
        self.changed.emit()

    def _undo(self, kind, item_id):
        hd._undo(kind, item_id)
        self.refresh()
        self.changed.emit()
