"""Settings (native): a bar of section links at the top, then Appearance, Eye Rest, Quizzes and Home here and the sections after them (Study Planner, Backup, Keyboard Shortcuts, Help,
Report an Issue, Danger Zone, About) in `settings_more.MoreSettings`. The look follows the classic page: big Appearance cards, a strip of colors for each theme, the same captions."""
from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget

from core import settings
from qtui.flow import FlowLayout
from qtui.pages.settings_more import MoreSettings
from qtui.widgets import FontCard, OptionCards, Segmented, Switch, ThemeCard, TopButton

APPEARANCE = [("light", "Light", "sun"), ("dark", "Dark", "moon"), ("device", "Use Device Settings", "monitor")]
OWN_SECTIONS = ["Appearance", "Eye Rest", "Quizzes", "Home"]


class SettingsPage(QScrollArea):
    appearance_changed = Signal()
    library_cleared = Signal()
    tutorial_requested = Signal()

    def __init__(self, colors):
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.NoFrame)
        self.colors = colors
        self.body = QWidget()
        self.body.setObjectName("page")
        self.setWidget(self.body)
        self.more = MoreSettings(colors)
        self.more.library_cleared.connect(self.library_cleared.emit)
        self.more.tutorial_requested.connect(self.tutorial_requested.emit)
        self.headings = {}
        self.top = TopButton(self, colors)
        self.build()

    def showEvent(self, e):
        self.more.fill_recent()
        super().showEvent(e)

    def refresh(self, colors):
        """Drawn again (the colors changed)."""
        self.colors = colors
        self.more.set_colors(colors)
        self.top.set_colors(colors)
        self.build()

    def jump(self, name):
        """Scrolls to the heading of a section."""
        head = self.headings.get(name) or self.more.headings.get(name)
        if head is not None:
            self.verticalScrollBar().setValue(max(0, head.mapTo(self.body, QPoint(0, 0)).y() - 6))

    # ---- building ----
    def _label(self, text, name="caption"):
        lab = QLabel(text)
        lab.setObjectName(name)
        lab.setWordWrap(True)
        return lab

    def _spin(self, low, high, value, on_change, enabled=True, suffix=""):
        s = QSpinBox()
        s.setRange(low, high)
        s.setValue(value)
        s.setSuffix(suffix)
        s.setEnabled(enabled)
        s.setFixedWidth(130)
        s.valueChanged.connect(on_change)
        return s

    def _field(self, caption, widget, tip=""):
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 18, 0)
        lay.setSpacing(4)
        lab = QLabel(caption)
        lab.setToolTip(tip)
        widget.setToolTip(tip)
        lay.addWidget(lab)
        lay.addWidget(widget)
        return box

    def build(self):
        old = self.body.layout()
        if old is not None:
            while old.count():
                item = old.takeAt(0)
                if item.widget() is self.more:
                    item.widget().setParent(None)           # kept: what was typed in it stays
                elif item.widget():
                    self._remove(item.widget())
                elif item.layout():
                    self._drop(item.layout())
            QWidget().setLayout(old)
        root = QVBoxLayout(self.body)
        root.setContentsMargins(40, 76, 40, 40)
        root.setSpacing(8)
        self.headings = {}
        title = QLabel("Settings"); title.setObjectName("h1")
        root.addWidget(title)
        root.addWidget(self._tabs())

        # Appearance
        root.addLayout(self._help_row(self._heading("Appearance"), "graphite is the original look. teal and coral and violet and lime are high contrast, in two complementary colors. the last row is for color blindness, "
                                      "one theme for each type in brackets: besides the surfaces it changes the colors that mean done, passed and failed (the progress bars, the quiz results, the "
                                      "cushion) to ones that type tells apart. the theme changes the colors of the surfaces and of the buttons you press; light, dark or the device's setting stay "
                                      "as chosen."))
        seg = OptionCards(APPEARANCE, settings.get_appearance(), self.colors.get("text", "#fafafa"))
        seg.changed.connect(self._set_appearance)
        root.addWidget(seg)
        color_label = QLabel("<b>Color Theme</b>")
        root.addWidget(color_label)
        cards = QGridLayout()                                            # five themes a row
        cards.setHorizontalSpacing(12)
        cards.setVerticalSpacing(14)
        mode = self.colors.get("mode", "dark")
        current = settings.get_color_theme()
        for i, (key, (name, *_rest)) in enumerate(settings.COLOR_THEMES.items()):
            c = settings.theme_colors(key, mode)
            tiles = [c["bg"], c["active"], c["accent"], c["primary"] if key != "graphite" else "#ff9a3c"]      # the page, a chosen item, the accent, the buttons (Graphite: an orange)
            card = ThemeCard(key, name, tiles, key == current)
            card.clicked.connect(self._set_theme)
            cards.addWidget(card, i // 5, i % 5)
        for col in range(5):
            cards.setColumnStretch(col, 1)
        root.addLayout(cards)

        root.addLayout(self._help_row(QLabel("<b>Font Style</b>"), "the text of every page. quicksand is the default. pages that are already open (a guide, a helper, a quiz) change the next time they are opened."))
        fonts = QHBoxLayout()
        fonts.setSpacing(12)
        chosen = settings.get_font()
        for key, (name, family) in settings.FONTS.items():
            card = FontCard(key, name, family, key == chosen)
            card.clicked.connect(self._set_font)
            fonts.addWidget(card, 1)
        root.addLayout(fonts)

        root.addLayout(self._help_row(QLabel("<b>Time Format</b>"), "how times are written: 24 hour is 14:30, 12 hour is 2:30 pm. the calendar, the task list, home and the time boxes follow it."))
        clock = Segmented([(k, v) for k, v in settings.TIME_FORMATS.items()], settings.get_time_format())
        clock.changed.connect(self._set_time_format)
        row = QHBoxLayout()
        row.addWidget(clock)
        row.addStretch(1)
        root.addLayout(row)

        # Eye Rest
        root.addLayout(self._help_row(self._heading("Eye Rest"), "a reminder to look away from the screen after every 20 minutes of studying."))
        eye = settings.get_eye_rest()
        row = QHBoxLayout()
        row.addWidget(self._field("Rest Length (Seconds)", self._spin(5, 300, eye["rest_seconds"], lambda v: settings.set_eye_rest(rest_seconds=v)), "how long each eye rest lasts"))
        row.addWidget(self._field("Skips Allowed in a Row", self._spin(0, 10, eye["max_skips"], lambda v: settings.set_eye_rest(max_skips=v)),
                                  "after this many skipped rests in a row, the next reminder becomes a required rest"))
        row.addWidget(self._field("Required Rest (Minutes)", self._spin(1, 60, eye["required_minutes"], lambda v: settings.set_eye_rest(required_minutes=v)),
                                  "how long the required rest lasts; it cannot be skipped"))
        sound = Switch("Sound", eye["sound"], self.colors)
        sound.setToolTip("a short beep when a rest starts and ends")
        sound.toggled.connect(lambda v: settings.set_eye_rest(sound=bool(v)))
        row.addWidget(sound, 0, Qt.AlignBottom)
        row.addStretch(1)
        root.addLayout(row)

        # Quizzes
        root.addLayout(self._help_row(self._heading("Quizzes"), "a speed round gives you a number of seconds for each question, so a round of 8 questions at 5 seconds has 40 seconds. this replaces the time limit written in the study guide."))
        quiz = settings.get_quiz()
        row = QHBoxLayout()
        spin = self._spin(1, 120, quiz["speed_seconds"], lambda v: settings.set_quiz(speed_seconds=v), enabled=not quiz["use_guide_time"])
        row.addWidget(self._field("Seconds per Question", spin, "the time of a speed round is this many seconds for each of its questions"))
        guide = Switch("Use the Guide's Own Time Limit", quiz["use_guide_time"], self.colors)
        guide.setToolTip("uses the total time written in each study guide instead of the seconds per question")
        guide.toggled.connect(lambda v: (settings.set_quiz(use_guide_time=bool(v)), spin.setEnabled(not v)))
        row.addWidget(guide, 0, Qt.AlignBottom)
        row.addStretch(1)
        root.addLayout(row)

        # Home
        root.addLayout(self._help_row(self._heading("Home"), "home shows a countdown tile, in the course's color, for each exam. a midterm shows this many days before its own day; the finals all show this many days before the first final. 0 hides them."))
        home = settings.get_home()
        row = QHBoxLayout()
        row.addWidget(self._field("Midterm Countdown Starts (Days Before)", self._spin(0, 120, home["midterm_days"], lambda v: settings.set_home(midterm_days=v)),
                                  "how many days before a midterm its countdown tile shows on home"))
        row.addWidget(self._field("Final Exam Countdown Starts (Days Before the First Final)", self._spin(0, 120, home["final_days"], lambda v: settings.set_home(final_days=v)),
                                  "how many days before the first final the countdown tiles of all finals show on home"))
        row.addStretch(1)
        root.addLayout(row)

        root.addWidget(self.more)
        self.more.show()
        root.addStretch(1)

    def _help_row(self, heading, tip):
        """A heading with its explanation in a ? at the right (qtui/widgets.HelpDot)."""
        from qtui.widgets import with_help
        return with_help(heading, tip, self.colors)

    def _heading(self, name):
        lab = self._label(name, "h2")
        self.headings[name] = lab
        return lab

    def _tabs(self):
        """The bar of section links under the title: one link each, the first one marked."""
        holder = QWidget()
        holder.setObjectName("page")
        col = QVBoxLayout(holder)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        row_host = QWidget()
        row_host.setObjectName("page")
        row = FlowLayout(row_host, 0, 0)
        for i, name in enumerate(OWN_SECTIONS + self.more_names()):
            b = QPushButton(name)
            b.setObjectName("tab")
            b.setProperty("on", i == 0)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, n=name: self.jump(n))
            row.addWidget(b)
        col.addWidget(row_host)
        line = QFrame()
        line.setObjectName("tabline")
        col.addWidget(line)
        return holder

    @staticmethod
    def more_names():
        from qtui.pages.settings_more import SECTIONS
        return list(SECTIONS)

    @staticmethod
    def _remove(widget):
        widget.hide()                      # gone from the screen at once, deleted when the event loop is free
        widget.setParent(None)
        widget.deleteLater()

    def _drop(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                self._remove(item.widget())
            elif item.layout():
                self._drop(item.layout())

    # ---- changes ----
    def _set_appearance(self, key):
        settings.set_appearance(key)
        self.appearance_changed.emit()

    def _set_theme(self, key):
        settings.set_color_theme(key)
        self.appearance_changed.emit()

    def _set_time_format(self, key):
        settings.set_time_format(key)
        self.appearance_changed.emit()

    def _set_font(self, key):
        settings.set_font(key)
        self.appearance_changed.emit()
