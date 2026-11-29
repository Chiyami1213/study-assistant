"""The study planner's settings (native): a window opened by the gear beside the term box of the Calendar. The planner places study time only between the wake and bed times of each day, never in a break;
the warning when work does not fit, the time zone and the smallest study block are here too (all the logic is `planner.store`)."""
from datetime import time as dtime

from PySide6.QtCore import QTime
from PySide6.QtWidgets import QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox, QTimeEdit, QVBoxLayout, QWidget

from core import settings
from qtui.widgets import Switch


def _caption(text):
    lab = QLabel(text)
    lab.setObjectName("caption")
    lab.setWordWrap(True)
    return lab


def _field(caption, widget, tip=""):
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(4)
    lab = QLabel(caption)
    if tip:
        lab.setToolTip(tip)
        widget.setToolTip(tip)
    lay.addWidget(lab)
    lay.addWidget(widget)
    return box


class PlannerSettingsDialog(QDialog):
    def __init__(self, colors, parent=None):
        super().__init__(parent)
        from planner import timeutil
        from planner.models import MIN_BLOCK_RANGE, WEEKDAYS
        import zoneinfo
        self.setWindowTitle("Study Planner Settings")
        self.setMinimumWidth(640)
        lay = QVBoxLayout(self)
        lay.setSpacing(8)
        title = QLabel("Study Planner")
        title.setObjectName("h1")
        lay.addWidget(title)
        lay.addWidget(_caption("The planner places study time only between your wake and bed times, and never in a break. The term dates and breaks are set in Calendar > Edit Schedule."))
        self.term_line = _caption("")
        lay.addWidget(self.term_line)
        self.fit = Switch("Warn When Work Does Not Fit", settings.get_fit_warning(), colors)
        self.fit.setToolTip("the warning above the Calendar when a task cannot be finished before its deadline; its Don't Show Again button turns it off")
        self.fit.toggled.connect(lambda v: settings.set_fit_warning(bool(v)))
        lay.addWidget(self.fit)
        study = settings.get_planner_study()
        self.weekends = Switch("Study on Weekends", study["weekends"], colors)
        self.weekends.setToolTip("when on, Auto-Plan and the free time use Saturdays and Sundays; when off, schoolwork is not planned on weekends (personal tasks still can be)")
        self.weekends.toggled.connect(lambda v: settings.set_planner_study(weekends=bool(v)))
        self.breaks = Switch("Study During Breaks and Holidays", study["breaks"], colors)
        self.breaks.setToolTip("when on, Auto-Plan and the free time use the days of your breaks (Fall Break, Thanksgiving ...); when off, only personal tasks are planned there")
        self.breaks.toggled.connect(lambda v: settings.set_planner_study(breaks=bool(v)))
        lay.addWidget(self.weekends)
        lay.addWidget(self.breaks)
        zones = timeutil.zones_by_offset(zoneinfo.available_timezones())
        self.tz = QComboBox()
        self.tz.setEditable(True)
        self.tz.setInsertPolicy(QComboBox.NoInsert)
        for z in zones:
            self.tz.addItem(timeutil.zone_label(z), z)
        self.tz.setMinimumWidth(320)
        self.tz.setToolTip("all planned times are kept in utc and shown in this time zone; type a place or an offset such as utc-5 to search")
        self.block = QSpinBox()
        self.block.setRange(*MIN_BLOCK_RANGE)
        self.block.setSingleStep(5)
        self.block.setFixedWidth(140)
        row = QHBoxLayout()
        row.addWidget(_field("Time Zone", self.tz), 2)
        row.addWidget(_field("Minimum Study Block (Minutes)", self.block, "free time shorter than this is not used for planning"))
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(QLabel("<b>Daily Times</b>"))
        lay.addWidget(_caption("Study is planned from the time you start studying until bed. A bed time after midnight (such as 00:30) belongs to the night of that day."))
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        for col, head in enumerate(("Wake Up", "Start Studying", "Bed")):
            grid.addWidget(QLabel(head), 0, col + 1)
        self.wake, self.study, self.bed = [], [], []
        for i, name in enumerate(WEEKDAYS):
            grid.addWidget(QLabel(name), i + 1, 0)
            w, s, b = QTimeEdit(), QTimeEdit(), QTimeEdit()
            for edit, tip in ((w, f"{name.lower()}: when you wake up"), (s, f"{name.lower()}: when you start studying; study is planned from here"), (b, f"{name.lower()}: when you go to bed")):
                edit.setDisplayFormat(settings.qt_time_format())
                edit.setToolTip(tip)
                edit.setFixedWidth(130)
            self.wake.append(w)
            self.study.append(s)
            self.bed.append(b)
            grid.addWidget(w, i + 1, 1)
            grid.addWidget(s, i + 1, 2)
            grid.addWidget(b, i + 1, 3)
        grid.setColumnStretch(4, 1)
        lay.addLayout(grid)
        self.planner_msg = _caption("")
        self.planner_msg.hide()
        buttons = QHBoxLayout()
        save = QPushButton("Save Planner Setup")
        save.setObjectName("primary")
        save.clicked.connect(self._save_planner)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        buttons.addWidget(save)
        buttons.addWidget(close)
        buttons.addStretch(1)
        lay.addLayout(buttons)
        lay.addWidget(self.planner_msg)
        self.reload_planner()

    def _say(self, text, ok=True):
        self.planner_msg.setText(text)
        self.planner_msg.setStyleSheet(f"color: {'#3fb870' if ok else '#e5484d'};")
        self.planner_msg.setVisible(bool(text))

    def reload_planner(self):
        """The saved setup into the boxes."""
        from planner import store
        from planner.models import WEEKDAYS
        cfg = store.load_config()
        term = cfg.term
        self.term_line.setText(f"Term: {term.start:%b %d, %Y} to {term.classes_end:%b %d, %Y}, exams until {term.exams_end:%b %d, %Y}"
                               + ("" if store.term_configured() else " (the app's default dates until you save yours)")
                               + (f" · Breaks: {', '.join(b.name for b in term.breaks)}" if term.breaks else " · No breaks"))
        self.tz.setCurrentIndex(max(self.tz.findData(term.tz), 0))
        self.block.setValue(cfg.min_block_minutes)
        for i in range(len(WEEKDAYS)):
            w = cfg.awake.for_weekday(i)
            self.wake[i].setTime(QTime(w.wake.hour, w.wake.minute))
            self.study[i].setTime(QTime(w.start.hour, w.start.minute))
            self.bed[i].setTime(QTime(w.bed.hour, w.bed.minute))

    def _save_planner(self):
        """Validates everything first, then saves it (nothing is saved when anything is wrong)."""
        from planner import store
        from planner.models import AwakeTimes, DayWindow, PlannerError
        try:
            def at(edit):
                return dtime(edit.time().hour(), edit.time().minute())
            awake = AwakeTimes(tuple(DayWindow(at(self.wake[i]), at(self.bed[i]), at(self.study[i]) if at(self.study[i]) != at(self.wake[i]) else None) for i in range(7)))
            tz = self.tz.currentData()
            if tz is None:
                raise PlannerError("Choose a time zone from the list.")
            store.set_timezone(tz)
            store.set_min_block(int(self.block.value()))
            store.set_awake(awake)
            self._say("Planner setup saved.")
        except PlannerError as e:
            self._say(str(e), ok=False)
