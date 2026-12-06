"""The guided tour of the native window: it takes the student to the page, dims everything except the thing to click, points at it with a frame, and explains it in a helper card (Back, Next, Skip).
The tour moves on by itself when the student has done what a step asks (a course saved, a class time added ...). Same entries as the classic tour (`study/tutorialdata.py`); the windows that the
classic tour opened for the student are described in the step before them (a window of this app is modal, so the tour waits behind it and goes on when it closes).
Two tours: the getting-started one (Home checklist, or Settings > Help) and the one that sets up a single course (Courses, Set Up Tour)."""
from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from core import settings
from study import tutorialdata as TD

# the tour entries that have a widget to point at: the title of the classic entry -> the name of the widget (the `tour` property the pages set)
TARGETS = {"Add a Course": "add_course", "Your Terms": "term_box", "Edit Schedule": "edit_schedule", "The Import Menu": "import_menu", "Import From Syllabus": "tk_import",
           "Import From Calendar": "tk_import", "Auto-Plan": "autoplan", "Add the Syllabus": "syl_add", "Check What Was Read": "syl_edit", "Bring In the Course Files": "update_files",
           "Set What Each Exam Covers": "exam_edit", "Review Progress": "exam_review", "Equation Sheets": "eq_choose"}
TEXTS = {"Add a Course": "Courses hold your files, homework, exams and notes. Click Add Course here and fill in its name (for example Linear Algebra) and its number (for example MATH 101; a self-study course "
                         "does not need one). The tour goes on by itself when the course is saved, or press Next to skip this.",
         "Your Terms": "This list switches the term the Calendar shows; Add a Term or Manage Terms is its last entry. Enter the first day of classes, the last day of classes, the end of the exam period, "
                       "and your wake-up time and bedtime: study sessions are planned only between them. The tour goes on when the term is saved.",
         "Edit Schedule": "This is where the weekly class times are added: choose the course, the days, the start and end time and, if you like, the room. The Calendar plans your study around them. "
                          "The tour goes on when a class time is added.",
         "The Import Menu": "Everything you bring into the Library goes through Import: Add Files (one file, many, or a zip), Update From Folder (it reads a folder of your files; a file the Library has already is "
                            "replaced or kept, as you choose), or Remove Files for many at once. Your originals are never changed. The tour goes on when a file is added.",
         "Import From Syllabus": "Import and Defaults > Import From Syllabus reads the homework and exams of your courses (their course pages and syllabus files) and adds them as tasks for you to check. "
                                 "Import From Calendar brings in Canvas, Brightspace, Google Calendar or Shovel (paste the private calendar link, or choose an .ics file).",
         "Add the Syllabus": "Add Syllabus reads the syllabus pdf of the course: what each part of the grade is worth, the letter-grade cutoffs, the instructor, and the topic list the outline is built from. "
                             "Your file is only copied into the Library. The tour goes on when the syllabus is added.",
         "Bring In the Course Files": "Update Files reads the folder where you keep this course's homework, exams, notes and readings and lists the new and the changed ones, with a type guessed from the name. "
                                      "Check the list, untick what you do not want and import. The app only reads the folder; your files are never changed."}


def native_steps(name):
    """The entries of a tour for the native window: [{main, page, cal_page, tab, target (a widget name), advance, title, text}]; the classic entries that only opened a window are left out."""
    source = TD.COURSE_TOUR if name == "course" else TD.TOUR
    out = []
    for e in source:
        if e.get("open"):
            if e.get("advance") and out and not out[-1].get("advance"):          # the step that saved something: the entry before it moves on when it is saved
                out[-1]["advance"] = e["advance"]
            continue
        step = dict(e)
        step["target"] = TARGETS.get(e["title"], "")
        if e["title"] in TEXTS:
            step["text"] = TEXTS[e["title"]]
        if e["title"] == "Import From Calendar":                       # the same menu as the entry before it
            continue
        out.append(step)
    if name != "course":                                                # the prompt for the AI is in the Library's Import menu (its windows were opened by the classic tour)
        i = next((n for n, s in enumerate(out) if s.get("main") == "tasks"), len(out))
        out.insert(i, dict(main="guides", page="Library", target="import_menu", title="Make Study Guides With AI",
                           text="Import > Prompt for AI writes the prompt for Claude, ChatGPT or Gemini: choose the assistant, then what to make (a study guide, a homework helper, a grade explanation, an exam "
                                "reflection or preparation page) and its number. Copy the prompt into a chat with your slides, download the HTML page it makes and import it with Add Files."))
    else:
        i = next((n for n, s in enumerate(out) if s.get("main") == "done"), len(out))
        out.insert(i, dict(main="helpers", page="Library", tab="Overview", target="import_menu", title="Make Helpers and Grade Pages",
                           text="Import > Prompt for AI writes the prompt that has your own AI make a homework helper, a grade explanation or an exam page for this course. Copy it into a chat with the files "
                                "listed in the window, download the page it makes and import it with Add Files: the app pairs it with its homework or exam by the file name."))
    return out


class Spotlight(QWidget):
    """Dims the window except a frame around the target; it lets every click through."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.rect_target = None
        self.phase = 0
        self.hide()

    def aim(self, rect):
        self.rect_target = rect
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRect(QRectF(self.rect()))
        if self.rect_target is not None:
            hole = QPainterPath()
            hole.addRoundedRect(QRectF(self.rect_target).adjusted(-6, -6, 6, 6), 10, 10)
            path = path.subtracted(hole)
        p.fillPath(path, QColor(0, 0, 0, 150))
        if self.rect_target is not None:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor("#ffb020"), 3))
            p.drawRoundedRect(QRectF(self.rect_target).adjusted(-6, -6, 6, 6), 10, 10)
        p.end()


class TourCard(QFrame):
    back_clicked = Signal()
    next_clicked = Signal()
    skip_clicked = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("card")
        self.setFixedWidth(400)
        self.setStyleSheet("QFrame#card { border: 2px solid #ffb020; border-radius: 12px; }")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(6)
        self.where = QLabel()
        self.where.setStyleSheet("font-size: 11px; font-weight: 700; color: #ffb020; background: transparent; border: none;")
        self.title = QLabel()
        self.title.setStyleSheet("font-size: 17px; font-weight: 700; background: transparent; border: none;")
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.text.setStyleSheet("background: transparent; border: none;")
        self.chain = QLabel()
        self.chain.setWordWrap(True)
        self.chain.setStyleSheet("font-size: 11px; background: transparent; border: none;")
        for w in (self.where, self.title, self.text, self.chain):
            lay.addWidget(w)
        row = QHBoxLayout()
        self.skip = QPushButton("Close Tutorial")
        self.back, self.next = QPushButton("Back"), QPushButton("Next")
        self.next.setObjectName("primary")
        self.skip.clicked.connect(self.skip_clicked.emit)
        self.back.clicked.connect(self.back_clicked.emit)
        self.next.clicked.connect(self.next_clicked.emit)
        row.addWidget(self.skip)
        row.addStretch(1)
        row.addWidget(self.back)
        row.addWidget(self.next)
        lay.addLayout(row)


class TourController(QWidget):
    """Owns the state of the tour that is on, shows its pages and moves on."""
    changed = Signal()

    def __init__(self, window):
        super().__init__(window)
        self.win = window
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.state = None
        self.steps = []
        self.spot = Spotlight(window.centralWidget())
        self.card = TourCard(window.centralWidget())
        self.card.hide()
        self.card.back_clicked.connect(lambda: self.go(self.state["i"] - 1))
        self.card.next_clicked.connect(self._next)
        self.card.skip_clicked.connect(lambda: self.stop(dismiss=self.state and self.state["name"] != "course"))
        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self._poll)

    # ---------------------------------------------------------------- starting and stopping
    @property
    def active(self):
        return self.state is not None

    def start(self, step_key=None, course=None):
        """The getting-started tour (from the step `step_key` of the checklist, or the welcome), or the tour of one course."""
        name = "course" if course is not None else "start"
        self.steps = native_steps(name)
        i = 0
        if step_key is not None:
            i = next((n for n, s in enumerate(self.steps) if s.get("main") == step_key), 0)
        self.state = {"name": name, "course": course, "i": i, "applied": -1, "base": None}
        QApplication.instance().installEventFilter(self)                     # Left / Right = Back / Next, Esc = close (see eventFilter)
        self.spot.show()
        self.card.show()
        self.timer.start()
        self.go(i)

    def stop(self, dismiss=False):
        QApplication.instance().removeEventFilter(self)
        self.state = None
        self.timer.stop()
        self.spot.hide()
        self.card.hide()
        if dismiss:
            settings.set_tutorial(mode="dismissed")
        self.changed.emit()

    TYPING = ("QLineEdit", "QTextEdit", "QPlainTextEdit", "QAbstractSpinBox", "QComboBox", "QDateTimeEdit", "QAbstractSlider", "QWebEngineView")

    def eventFilter(self, obj, event):
        """While the tour is on: the Left and Right arrow keys go to the previous and next step, Esc closes the tour (as Close Tutorial / Skip Tour).
        A key pressed while typing in a box (or on a slider, or in a web page) stays with that box."""
        if self.state is None or event.type() != QEvent.KeyPress or event.modifiers() & ~Qt.KeypadModifier:
            return False
        key = event.key()
        if key not in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Escape):
            return False
        focus = QApplication.focusWidget()
        while focus is not None:
            if any(focus.inherits(name) for name in self.TYPING) and key != Qt.Key_Escape:
                return False
            if isinstance(focus, QDialog) and focus.isVisible() and key == Qt.Key_Escape:
                return False                                                      # Esc closes the window that is open, not the tour
            focus = focus.parentWidget()
        if key == Qt.Key_Left:
            if self.state["i"] > 0:
                self.go(self.state["i"] - 1)
        elif key == Qt.Key_Right:
            self._next()
        else:
            self.stop(dismiss=self.state["name"] != "course")
        return True

    # ---------------------------------------------------------------- the steps
    def _chain(self, step):
        steps, _entries, where = (TD.COURSE_STEPS, None, "Set Up This Course") if self.state["name"] == "course" else (TD.STEPS, None, "Getting Started")
        keys = [k for k, *_ in steps]
        here = keys.index(step["main"]) if step.get("main") in keys else (len(keys) if step.get("main") == "done" else -1)
        parts = []
        for n, (_k, title, *_r) in enumerate(steps):
            mark = "✓" if n < here else "●" if n == here else "○"
            parts.append(f"{mark} {title}" if n == here else f"{mark} {title}")
        return where, "  ".join(parts)

    def go(self, i):
        if self.state is None:
            return
        i = max(0, min(len(self.steps) - 1, i))
        step = self.steps[i]
        s = self.state
        s["i"], s["applied"] = i, i
        w = self.win
        page = step.get("page", "Home")
        if page == "Courses":
            if s["name"] == "course":
                w.choose_course(s["course"])
                tabs = w.courses.tabs                                      # the tab the step is about (Overview, Exams ...)
                names = [tabs.tabText(n) for n in range(tabs.count())]
                tabs.setCurrentIndex(names.index(step["tab"]) if step.get("tab") in names else 0)
            else:
                w.show_page("Courses")
                w.courses.show_grid()
        elif page == "Quiz" and s["name"] == "course":
            w.open_quiz(s["course"])
        elif page == "Calendar":
            w.show_page("Calendar")
            w.calendar.show_calendar_page(step.get("cal_page") or "Calendar")
        else:
            w.show_page(page)
        s["base"] = TD.facts().get(step["advance"]) if step.get("advance") else None
        where, chain = self._chain(step)
        c = self.card
        c.where.setText(where.upper() + f" · {i + 1} OF {len(self.steps)}")
        c.title.setText(step["title"])
        c.text.setText(step["text"])
        c.chain.setText(chain)
        for label in (c.text, c.chain):                                    # a wrapped label needs its height for the width of the card, or the card cuts it
            label.setFixedWidth(c.width() - 32)
            label.setMinimumHeight(label.heightForWidth(c.width() - 32))
        c.back.setEnabled(i > 0)
        last = i == len(self.steps) - 1
        c.next.setText("Finish" if last else "Next")
        c.skip.setText("Skip Tour" if s["name"] == "course" else "Close Tutorial")
        QTimer.singleShot(150, self._place)

    def _next(self):
        if self.state is None:
            return
        if self.state["i"] >= len(self.steps) - 1:
            self.stop()
            return
        self.go(self.state["i"] + 1)

    # ---------------------------------------------------------------- where things are
    def _target(self):
        key = self.steps[self.state["i"]].get("target") if self.state else ""
        if not key:
            return None
        for w in self.win.findChildren(QWidget):
            if w.property("tour") == key and w.isVisible():
                return w
        return None

    def _place(self):
        if self.state is None:
            return
        central = self.win.centralWidget()
        self.spot.setGeometry(central.rect())
        self.spot.raise_()
        target = self._target()
        if target is not None and self.state.get("scrolled") != self.state["i"]:       # once a step: scroll its page so the thing it points at is in view
            self.state["scrolled"] = self.state["i"]
            parent = target.parentWidget()
            while parent is not None and not isinstance(parent, QScrollArea):
                parent = parent.parentWidget()
            if parent is not None:
                parent.ensureWidgetVisible(target, 40, 120)
        if target is not None:
            tl = target.mapTo(central, target.rect().topLeft())
            self.spot.aim(QRectF(tl.x(), tl.y(), target.width(), target.height()))
        else:
            self.spot.aim(None)
        self.card.adjustSize()
        x = central.width() - self.card.width() - 24
        y = central.height() - self.card.height() - 24
        if target is not None:                                  # never on top of the thing it points at
            tl = target.mapTo(central, target.rect().topLeft())
            if QRectF(x, y, self.card.width(), self.card.height()).intersects(QRectF(tl.x() - 8, tl.y() - 8, target.width() + 16, target.height() + 16)):
                y = 24
        self.card.move(max(8, x), max(8, y))
        self.card.raise_()

    def _poll(self):
        """The step that moves on by itself when the student has done what it asks; the frame follows its widget."""
        if self.state is None:
            return
        step = self.steps[self.state["i"]]
        if step.get("advance") and self.state.get("base") is not None and TD.facts().get(step["advance"], 0) > self.state["base"]:
            self._next()
            return
        self._place()
