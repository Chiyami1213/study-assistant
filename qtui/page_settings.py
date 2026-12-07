"""The settings of one page, opened from the gear at the top right of that page (they used to be sections of the Settings page):
`QuizSettingsDialog` (the Quiz page: speed round time, the quiz types that count for the exam review) and `HomeSettingsDialog` (Home: when the exam countdown tiles start).
Every change is saved at once (`core.settings`); the page draws itself again when the window closes."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QSpinBox, QVBoxLayout, QWidget

from core import settings
from qtui.widgets import Switch, with_help

QUIZ_HELP = ("a speed round gives you a number of seconds for each question, so a round of 8 questions at 5 seconds has 40 seconds. this replaces the time limit written in the study guide. "
             "count for exam review: a study guide counts as quizzed on home and the course's exams once any of the ticked quiz types of it is taken (conceptual questions and speed round to start with).")
HOME_HELP = "home shows a countdown tile, in the course's color, for each exam. a midterm shows this many days before its own day; the finals all show this many days before the first final. 0 hides them."
REVIEW_TYPES = (("concept", "Conceptual Questions"), ("speed", "Speed Round"), ("guided", "Guided Practice"), ("closed", "Closed-Book Round"))


def gear_button(on_click, tip):
    """The gear at the top right of a page that opens its settings."""
    from PySide6.QtWidgets import QToolButton
    from qtui import icons
    b = QToolButton()
    b.setIcon(icons.icon("Settings", icons.text_color(), 22))
    b.setObjectName("circle")
    b.setFixedSize(40, 40)
    b.setCursor(Qt.PointingHandCursor)
    b.setToolTip(tip)
    b.clicked.connect(lambda _=False: on_click())
    return b


def _spin(low, high, value, on_change, enabled=True):
    s = QSpinBox()
    s.setRange(low, high)
    s.setValue(value)
    s.setEnabled(enabled)
    s.setFixedWidth(130)
    s.valueChanged.connect(on_change)
    return s


def _field(caption, widget, tip):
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


class _PageSettings(QDialog):
    def __init__(self, title, help_text, colors, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(640)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(22, 18, 22, 16)
        self.lay.setSpacing(10)
        head = QLabel(title)
        head.setObjectName("h2")
        self.lay.addLayout(with_help(head, help_text, colors))
        self.colors = colors

    def finish(self):
        self.lay.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.accept)
        self.lay.addWidget(buttons)


class QuizSettingsDialog(_PageSettings):
    """Quiz Settings: the seconds per question of a speed round (or the guide's own time) and Count for Exam Review (`settings.get_quiz()['review_parts']`, at least one ticked)."""

    def __init__(self, colors, parent=None):
        super().__init__("Quiz Settings", QUIZ_HELP, colors, parent)
        quiz = settings.get_quiz()
        row = QHBoxLayout()
        spin = _spin(1, 120, quiz["speed_seconds"], lambda v: settings.set_quiz(speed_seconds=v), enabled=not quiz["use_guide_time"])
        row.addWidget(_field("Seconds per Question", spin, "the time of a speed round is this many seconds for each of its questions"))
        guide = Switch("Use the Guide's Own Time Limit", quiz["use_guide_time"], colors)
        guide.setToolTip("uses the total time written in each study guide instead of the seconds per question")
        guide.toggled.connect(lambda v: (settings.set_quiz(use_guide_time=bool(v)), spin.setEnabled(not v)))
        row.addWidget(guide, 0, Qt.AlignBottom)
        row.addStretch(1)
        self.lay.addLayout(row)
        self.lay.addWidget(QLabel("<b>Count for Exam Review</b>"))
        types = QHBoxLayout()
        types.setSpacing(18)
        self.review_boxes = {}
        for key, name in REVIEW_TYPES:
            box = QCheckBox(name)
            box.setChecked(key in quiz["review_parts"])
            box.setToolTip("a study guide counts as quizzed for the exam review (home and the course's exams) once any ticked quiz type of it is taken")
            box.toggled.connect(self._set_review_parts)
            self.review_boxes[key] = box
            types.addWidget(box)
        types.addStretch(1)
        self.lay.addLayout(types)
        self.finish()

    def _set_review_parts(self, _checked=None):
        """The quiz types that count for the exam review; at least one stays ticked."""
        parts = [k for k, b in self.review_boxes.items() if b.isChecked()]
        if not parts:
            sender = self.sender()
            sender.blockSignals(True)
            sender.setChecked(True)
            sender.blockSignals(False)
            return
        settings.set_quiz(review_parts=parts)


class HomeSettingsDialog(_PageSettings):
    """Home Settings: how many days before a midterm, and before the first final, the countdown tiles show."""

    def __init__(self, colors, parent=None):
        super().__init__("Home Settings", HOME_HELP, colors, parent)
        home = settings.get_home()
        row = QHBoxLayout()
        self.midterm = _spin(0, 120, home["midterm_days"], lambda v: settings.set_home(midterm_days=v))
        self.final = _spin(0, 120, home["final_days"], lambda v: settings.set_home(final_days=v))
        row.addWidget(_field("Midterm Countdown Starts (Days Before)", self.midterm, "how many days before a midterm its countdown tile shows on home"))
        row.addWidget(_field("Final Exam Countdown Starts (Days Before the First Final)", self.final, "how many days before the first final the countdown tiles of all finals show on home"))
        row.addStretch(1)
        self.lay.addLayout(row)
        self.finish()
