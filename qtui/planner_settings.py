"""The study planner's settings (native): a window opened by the gear beside the term box of the Calendar. The planner places study time only between the wake and bed times of each day, never in a break;
the warning when work does not fit, the time zone and the smallest study block are here too (all the logic is `planner.store`)."""
from datetime import time as dtime

from PySide6.QtCore import QTime, Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QSpinBox, QTimeEdit, QVBoxLayout, QWidget

from core import settings
from qtui.widgets import DayTimeSlider, Switch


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
    def showEvent(self, e):
        """Every line fits: the window is at least as wide as the widest row of its contents needs (plus the scroll bar), so nothing is cut at the right."""
        super().showEvent(e)
        need = self.content.minimumSizeHint().width() + self.scroll.verticalScrollBar().sizeHint().width() + self.layout().contentsMargins().left() + self.layout().contentsMargins().right() + 4
        if need > self.minimumWidth():
            self.setMinimumWidth(need)
        if self.width() < need:
            self.resize(need, self.height())

    def __init__(self, colors, parent=None):
        super().__init__(parent)
        from planner import timeutil
        from planner.models import MIN_BLOCK_RANGE, WEEKDAYS
        import zoneinfo
        self.setWindowTitle("Study Planner Settings")
        self.setMinimumWidth(640)
        outer = QVBoxLayout(self)
        scroll = QScrollArea()                                                      # the settings scroll; the Save and Close buttons stay below
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)                  # never sideways: the window is as wide as its contents need (`showEvent`), long text wraps
        content = QWidget()
        scroll.setWidget(content)
        self.scroll, self.content = scroll, content
        outer.addWidget(scroll, 1)
        lay = QVBoxLayout(content)
        lay.setSpacing(8)
        self.resize(800, 760)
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
        self.effort = Switch("Plan More Time When Quizzes Go Badly", settings.get_planner_quiz_effort(), colors)
        self.effort.setToolTip("when on, auto-plan gives a course 25 % more study time when its quiz average (unaided) is below 60 %, 50 % more below 40 %, and 10 % less at 80 % or more; a course with no quiz taken is planned as estimated")
        self.effort.toggled.connect(lambda v: settings.set_planner_quiz_effort(bool(v)))
        self.spread = Switch("Spread Study Until the Due Date", settings.get_planner_spread(), colors)
        self.spread.setToolTip("when on, auto-plan shares the time of a task over all the days until its due date (weekends too when they are on); when off, it uses the first free days")
        self.spread.toggled.connect(lambda v: settings.set_planner_spread(bool(v)))
        self.auto_block = Switch("Choose the Length of Study Blocks for Me", settings.get_planner_auto_block(), colors)
        self.auto_block.setToolTip("when on, auto-plan picks the block length of each task: homework and projects get the preferred block, exam review gets shorter blocks on more days (shorter still when the quizzes of the course are failed), "
                                   "quizzes and reading an hour at most, and blocks grow when few days are left; when off, every task gets the preferred block")
        self.auto_block.toggled.connect(lambda v: settings.set_planner_auto_block(bool(v)))
        lay.addWidget(self.weekends)
        lay.addWidget(self.breaks)
        lay.addWidget(self.spread)
        lay.addWidget(self.auto_block)
        lay.addWidget(self.effort)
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
        tzrow = QHBoxLayout()                                                       # the time zone on a row of its own, the two block lengths below it: side by side they were wider than the window
        tzrow.addWidget(_field("Time Zone", self.tz), 1)
        tzrow.addStretch(0)
        lay.addLayout(tzrow)
        row = QHBoxLayout()
        row.setSpacing(24)
        row.addWidget(_field("Minimum Study Block (Minutes)", self.block, "free time shorter than this is not used for planning"))
        self.goal_block = QSpinBox()
        self.goal_block.setRange(30, 480)
        self.goal_block.setSingleStep(15)
        self.goal_block.setFixedWidth(140)
        self.goal_block.setValue(settings.get_planner_block())
        self.goal_block.valueChanged.connect(lambda v: settings.set_planner_block(int(v)))
        row.addWidget(_field("Preferred Study Block (Minutes)", self.goal_block, "auto-plan cuts a task into blocks of about this length: a long block means fewer blocks and less switching between topics"))
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(QLabel("<b>Daily Times</b>"))
        lay.addWidget(_caption("Study is planned from the time you start studying until bed. A bed time after midnight (such as 00:30) belongs to the night of that day."))
        legend = QHBoxLayout()
        for color, name in (("#f5a524", "Wake Up"), ("#4c8dff", "Start Studying"), ("#7c6aff", "Bed")):
            dot = QLabel("●")
            dot.setStyleSheet(f"color: {color}; background: transparent;")
            legend.addWidget(dot)
            legend.addWidget(QLabel(name))
            legend.addSpacing(12)
        legend.addStretch(1)
        lay.addLayout(legend)
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(2)
        grid.addWidget(DayTimeSlider(colors, ruler=True), 0, 1)
        self.sliders, self.sums = [], []
        for i, name in enumerate(WEEKDAYS):
            grid.addWidget(QLabel(name), i + 1, 0)
            slider = DayTimeSlider(colors)
            summary = QLabel()
            summary.setObjectName("muted")
            summary.setMinimumWidth(190)
            slider.changed.connect(lambda s=slider, lab=summary: lab.setText(s.summary()))
            self.sliders.append(slider)
            self.sums.append(summary)
            grid.addWidget(slider, i + 1, 1)
            grid.addWidget(summary, i + 1, 2)
        grid.setColumnStretch(1, 1)
        lay.addLayout(grid)
        lay.addWidget(QLabel("<b>Travel to Class</b>"))
        lay.addWidget(_caption("Minutes of travel before and after every class; the Calendar shows them as busy time next to the class."))
        self.travel_before, self.travel_after = QSpinBox(), QSpinBox()
        crow = QHBoxLayout()
        for spin, caption in ((self.travel_before, "Before Each Class (Minutes)"), (self.travel_after, "After Each Class (Minutes)")):
            spin.setRange(0, 240)
            spin.setSingleStep(5)
            spin.setFixedWidth(140)
            crow.addWidget(_field(caption, spin))
        crow.addStretch(1)
        lay.addLayout(crow)
        lay.addWidget(QLabel("<b>Personal Time</b>"))
        lay.addWidget(_caption("Things you do every day that are not study (a shower, meals ...). They show on the Calendar, and Auto-Plan leaves them alone. When one overlaps a class or an event, "
                               "it moves the shortest way to the nearest free time (up to 3 hours); with no room that day it is left out."))
        self.personal_box = QVBoxLayout()
        self.personal_box.setSpacing(6)
        lay.addLayout(self.personal_box)
        self.personal_rows = []
        add = QPushButton("Add Personal Time")
        add.clicked.connect(lambda: self._personal_row({"name": "New Item", "start": "12:00", "minutes": 30, "on": True}))
        addrow = QHBoxLayout()
        addrow.addWidget(add)
        addrow.addStretch(1)
        lay.addLayout(addrow)
        lay.addStretch(1)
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
        outer.addLayout(buttons)
        outer.addWidget(self.planner_msg)
        self.reload_planner()

    def _personal_row(self, item):
        """One line of the personal time: on, name, the time it starts, how long, and a button to take it away."""
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        on = QCheckBox()
        on.setChecked(bool(item.get("on", True)))
        on.setToolTip("turn this off to keep it without using it")
        name = QLineEdit(item["name"])
        name.setPlaceholderText("Shower")
        start = QTimeEdit()
        start.setDisplayFormat(settings.qt_time_format())
        hh, mm = item["start"].split(":")
        start.setTime(QTime(int(hh), int(mm)))
        start.setToolTip("the time of day you like to do it")
        start.setFixedWidth(120)
        length = QSpinBox()
        length.setRange(5, 600)
        length.setSingleStep(5)
        length.setSuffix(" min")
        length.setValue(int(item["minutes"]))
        length.setFixedWidth(120)
        length.setToolTip("how long it takes")
        remove = QPushButton("Remove")
        remove.setToolTip("takes this personal time away")
        remove.clicked.connect(lambda: self._personal_remove(row))
        for w, stretch in ((on, 0), (name, 1), (start, 0), (length, 0), (remove, 0)):
            h.addWidget(w, stretch)
        self.personal_box.addWidget(row)
        self.personal_rows.append((row, on, name, start, length))

    def _personal_remove(self, row):
        self.personal_rows = [r for r in self.personal_rows if r[0] is not row]
        row.setParent(None)
        row.deleteLater()

    def _personal_items(self):
        """The rows as the saved list; ValueError when a row has no name."""
        out = []
        for _row, on, name, start, length in self.personal_rows:
            if not name.text().strip():
                raise ValueError("Give every personal time a name (or remove it).")
            out.append({"name": name.text().strip(), "start": f"{start.time().hour():02d}:{start.time().minute():02d}", "minutes": int(length.value()), "on": on.isChecked()})
        return out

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
        before, after = settings.get_class_commute()
        self.travel_before.setValue(before)
        self.travel_after.setValue(after)
        for row, *_rest in list(self.personal_rows):
            self._personal_remove(row)
        for item in settings.get_personal_time():
            self._personal_row(item)
        for i in range(len(WEEKDAYS)):
            w = cfg.awake.for_weekday(i)
            bed = w.bed.hour * 60 + w.bed.minute + (1440 if w.crosses_midnight else 0)
            self.sliders[i].set_times(w.wake.hour * 60 + w.wake.minute, w.start.hour * 60 + w.start.minute, bed)
            self.sums[i].setText(self.sliders[i].summary())

    def _save_planner(self):
        """Validates everything first, then saves it (nothing is saved when anything is wrong)."""
        from planner import store
        from planner.models import AwakeTimes, DayWindow, PlannerError
        try:
            def at(minutes):
                minutes %= 1440
                return dtime(minutes // 60, minutes % 60)
            windows = []
            for slider in self.sliders:
                wake, study, bed = slider.times()
                windows.append(DayWindow(at(wake), at(bed), at(study) if study != wake else None))
            awake = AwakeTimes(tuple(windows))
            items = self._personal_items()                                         # checked first: nothing is saved when a name is missing
            tz = self.tz.currentData()
            if tz is None:
                raise PlannerError("Choose a time zone from the list.")
            store.set_timezone(tz)
            store.set_min_block(int(self.block.value()))
            store.set_awake(awake)
            settings.set_class_commute(self.travel_before.value(), self.travel_after.value())
            settings.set_personal_time(items)
            self._say("Planner setup saved.")
        except (PlannerError, ValueError) as e:
            self._say(str(e), ok=False)
