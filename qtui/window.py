"""The main window: the menu on the left (it floats over the page when it opens) and the page beside it."""
import os

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import QLabel, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from core import crud, settings
from qtui import theme
from qtui.eyerest import EyeRestController
from qtui.pages.calendar_page import CalendarPage
from qtui.pages.courses_page import CoursesPage
from qtui.pages.home_page import HomePage
from qtui.pages.library_page import LibraryPage
from qtui.pages.notereader_page import NoteReaderPage
from qtui.pages.tree_page import TreePage
from qtui.pages.viewer_page import ViewerPage
from qtui.pages.quiz_page import QuizPage
from qtui.pages.settings_page import SettingsPage
from qtui.sidebar import Sidebar
from qtui.tour import TourController
from qtui.theme import RAIL_W



class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        from qtui import appicon
        self.setWindowTitle("Study Assistant")
        self.setWindowIcon(appicon.icon())
        from qtui import buttonicons
        buttonicons.install(QGuiApplication.instance())            # the icons of the buttons (Merge Courses, Add Course ...)
        from qtui import combomenu
        combomenu.install(QGuiApplication.instance())              # every drop-down box opens the same menu as Sort By (a tick, no coloured bar)
        self.resize(1440, 900)
        self.setMinimumSize(760, 520)
        self.page, self.course = "Home", None
        central = QWidget()
        self.setCentralWidget(central)
        self.content = QWidget(central)
        self.content.setObjectName("content")
        lay = QVBoxLayout(self.content)
        lay.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        lay.addWidget(self.stack)
        self.pages = {}
        self.library = LibraryPage()
        self.library.open_book.connect(self.open_book)
        self.pages["Library"] = self.library
        self.stack.addWidget(self.library)
        self.reader = NoteReaderPage()
        self.pages["Note Reader"] = self.reader
        self.stack.addWidget(self.reader)
        self.calendar = CalendarPage(self._colors())
        self.calendar.course_requested.connect(self.choose_course)
        self.calendar.changed.connect(self._planner_changed)
        self.pages["Calendar"] = self.calendar
        self.stack.addWidget(self.calendar)
        self.home = HomePage()
        self.home.course_requested.connect(self.choose_course)
        self.home.tutorial_requested.connect(self.start_tutorial)
        self.pages["Home"] = self.home
        self.stack.addWidget(self.home)
        self.courses = CoursesPage()
        self.courses.open_book.connect(self.open_book)
        self.courses.open_book_alone.connect(lambda i: self.open_book(i, alone=True))
        self.courses.quiz_requested.connect(self.open_quiz)
        self.courses.open_book_page.connect(lambda i, p: self.open_book(i, p))
        self.courses.tree_requested.connect(self.open_tree)
        self.courses.tour_requested.connect(lambda cid: self.tour.start(course=cid))
        self.courses.changed.connect(self._courses_changed)
        self.pages["Courses"] = self.courses
        self.stack.addWidget(self.courses)
        self.quiz = QuizPage(self._colors())
        self.pages["Quiz"] = self.quiz
        self.stack.addWidget(self.quiz)
        self.tree = TreePage(self._colors())
        self.tree.course_requested.connect(self.choose_course)
        self.tree.back_requested.connect(lambda: self.show_page("Courses"))
        self.pages["Tree"] = self.tree
        self.stack.addWidget(self.tree)
        self.viewer = ViewerPage(self._colors())
        self.back_page = "Library"
        self.history = []                                    # the files opened one from another (a helper from a paper, a note from a helper): Back goes through them
        self.viewer.back_requested.connect(self.viewer_back)
        self.viewer.open_requested.connect(self.open_book_from_viewer)
        self.stack.addWidget(self.viewer)
        self.settings_page = SettingsPage(self._colors())
        self.settings_page.appearance_changed.connect(self.apply_theme)
        self.settings_page.library_cleared.connect(self.library.refresh)
        self.settings_page.tutorial_requested.connect(lambda: (self.show_page('Home'), self.home.refresh()))
        self.pages["Settings"] = self.settings_page
        self.stack.addWidget(self.settings_page)
        self.sidebar = Sidebar(central)
        self.sidebar.navigate.connect(self.show_page)
        self.sidebar.course_chosen.connect(self.choose_course)
        self.rest = EyeRestController(self, settings.get_eye_rest)
        self.sidebar.rest_now.connect(self.rest.rest_now)
        QShortcut(QKeySequence("F2"), self, activated=self.save_screenshot)          # a picture of the window in <data folder>/screenshots
        QShortcut(QKeySequence("F11"), self, activated=self.toggle_full_screen)
        QShortcut(QKeySequence("F5"), self, activated=self.refresh_page)               # reads the data of the open page again
        QShortcut(QKeySequence("Ctrl+F5"), self, activated=lambda: self.refresh_page(True))
        QShortcut(QKeySequence("Esc"), self, activated=lambda: self.isFullScreen() and self.showNormal())
        first = crud.courses_by_status("Active")
        self.course = first[0]["id"] if first else None
        self.tour = TourController(self)
        self.tour.changed.connect(self.home.refresh)
        self.apply_theme()
        start = os.environ.get("STUDY_ASSISTANT_QT_START")               # for tests: the page to open first
        self.show_page(start if start in self.pages else "Home")

    def _colors(self):
        dark = QGuiApplication.styleHints().colorScheme().name == "Dark"
        return theme.colors(system_dark=dark)

    def apply_theme(self):
        c = self._colors()
        from qtui import arrows
        self.setStyleSheet(theme.stylesheet(c, arrows.files(c)))
        self.settings_page.refresh(c)
        from qtui.pdfreader import PdfReader
        for reader in self.findChildren(PdfReader):
            reader.refresh_icons()
        self.quiz.set_colors(c)
        self.viewer.set_colors(c)
        self.tree.set_colors(c)
        self.calendar.set_colors(c)

    def resizeEvent(self, e):
        c = self.centralWidget()
        self.content.setGeometry(RAIL_W, 0, c.width() - RAIL_W, c.height())
        self.sidebar.setGeometry(0, 0, self.sidebar.width(), c.height())
        self.sidebar.raise_()
        self.rest.overlay.reposition()
        if hasattr(self, 'tour') and self.tour.active:
            self.tour._place()
        super().resizeEvent(e)

    def show_page(self, name):
        self.page = name
        view = self.pages[name]
        if name == "Quiz":
            self.quiz.show_home()                            # a tile for each course (open_quiz goes on to one course)
        if name == "Calendar":
            self.calendar.reload_terms()
            self.calendar.refresh()
        if name == "Home":
            self.home.refresh()                              # what was done elsewhere shows at once
        self.stack.setCurrentWidget(view)
        self.sidebar.set_current({"Tree": "Courses"}.get(name, name), self.course)

    def refresh_page(self, hard=False):
        """F5: the open page reads what is in the database and the files again (a change made by another copy of the app, a file added outside, a calendar feed read in the background); Ctrl+F5 also draws
        the web pages again."""
        name = self.page
        self.sidebar.refresh_courses()
        if self.stack.currentWidget() is self.viewer:                       # a file is open: it is opened again (its helper, its notes)
            book = self.viewer.book and crud.get_book(self.viewer.book["id"])
            if book:
                self.viewer.show_book(book)
        elif name == "Home":
            self.home.refresh()
        elif name == "Calendar":
            self.calendar.reload_terms()
            self.calendar.refresh()
        elif name == "Library":
            self.library.refresh()
        elif name == "Courses":
            if self.courses.course:
                self.courses.refresh_current_tab()
            else:
                self.courses.show_grid()
        elif name == "Note Reader":
            self.reader.reload()
        elif name == "Quiz":
            self.quiz.reload_courses(self.quiz.course["id"] if self.quiz.course else None)
        elif name == "Tree":
            self.tree.refresh(self.course)
        elif name == "Settings":
            self.settings_page.refresh(self._colors())
            self.settings_page.more.fill_recent()
        self._say("Page Refreshed")

    def _say(self, text):
        """A small note at the bottom of the window for a moment (F5 shows that it did something even when the page looks the same)."""
        if not hasattr(self, "_note"):
            self._note = QLabel(self.centralWidget())
            self._note.setStyleSheet("background: rgba(30,32,38,0.95); color: #ffffff; border-radius: 8px; padding: 9px 16px;")
            self._note.setAttribute(Qt.WA_TransparentForMouseEvents)
            self._note_timer = QTimer(self)
            self._note_timer.setSingleShot(True)
            self._note_timer.timeout.connect(self._note.hide)
        self._note.setText(text)
        self._note.adjustSize()
        c = self.centralWidget()
        self._note.move(max(10, (c.width() - self._note.width()) // 2), c.height() - self._note.height() - 24)
        self._note.show()
        self._note.raise_()
        self._note_timer.start(1400)

    def save_screenshot(self):
        """F2: the window as it looks now, saved as 'Study Assistant <date> <time>.png' in the screenshots folder (the Report an Issue page offers these pictures)."""
        from datetime import datetime
        from core.database import DATA_DIR
        folder = DATA_DIR / "screenshots"
        folder.mkdir(parents=True, exist_ok=True)
        self.grab().save(str(folder / f"Study Assistant {datetime.now():%Y-%m-%d %H.%M.%S}.png"))

    confirm_quit = True                                      # closing the window asks first (a test or a restart sets it False)

    def closeEvent(self, event):
        """Closing the window asks "Quit Study Assistant?"; No keeps the app open."""
        if self.confirm_quit:
            from PySide6.QtWidgets import QMessageBox
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Question)
            box.setWindowTitle("Quit Study Assistant")
            box.setText("Do you want to quit Study Assistant?")
            box.setInformativeText("Your files and progress are saved.")
            box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            box.setDefaultButton(QMessageBox.No)
            box.button(QMessageBox.Yes).setText("Quit")
            box.button(QMessageBox.No).setText("Stay")
            box.exec()
            if box.clickedButton() is not box.button(QMessageBox.Yes):
                event.ignore()
                return
        super().closeEvent(event)

    def toggle_full_screen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def open_book(self, book_id, page=None, goto=None, alone=False):
        """Any file of the Library: a PDF, an HTML page, a helper beside its paper, a grade explanation beside the graded paper."""
        book = crud.get_book(book_id)
        if not book:
            return
        if self.stack.currentWidget() is not self.viewer:
            self.back_page = self.page if self.page in ("Library", "Courses", "Note Reader", "Home", "Quiz") else "Library"
            self.history = []
        self.viewer.show_book(book, page, goto, alone)
        self.stack.setCurrentWidget(self.viewer)
        self.sidebar.set_current("Library", self.course)

    def open_book_from_viewer(self, book_id, page, goto):
        if self.viewer.book:
            self.history.append((self.viewer.book["id"], None, None))
        self.open_book(book_id, page, goto)

    def viewer_back(self):
        if self.history:
            book_id, page, goto = self.history.pop()
            book = crud.get_book(book_id)
            if book:
                self.viewer.show_book(book, page, goto)
                return
        self.show_page(self.back_page)

    def choose_course(self, cid):
        self.course = cid
        self.show_page("Courses")
        self.courses.open_course(cid)

    def open_quiz(self, cid):
        self.course = cid
        self.show_page("Quiz")
        self.quiz.open_course(cid)

    def fit_to_screen(self):
        """The first size of the window: 1280 x 820 when the screen has room, else most of the screen (a small laptop or a high scaling), and centered."""
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        area = screen.availableGeometry()
        w, h = min(1280, int(area.width() * 0.92)), min(820, int(area.height() * 0.9))
        self.resize(max(self.minimumWidth(), w), max(self.minimumHeight(), h))
        self.move(area.x() + (area.width() - self.width()) // 2, area.y() + (area.height() - self.height()) // 2)

    def sync_calendars(self):
        """When the app opens: the saved calendar feeds (Canvas, Brightspace, Google Calendar, Shovel) are read again, at most every few hours, in the background."""
        from planner import calimport
        from qtui.pages.settings_more import Task
        task = Task(calimport.auto_sync, self)

        def done(messages, _error):
            if messages:
                self.calendar.say(" ".join(messages))
                self.calendar.refresh()
                self.home.refresh()

        task.done.connect(done)
        self._sync_task = task
        task.start()

    def start_tutorial(self, step_key=None):
        """The getting-started tour, from a step of the checklist (or the welcome)."""
        self.tour.start(step_key)

    def open_tree(self):
        self.tree.refresh(self.course)
        self.show_page("Tree")

    def _planner_changed(self):
        self.home.refresh()

    def _courses_changed(self):
        self.sidebar.refresh_courses()
        self.quiz.reload_courses()
