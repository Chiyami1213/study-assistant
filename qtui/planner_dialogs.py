"""The windows of the Calendar (native): the terms and their holidays, the weekly class times (Edit Schedule), activities and their weekly times, a new study session or event, a study session, an event, a class
or an activity (this day only, or every week), deleting a repeating one, logging time, the default estimates, and the menu windows of the blocks on the left (details, rename, color, delete).
The logic is the planner's own (`planner.service`, `planner.commit_store`, `planner.actions` ...); these windows only ask and call it, as the classic page's windows did."""
from datetime import date, datetime, time, timedelta

from PySide6.QtCore import QDate, QTime, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDateEdit, QDialog, QFormLayout, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QProgressBar,
                               QPushButton, QSpinBox, QTableWidget, QTableWidgetItem, QTimeEdit, QVBoxLayout, QWidget)

from core import crud, settings
from planner import actions as A
from planner import commit_store, service, session_store, store, task_store, tasks as T, timeutil, track_store
from planner.models import DayWindow, PlannerError
from planner import plan_grid

LEVEL_LABEL = {"green": "Comfortable", "yellow": "Tight", "red": "Does Not Fit"}


# ------------------------------------------------------------------------------------------------------ small helpers
def qdate(d):
    return QDate(d.year, d.month, d.day)


def pdate(q):
    return date(q.year(), q.month(), q.day())


def qtime(t):
    return QTime(t.hour, t.minute)


def ptime(q):
    return time(q.hour(), q.minute())


def date_edit(d):
    from qtui.widgets import pick_date
    return pick_date(QDateEdit(qdate(d)))


def time_edit(t):
    e = QTimeEdit(qtime(t))
    e.setDisplayFormat(settings.qt_time_format())
    return e


def minutes_time(m):
    m = max(0, min(int(m), 24 * 60 - 1))
    return time(m // 60, m % 60)


def caption(text):
    lab = QLabel(text)
    lab.setObjectName("muted")
    lab.setWordWrap(True)
    return lab


def banner(name, color):
    """The title bar of a window, in the color of the course, the activity or the task."""
    lab = QLabel(name)
    lab.setStyleSheet(f"background: {color}; color: #ffffff; font-size: 17px; font-weight: 700; padding: 9px 14px; border-radius: 8px;")
    return lab


def color_for(course_id=None, ref=None, default="#6b7280"):
    prefs = settings.get_block_colors()
    if ref and prefs.get(ref):
        return prefs[ref]
    c = A._courses().get(course_id)
    return crud.course_color(c) if c else default


def warn(parent, title, text):
    QMessageBox.warning(parent, title, text)


def apply(parent, run, start, end, ignore_id, personal=False):
    """Runs a change (`run(force)` raises PlannerError when refused). Only a soft problem asks whether to go ahead; a hard one just says why. Returns True when it was done."""
    try:
        run(False)
        return True
    except PlannerError as e:
        problems = session_store.check_session(start, end, ignore_id, personal) if start and end else []
        if problems and not any(p.hard for p in problems):
            ask = QMessageBox.question(parent, "Place It Anyway?", str(e) + "\n\nPlace it anyway?")
            if ask == QMessageBox.Yes:
                try:
                    run(True)
                    return True
                except PlannerError as e2:
                    warn(parent, "Study Session", str(e2))
            return False
        warn(parent, "Study Session", str(e))
        return False


def choose_scope(parent, title, text, choices):
    """Asks which occurrences a change or a delete applies to: [(key, label)] -> the key, or None when cancelled."""
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(text)
    buttons = {box.addButton(label, QMessageBox.AcceptRole): key for key, label in choices}
    box.addButton("Cancel", QMessageBox.RejectRole)
    box.exec()
    return buttons.get(box.clickedButton())


class Dialog(QDialog):
    def __init__(self, title, parent=None, width=520):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(width)
        self.lay = QVBoxLayout(self)
        self.changed = False
        self.message = ""

    def footer(self, save_text="Save", delete_text=None, save_enabled=True):
        row = QHBoxLayout()
        self.delete_btn = None
        if delete_text:
            self.delete_btn = QPushButton(delete_text)
            self.delete_btn.setToolTip("delete")
            row.addWidget(self.delete_btn)
        row.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        self.save_btn = QPushButton(save_text)
        self.save_btn.setObjectName("primary")
        self.save_btn.setEnabled(save_enabled)
        row.addWidget(cancel)
        row.addWidget(self.save_btn)
        self.lay.addLayout(row)


# ------------------------------------------------------------------------------------------------------ terms
class TermsDialog(Dialog):
    """Choose, change, add and delete the terms (the active one decides the dates and which courses the left panel shows), and the holidays of a term."""

    def __init__(self, parent=None):
        super().__init__("Manage Terms", parent, 640)
        self.new_requested = False
        self.build()

    def build(self):
        while self.lay.count():
            item = self.lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._drop(item.layout())
        terms = settings.list_terms()
        active = settings.get_active_term()
        if terms:
            self.pick = QComboBox()
            for t in terms:
                self.pick.addItem(t["name"] + (" (Active)" if active and t["id"] == active["id"] else ""), t["id"])
            self.pick.setCurrentIndex(max(0, self.pick.findData(active["id"])) if active else 0)
            self.lay.addWidget(QLabel("Term"))
            self.lay.addWidget(self.pick)
            self.pick.currentIndexChanged.connect(self._term_form)
            self.form_host = QWidget()
            self.lay.addWidget(self.form_host)
            self._term_form()
        else:
            self.lay.addWidget(caption("No term yet. Add one, and the Calendar follows its dates."))
        add = QPushButton("Add New Term")
        add.setObjectName("primary" if not terms else "")
        add.setToolTip("a new term with its dates, wake-up and bedtime and holidays")
        add.clicked.connect(self._new)
        self.lay.addWidget(add, 0, Qt.AlignLeft)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        self.lay.addWidget(close, 0, Qt.AlignRight)

    def _drop(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _term_form(self):
        if self.form_host.layout():
            QWidget().setLayout(self.form_host.layout())
        tid = self.pick.currentData()
        term = next(t for t in settings.list_terms() if t["id"] == tid)
        active = settings.get_active_term()
        lay = QVBoxLayout(self.form_host)
        lay.setContentsMargins(0, 0, 0, 0)
        self.name = QLineEdit(term["name"])
        self.start, self.end, self.exam_end = (date_edit(date.fromisoformat(term[k])) for k in ("start", "end", "exam_end"))
        form = QFormLayout()
        form.addRow("Name", self.name)
        form.addRow("Classes Start", self.start)
        form.addRow("Classes End", self.end)
        form.addRow("End of Exam Period", self.exam_end)
        lay.addLayout(form)
        row = QHBoxLayout()
        save = QPushButton("Save Term")
        save.setObjectName("primary")
        make = QPushButton("Make Active")
        make.setEnabled(not (active and active["id"] == tid))
        make.setToolTip("the Calendar and its left panel show this term")
        delete = QPushButton("Delete Term")
        delete.setEnabled(not (active and active["id"] == tid))
        delete.setToolTip("the active term can not be deleted; no course or task is removed")
        for b in (save, make, delete):
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        save.clicked.connect(lambda: self._save(tid))
        make.clicked.connect(lambda: self._make_active(tid))
        delete.clicked.connect(lambda: self._delete(tid))
        self._holidays(lay)

    def _save(self, tid):
        start, end, exam_end = pdate(self.start.date()), pdate(self.end.date()), pdate(self.exam_end.date())
        if not (start <= end <= exam_end and self.name.text().strip()):
            warn(self, "Manage Terms", "The dates have to run from the first day of classes to the last day of classes to the end of exams, and the term needs a name.")
            return
        try:
            settings.update_term(tid, self.name.text().strip(), start.isoformat(), end.isoformat(), exam_end.isoformat())
        except ValueError as e:
            warn(self, "Manage Terms", str(e))
            return
        self.changed = True
        self.build()

    def _make_active(self, tid):
        self.anchor = A.switch_term(tid)
        self.changed = True
        self.build()

    def _delete(self, tid):
        settings.delete_term(tid)
        self.changed = True
        self.build()

    def _holidays(self, lay):
        first, last = pdate(self.start.date()), pdate(self.exam_end.date())
        lay.addWidget(QLabel("<b>Holidays and Breaks</b>"))
        inside = [h for h in crud.list_holidays() if h["end_date"] >= first.isoformat() and h["start_date"] <= last.isoformat()]
        if not inside:
            lay.addWidget(caption("No holidays in this term yet."))
        for h in inside:
            row = QHBoxLayout()
            same = h["start_date"] == h["end_date"]
            row.addWidget(QLabel(f"<b>{h['name']}</b> · {h['start_date']}" + ("" if same else f" to {h['end_date']}")), 1)
            rm = QPushButton("Remove")
            rm.clicked.connect(lambda _=False, hid=h["id"], name=h["name"]: self._remove_holiday(hid, name))
            row.addWidget(rm)
            lay.addLayout(row)
        row = QHBoxLayout()
        self.h_name = QLineEdit()
        self.h_name.setPlaceholderText("Fall Break")
        self.h_start, self.h_end = date_edit(first), date_edit(first)
        add = QPushButton("Add Holiday")
        add.clicked.connect(self._add_holiday)
        for w in (self.h_name, self.h_start, self.h_end, add):
            row.addWidget(w)
        lay.addLayout(row)

    def _remove_holiday(self, hid, name):
        if QMessageBox.question(self, "Remove", f"Remove {name}?") == QMessageBox.Yes:
            crud.delete_holiday(hid)
            self.changed = True
            self.build()

    def _add_holiday(self):
        s, e = pdate(self.h_start.date()), pdate(self.h_end.date())
        if not self.h_name.text().strip() or e < s:
            warn(self, "Holiday", "Give the break a name, and let it end on or after its first day.")
            return
        crud.add_holiday(self.h_name.text().strip(), s.isoformat(), e.isoformat())
        self.changed = True
        self.build()

    def _new(self):
        self.new_requested = True
        self.accept()


class NewTermDialog(Dialog):
    """A new term with everything that goes with it: the dates, the wake-up and bedtime to plan with, and the holidays."""

    def __init__(self, parent=None):
        super().__init__("Add New Term", parent, 620)
        self.anchor = None
        today = date.today()
        self.start, self.end, self.exam = date_edit(today), date_edit(today + timedelta(days=105)), date_edit(today + timedelta(days=115))
        self.name = QLineEdit()
        self.name.setPlaceholderText(settings.guess_term_name(today))
        form = QFormLayout()
        form.addRow("Classes Start", self.start)
        form.addRow("Classes End", self.end)
        form.addRow("End of Exam Period", self.exam)
        form.addRow("Name", self.name)
        awake = store.get_awake().for_weekday(0)
        self.wake, self.bed = time_edit(awake.wake), time_edit(awake.bed)
        self.wake.setToolTip("study is planned between these two times, on every day of this term")
        form.addRow("Wake-Up Time", self.wake)
        form.addRow("Bedtime", self.bed)
        self.lay.addLayout(form)
        self.lay.addWidget(QLabel("<b>Holidays and Breaks</b>"))
        self.lay.addWidget(caption("Add a row for each break (Fall Break, Thanksgiving). Nothing is planned on those days, except personal tasks."))
        self.holidays = QTableWidget(0, 3)
        self.holidays.setHorizontalHeaderLabels(["Name", "Starts (YYYY-MM-DD)", "Ends (YYYY-MM-DD)"])
        self.holidays.horizontalHeader().setStretchLastSection(True)
        self.holidays.setMaximumHeight(150)
        self.lay.addWidget(self.holidays)
        add = QPushButton("Add Row")
        add.clicked.connect(lambda: self.holidays.insertRow(self.holidays.rowCount()))
        self.lay.addWidget(add, 0, Qt.AlignLeft)
        self.active = QCheckBox("Make It the Active Term")
        self.active.setChecked(True)
        self.active.setToolTip("the Calendar, the planner and the lists follow it, with this wake-up time and bedtime")
        self.lay.addWidget(self.active)
        self.problem = caption("")
        self.problem.setStyleSheet("color: #e0a030;")
        self.lay.addWidget(self.problem)
        self.footer("Add Term")
        self.save_btn.clicked.connect(self._add)

    def _rows(self):
        out = []
        for r in range(self.holidays.rowCount()):
            cells = [(self.holidays.item(r, c).text().strip() if self.holidays.item(r, c) else "") for c in range(3)]
            if cells[0] and cells[1] and cells[2]:
                out.append(cells)
        return out

    def _add(self):
        s, e, x = pdate(self.start.date()), pdate(self.end.date()), pdate(self.exam.date())
        wake, bed = ptime(self.wake.time()), ptime(self.bed.time())
        problems = []
        if not (s <= e <= x):
            problems.append("The dates have to run from the first day of classes to the last day of classes to the end of exams.")
        try:
            DayWindow(wake, bed)
        except PlannerError as err:
            problems.append(str(err))
        rows = []
        for name, a, b in self._rows():
            try:
                da, db = date.fromisoformat(a), date.fromisoformat(b)
            except ValueError:
                problems.append(f"{name}: write the dates as YYYY-MM-DD.")
                continue
            if db < da:
                problems.append(f"{name}: it ends before it starts.")
            rows.append((name, da, db))
        if problems:
            self.problem.setText("\n".join(problems))
            return
        try:
            new_id = settings.add_term((self.name.text().strip() or settings.guess_term_name(s)), s.isoformat(), e.isoformat(), x.isoformat(),
                                       awake={"wake": timeutil.fmt_hhmm(wake), "bed": timeutil.fmt_hhmm(bed)})
        except ValueError as err:
            self.problem.setText(str(err))
            return
        for name, da, db in rows:
            crud.add_holiday(name, da.isoformat(), db.isoformat())
        if self.active.isChecked():
            self.anchor = A.switch_term(new_id)
        self.changed = True
        self.accept()


# ------------------------------------------------------------------------------------------------------ the schedule: class times, activities, weekly times
class ScheduleDialog(Dialog):
    """Edit Schedule: the weekly class times of the courses (see them, remove one, add one)."""

    def __init__(self, parent=None):
        super().__init__("Edit Schedule", parent, 620)
        self.build()

    def build(self):
        while self.lay.count():
            item = self.lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                while item.layout().count():
                    w = item.layout().takeAt(0).widget()
                    if w:
                        w.deleteLater()
        self.lay.addWidget(caption("The terms (semesters) are managed from the term list above the calendar: choose Manage Terms. Holidays and breaks are managed with the terms."))
        self.lay.addWidget(QLabel("<b>Class Times</b>"))
        courses = {c["id"]: c for c in crud.list_courses(section=None)}
        meetings = crud.list_meetings()
        if not meetings:
            self.lay.addWidget(caption("No class times yet."))
        for m in meetings:
            course = courses.get(m["course_id"])
            row = QHBoxLayout()
            row.addWidget(QLabel(f"<b>{crud.label(course) if course else 'Removed Course'}</b> · {crud.meeting_days_label(m)} · {m['start_time']} - {m['end_time']}"
                                 + (f" · {m['location']}" if m["location"] else "")), 1)
            rm = QPushButton("Remove")
            rm.clicked.connect(lambda _=False, mid=m["id"]: self._remove(mid))
            row.addWidget(rm)
            host = QWidget()
            host.setLayout(row)
            self.lay.addWidget(host)
        self.lay.addWidget(QLabel("<b>Add Class Time</b>"))
        active = crud.courses_by_status("Active")
        if not active:
            self.lay.addWidget(caption("Add an active course first."))
        else:
            self.course = QComboBox()
            for c in active:
                self.course.addItem(crud.label(c), c["id"])
            self.days = []
            drow = QHBoxLayout()
            for i, name in enumerate(crud.DAY_ABBR):
                box = QCheckBox(name)
                box.setChecked(i in (1, 3))
                self.days.append(box)
                drow.addWidget(box)
            self.t_start, self.t_end = time_edit(time(9, 30)), time_edit(time(10, 45))
            self.where = QLineEdit()
            self.where.setPlaceholderText("Clough 102")
            form = QFormLayout()
            form.addRow("Course", self.course)
            host = QWidget()
            host.setLayout(drow)
            form.addRow("Days", host)
            form.addRow("Start Time", self.t_start)
            form.addRow("End Time", self.t_end)
            form.addRow("Location (Optional)", self.where)
            self.lay.addLayout(form)
            add = QPushButton("Add Class Time")
            add.setObjectName("primary")
            add.clicked.connect(self._add)
            self.lay.addWidget(add, 0, Qt.AlignLeft)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        self.lay.addWidget(close, 0, Qt.AlignRight)

    def _remove(self, mid):
        if QMessageBox.question(self, "Remove", "Remove this class time and every change made to single days?") == QMessageBox.Yes:
            crud.delete_meeting(mid)
            self.changed = True
            self.build()

    def _add(self):
        days = [i for i, b in enumerate(self.days) if b.isChecked()]
        a, b = ptime(self.t_start.time()), ptime(self.t_end.time())
        if not days or b <= a:
            warn(self, "Add Class Time", "Choose the days, and let the class end after it starts.")
            return
        crud.add_meeting(self.course.currentData(), days, a.strftime("%H:%M"), b.strftime("%H:%M"), self.where.text().strip())
        self.changed = True
        self.build()


class ActivityDialog(Dialog):
    def __init__(self, parent=None):
        super().__init__("Add Activity", parent, 420)
        self.name, self.where = QLineEdit(), QLineEdit()
        self.name.setPlaceholderText("Gym")
        self.color = "#0f766e"
        self.color_btn = QPushButton("Choose Color")
        self.color_btn.clicked.connect(self._pick)
        self._paint()
        self.busy, self.breaks = QCheckBox("Blocks Study Time"), QCheckBox("Also Happens in Breaks")
        self.busy.setChecked(True)
        self.busy.setToolTip("off: it shows on the calendar, but study may be planned over it")
        self.breaks.setToolTip("work, for example, goes on during a break")
        form = QFormLayout()
        form.addRow("Name", self.name)
        form.addRow("Location (Optional)", self.where)
        form.addRow("Color", self.color_btn)
        self.lay.addLayout(form)
        self.lay.addWidget(self.busy)
        self.lay.addWidget(self.breaks)
        self.lay.addWidget(caption("Then drag the activity from the left onto the calendar to add its weekly time."))
        self.footer("Add Activity", save_enabled=False)
        self.name.textChanged.connect(lambda t: self.save_btn.setEnabled(bool(t.strip())))
        self.save_btn.clicked.connect(self._save)

    def _paint(self):
        self.color_btn.setStyleSheet(f"background: {self.color}; color: #ffffff; border: none;")

    def _pick(self):
        c = QColorDialog.getColor(QColor(self.color), self)
        if c.isValid():
            self.color = c.name()
            self._paint()

    def _save(self):
        try:
            commit_store.add_activity(self.name.text().strip(), self.color, self.where.text().strip(), self.busy.isChecked(), self.breaks.isChecked())
        except PlannerError as e:
            warn(self, "Add Activity", str(e))
            return
        self.changed = True
        self.accept()


class MeetingDialog(Dialog):
    """Weekly class time of a course, or weekly time of an activity, from a block dropped on the calendar (the day and time it landed on are the start)."""

    def __init__(self, owner, owner_id, day, start_minutes, parent=None):
        super().__init__("Add Weekly Time", parent, 440)
        self.owner, self.owner_id = owner, owner_id
        if owner == "course":
            c = A._courses().get(owner_id)
            name = crud.label(c) if c else "Course"
        else:
            a = next((x for x in commit_store.list_activities() if x["id"] == owner_id), None)
            name = a["name"] if a else "Activity"
        self.lay.addWidget(QLabel(f"<b>{name}</b>"))
        drow = QHBoxLayout()
        self.days = []
        for i, d in enumerate(crud.DAY_ABBR):
            box = QCheckBox(d)
            box.setChecked(i == day.weekday())
            self.days.append(box)
            drow.addWidget(box)
        host = QWidget()
        host.setLayout(drow)
        self.lay.addWidget(host)
        end_default = min(start_minutes + 75 if owner == "course" else start_minutes + 60, 1439)
        self.t_start, self.t_end = time_edit(minutes_time(start_minutes)), time_edit(minutes_time(end_default))
        self.where = QLineEdit()
        self.last_on = QCheckBox("Ends on a Date")
        self.last = date_edit(day + timedelta(days=84))
        self.last.setEnabled(False)
        self.last_on.toggled.connect(self.last.setEnabled)
        form = QFormLayout()
        form.addRow("Start", self.t_start)
        form.addRow("End", self.t_end)
        form.addRow("Location (Optional)", self.where)
        form.addRow(self.last_on, self.last)
        self.lay.addLayout(form)
        self.footer("Add to Schedule")
        self.save_btn.clicked.connect(self._save)

    def _save(self):
        days = [i for i, b in enumerate(self.days) if b.isChecked()]
        a, b = ptime(self.t_start.time()), ptime(self.t_end.time())
        if not days or b <= a:
            warn(self, "Add Weekly Time", "Choose the days, and let it end after it starts.")
            return
        problem = A.save_meeting(self.owner, self.owner_id, days, a, b, self.where.text().strip(), pdate(self.last.date()) if self.last_on.isChecked() else None)
        if problem:
            warn(self, "Add Weekly Time", problem)
            return
        self.message = "Added to the schedule."
        self.changed = True
        self.accept()


# ------------------------------------------------------------------------------------------------------ a new study session or event
class CreateDialog(Dialog):
    def __init__(self, day, a, b, start_kind=None, parent=None):
        super().__init__("New", parent, 520)
        self.day = day
        self.tz = store.get_term().zone
        self.kind = QComboBox()
        self.kind.addItems(["Study Session", "Event"])
        self.kind.setCurrentText(start_kind or "Study Session")
        self.lay.addWidget(self.kind)
        self.t_start, self.t_end = time_edit(minutes_time(a)), time_edit(minutes_time(b))
        form = QFormLayout()
        form.addRow("Start", self.t_start)
        form.addRow("End", self.t_end)
        self.all_day = QCheckBox("All Day")
        self.all_day.setToolTip("the event has no time of day: it shows in the all-day row")
        form.addRow("", self.all_day)
        self.lay.addLayout(form)
        # study session
        self.tasks = task_store.list_tasks(include_done=False)
        self.session_box = QWidget()
        sl = QFormLayout(self.session_box)
        self.task = QComboBox()
        for t in self.tasks:
            self.task.addItem(f"{t.title} ({plan_grid.fmt_minutes(t.remaining_minutes)} left)", t.id)
        sl.addRow("Task", self.task)
        self.problems = caption("")
        self.problems.setStyleSheet("color: #e0a030;")
        sl.addRow(self.problems)
        self.lay.addWidget(self.session_box)
        # event
        self.event_box = QWidget()
        el = QFormLayout(self.event_box)
        self.title = QLineEdit()
        self.title.setPlaceholderText("Dentist")
        self.where = QLineEdit()
        self.course = QComboBox()
        self.course.addItem("No Course", 0)
        for c in crud.list_courses(section=None):
            self.course.addItem(crud.label(c), c["id"])
        self.busy = QCheckBox("Blocks Study Time")
        self.busy.setChecked(True)
        self.before, self.after = QSpinBox(), QSpinBox()
        for s in (self.before, self.after):
            s.setRange(0, 240)
            s.setSingleStep(5)
        el.addRow("Title", self.title)
        el.addRow("Location (Optional)", self.where)
        el.addRow("Course (Optional)", self.course)
        el.addRow("", self.busy)
        el.addRow("Travel Time Before (Minutes)", self.before)
        el.addRow("Travel Time After (Minutes)", self.after)
        self.lay.addWidget(self.event_box)
        self.footer("Add")
        self.kind.currentTextChanged.connect(self._kind)
        for w in (self.t_start, self.t_end):
            w.timeChanged.connect(self._check)
        self.all_day.toggled.connect(self._kind)
        self.save_btn.clicked.connect(self._save)
        self._kind()

    def _times(self):
        s = A._local(self.tz, self.day, self.t_start.time().hour() * 60 + self.t_start.time().minute())
        e = A._local(self.tz, self.day, self.t_end.time().hour() * 60 + self.t_end.time().minute())
        if self.kind.currentText() == "Event" and self.all_day.isChecked():
            s, e = timeutil.day_bounds_utc(self.day, self.tz)
        return s, e

    def _kind(self, *_):
        session = self.kind.currentText() == "Study Session"
        self.session_box.setVisible(session)
        self.event_box.setVisible(not session)
        self.all_day.setVisible(not session)
        for w in (self.t_start, self.t_end):
            w.setEnabled(session or not self.all_day.isChecked())
        self.save_btn.setText("Add Study Session" if session else "Add Event")
        self._check()

    def _check(self, *_):
        s, e = self._times()
        ok = e > s
        if self.kind.currentText() == "Study Session":
            ok = ok and bool(self.tasks)
            self.problems.setText("\n".join(p.message for p in session_store.check_session(s, e)) if e > s else "")
            if not self.tasks:
                self.problems.setText("Add a task first, then give it a study session here.")
        self.save_btn.setEnabled(ok)

    def _save(self):
        s, e = self._times()
        if self.kind.currentText() == "Study Session":
            task_id = self.task.currentData()
            if apply(self, lambda force: service.add_session(task_id, s, e, force=force), s, e, None, task_store.get_task(task_id).personal):
                self.message = "The study session was added."
                self.changed = True
                self.accept()
            return
        if not self.title.text().strip():
            warn(self, "New", "Give the event a title.")
            return
        all_day = self.all_day.isChecked()
        try:
            commit_store.add_event(self.title.text().strip(), s, e, all_day, self.where.text().strip(), 0 if all_day else self.before.value(), 0 if all_day else self.after.value(),
                                   self.busy.isChecked() and not all_day, self.course.currentData() or None)
        except PlannerError as err:
            warn(self, "New", str(err))
            return
        self.changed = True
        self.accept()


# ------------------------------------------------------------------------------------------------------ a study session, an event, a class or an activity
class SessionDialog(Dialog):
    def __init__(self, session_id, parent=None):
        super().__init__("Study Session", parent, 480)
        self.session_id = session_id
        s = session_store.get_session(session_id)
        t = task_store.get_task(s.task_id)
        self.s, self.t = s, t
        tz = store.get_term().zone
        local, local_end = timeutil.to_local(s.start, tz), timeutil.to_local(s.end, tz)
        self.tz = tz
        self.lay.addWidget(banner(t.title, color_for(t.course_id, f"task:{t.id}")))
        row = QHBoxLayout()
        self.day = date_edit(local.date())
        self.t_start, self.t_end = time_edit(local.time()), time_edit(local_end.time())
        for w in (self.day, self.t_start, self.t_end):
            row.addWidget(w)
        self.lay.addLayout(row)
        self.lay.addWidget(caption(("Placed by hand" if s.source == "manual" else "Placed by the auto-planner") + f" · {plan_grid.fmt_minutes(s.minutes)}"))
        use = track_store.usage(s.task_id)
        mine = next((u for u in use.sessions if u.session_id == session_id), None)
        if mine:
            label = {"done": "done", "partial": "partly used", "missed": "not used", "running": "the timer is running", "now": "now", "upcoming": "still to come"}[mine.status]
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(int(100 * min(1.0, mine.progress)))
            bar.setTextVisible(False)                                    # the text has its own line (inside the thin bar it was cut off)
            bar.setFixedHeight(8)
            self.lay.addWidget(caption(f"Planned {plan_grid.fmt_minutes(mine.planned_minutes)} · used {plan_grid.fmt_minutes(mine.used_minutes)} ({label})"))
            self.lay.addWidget(bar)
        self.lay.addWidget(caption(f"The task: {plan_grid.fmt_minutes(use.used_minutes)} used of {plan_grid.fmt_minutes(use.estimate_minutes)} estimated"
                                   + (" (over the estimate)" if use.over_estimate else "") + f" · {plan_grid.fmt_minutes(use.unplanned_minutes)} not planned yet."))
        self.timer = QPushButton("Start Timer")
        self.timer.setToolTip("studies this task now and counts the time to this session")
        self.timer.setEnabled(track_store.running_timer() is None and not t.is_done)
        self.timer.clicked.connect(self._timer)
        self.lay.addWidget(self.timer, 0, Qt.AlignLeft)
        self.footer("Save", "Delete")
        self.delete_btn.clicked.connect(self._delete)
        self.save_btn.clicked.connect(self._save)

    def _timer(self):
        try:
            service.start_timer(self.s.task_id, self.session_id)
        except PlannerError as e:
            warn(self, "Timer", str(e))
            return
        self.changed = True
        self.accept()

    def _delete(self):
        service.delete_session(self.session_id)
        self.message = "Deleted."
        self.changed = True
        self.accept()

    def _save(self):
        day = pdate(self.day.date())
        a, b = timeutil.to_utc(day, ptime(self.t_start.time()), self.tz), timeutil.to_utc(day, ptime(self.t_end.time()), self.tz)
        if b <= a:
            warn(self, "Study Session", "The end has to be after the start.")
            return
        if apply(self, lambda force: service.update_session(self.session_id, a, b, force=force), a, b, self.session_id, self.t.personal):
            self.message = "The study session was changed."
            self.changed = True
            self.accept()


class EventDialog(Dialog):
    def __init__(self, event_id, parent=None):
        super().__init__("Event", parent, 480)
        self.event_id = event_id
        ev = A._find_event(event_id)
        self.ev = ev
        tz = store.get_term().zone
        self.tz = tz
        local, local_end = timeutil.to_local(ev.start, tz), timeutil.to_local(ev.end, tz)
        self.course = QComboBox()
        self.course.addItem("No Course", 0)
        for c in crud.list_courses(section=None):
            self.course.addItem(crud.label(c), c["id"])
        self.course.setCurrentIndex(max(0, self.course.findData(ev.course_id or 0)))
        self.course.setToolTip("the course of the event (it gives the event its color)")
        self.lay.addWidget(self.course)
        self.title = QLineEdit(ev.title)
        self.title.setPlaceholderText("Title")
        self.title.setStyleSheet("font-weight: 700; font-size: 15px;")
        self.lay.addWidget(self.title)
        row = QHBoxLayout()
        self.when = date_edit(local.date())
        self.t_start = time_edit(local.time())
        self.t_end = time_edit(local_end.time() if not ev.all_day else time(min(local.hour + 1, 23), 0))
        self.all_day = QCheckBox("All day")
        self.all_day.setChecked(ev.all_day)
        for w in (self.when, self.t_start, self.t_end, self.all_day):
            row.addWidget(w)
        self.lay.addLayout(row)
        form = QFormLayout()
        self.before, self.after = QSpinBox(), QSpinBox()
        for s, v in ((self.before, ev.commute_before), (self.after, ev.commute_after)):
            s.setRange(0, 240)
            s.setSingleStep(5)
            s.setValue(v)
        form.addRow("Commute Before (Minutes)", self.before)
        form.addRow("Commute After (Minutes)", self.after)
        self.where = QLineEdit(ev.location)
        self.where.setPlaceholderText("Location")
        form.addRow("Location", self.where)
        self.free = QCheckBox("Free")
        self.free.setChecked(not ev.busy or ev.all_day)
        self.free.setToolTip("on: it shows on the calendar, but study may be planned over it")
        form.addRow("", self.free)
        self.covers = QLineEdit(self._covers())
        self.covers.setPlaceholderText("HW 3, HW 4; Chapters 5 and 6")
        self.covers.setToolTip("for an exam: what it tests. Leave it empty (or write everything so far) when it covers the whole course: Auto-Plan plans about half of the usual study time for an exam that covers only part of it")
        form.addRow("Covers", self.covers)
        self.lay.addLayout(form)
        self.footer("Save", "Delete")
        self.all_day.toggled.connect(self._all_day)
        self._all_day()
        self.delete_btn.clicked.connect(self._delete)
        self.save_btn.clicked.connect(self._save)

    def _covers(self):
        with commit_store._conn() as conn:
            row = conn.execute("SELECT covers FROM events WHERE id=?", (self.event_id,)).fetchone()
        return (row["covers"] or "") if row else ""

    def _all_day(self, *_):
        on = self.all_day.isChecked()
        for w in (self.t_start, self.t_end, self.before, self.after, self.free):
            w.setEnabled(not on)

    def _delete(self):
        if QMessageBox.question(self, "Delete?", f"Delete {self.ev.title}? This can not be undone.") == QMessageBox.Yes:
            commit_store.delete_event(self.event_id)
            self.message = "Deleted."
            self.changed = True
            self.accept()

    def _save(self):
        if not self.title.text().strip():
            warn(self, "Event", "Give the event a title.")
            return
        when = pdate(self.when.date())
        problem = A.save_event(self.event_id, self.title.text(), when, self.all_day.isChecked(), ptime(self.t_start.time()), ptime(self.t_end.time()), self.where.text(),
                               self.before.value(), self.after.value(), not self.free.isChecked(), self.course.currentData())
        if problem:
            warn(self, "Event", problem)
            return
        crud.set_event_covers(self.event_id, self.covers.text())
        self.anchor = when
        self.changed = True
        self.accept()


class OccurrenceDialog(Dialog):
    """A class or an activity on one day: change this day only, or every week (the days, the time, the place, the last day); an activity can be changed or deleted itself."""

    def __init__(self, owner, meeting_id, day, parent=None):
        super().__init__("Class or Activity", parent, 500)
        self.owner, self.meeting_id, self.day = owner, meeting_id, day
        self.delete_requested = False
        self.m = commit_store.get_meeting(owner, meeting_id)
        m = self.m
        self.word = A.OWNER_WORD[owner] if hasattr(A, "OWNER_WORD") else {"course": "class", "activity": "activity"}[owner]
        self.activity = None
        if owner == "course":
            course = A._courses().get(m["course_id"])
            name = crud.label(course) if course else "Course"
            color = color_for(m["course_id"], f"course:{m['course_id']}")
        else:
            self.activity = next((a for a in commit_store.list_activities() if a["id"] == m["activity_id"]), None)
            name = self.activity["name"] if self.activity else "Activity"
            color = (self.activity["color"] if self.activity else None) or plan_grid.ACTIVITY_COLOR
        self.exc = commit_store.exception_on(owner, meeting_id, day)
        self.usual_start, self.usual_end = timeutil.parse_hhmm(m["start_time"]), timeutil.parse_hhmm(m["end_time"])
        self.lay.addWidget(banner(name, color))
        self.scope = QComboBox()
        self.scope.addItems(["This Day Only", "Every Week"])
        self.lay.addWidget(self.scope)
        if self.exc and self.exc.kind == "override":
            self.lay.addWidget(caption(f"This {self.word} was changed for this day only (usually {m['start_time']} to {m['end_time']})."))
        elif self.exc and self.exc.kind == "skip":
            self.lay.addWidget(caption(f"This {self.word} is skipped on this day."))
        exc = self.exc
        # this day only
        self.one = QWidget()
        ol = QFormLayout(self.one)
        cur_start = exc.start if exc and exc.kind == "override" else self.usual_start
        cur_end = exc.end if exc and exc.kind == "override" else self.usual_end
        self.s1, self.e1 = time_edit(cur_start), time_edit(cur_end)
        self.l1 = QLineEdit((exc.location if exc and exc.kind == "override" and exc.location is not None else m["location"]) or "")
        ol.addRow("Start", self.s1)
        ol.addRow("End", self.e1)
        ol.addRow("Location", self.l1)
        ol.addRow(caption(f"Only {day:%A, %b} {day.day} changes; the other weeks stay as they are."))
        if exc is not None:
            back = QPushButton("Back to Usual")
            back.setToolTip("drops the change or the skip of this day")
            back.clicked.connect(self._restore)
            ol.addRow(back)
        self.lay.addWidget(self.one)
        # every week
        self.all = QWidget()
        al = QFormLayout(self.all)
        self.s2, self.e2 = time_edit(self.usual_start), time_edit(self.usual_end)
        drow = QHBoxLayout()
        self.days = []
        weekly = [int(d) for d in m["days"].split(",") if d != ""]
        for i, d in enumerate(crud.DAY_ABBR):
            box = QCheckBox(d)
            box.setChecked(i in weekly)
            self.days.append(box)
            drow.addWidget(box)
        dh = QWidget()
        dh.setLayout(drow)
        self.has_end = QCheckBox("Until")
        self.has_end.setChecked(bool(m["end_date"]))
        self.end_date = date_edit(date.fromisoformat(m["end_date"]) if m["end_date"] else day + timedelta(days=84))
        self.end_date.setEnabled(self.has_end.isChecked())
        self.has_end.toggled.connect(self.end_date.setEnabled)
        self.l2 = QLineEdit(m["location"] or "")
        al.addRow("Start", self.s2)
        al.addRow("End", self.e2)
        al.addRow("Weekly On", dh)
        al.addRow(self.has_end, self.end_date)
        al.addRow("Location", self.l2)
        if self.activity:
            self.free = QCheckBox("Free")
            self.free.setChecked(not bool(self.activity["busy"]))
            self.free.setToolTip("on: it shows on the calendar, but study may be planned over it")
            al.addRow("", self.free)
        al.addRow(caption("Every week changes, from the first to the last one."))
        self.lay.addWidget(self.all)
        if self.activity:
            self.itself = QPushButton("The Activity Itself…")
            self.itself.clicked.connect(self._activity_itself)
            self.lay.addWidget(self.itself, 0, Qt.AlignLeft)
        self.footer("Save", "Delete")
        self.scope.currentTextChanged.connect(self._scope)
        self.delete_btn.clicked.connect(self._delete)
        self.save_btn.clicked.connect(self._save)
        self._scope()

    def _scope(self, *_):
        one = self.scope.currentText() == "This Day Only"
        self.one.setVisible(one)
        self.all.setVisible(not one)

    def _restore(self):
        A.restore_this(self.owner, self.meeting_id, self.day)
        self.changed = True
        self.accept()

    def _delete(self):
        scope = delete_choice(self, self.owner, self.meeting_id, self.day)
        if scope:
            self.changed = True
            self.accept()

    def _save(self):
        if self.scope.currentText() == "This Day Only":
            a, b = ptime(self.s1.time()), ptime(self.e1.time())
            if b <= a:
                warn(self, "Class or Activity", "The end has to be after the start.")
                return
            where = self.l1.text().strip()
            problem = A.move_this(self.owner, self.meeting_id, self.day, a, b, where if where != (self.m["location"] or "") else None)
            if problem:
                warn(self, "Class or Activity", problem)
                return
            self.message = f"The {self.word} was changed for {self.day:%b} {self.day.day}."
        else:
            days = [i for i, bx in enumerate(self.days) if bx.isChecked()]
            a, b = ptime(self.s2.time()), ptime(self.e2.time())
            if not days or b <= a:
                warn(self, "Class or Activity", "Choose the days, and let it end after it starts.")
                return
            problem = A.save_series(self.owner, self.meeting_id, days, a, b, self.l2.text().strip(), pdate(self.end_date.date()) if self.has_end.isChecked() else None)
            if not problem and self.activity and self.free.isChecked() != (not bool(self.activity["busy"])):
                problem = A.save_activity(self.activity["id"], self.activity["name"], self.activity["color"] or plan_grid.ACTIVITY_COLOR, self.activity["location"] or "",
                                          not self.free.isChecked(), bool(self.activity["in_breaks"]))
            if problem:
                warn(self, "Class or Activity", problem)
                return
            self.message = "The weekly time was changed."
        self.changed = True
        self.accept()

    def _activity_itself(self):
        dlg = ActivityEditDialog(self.activity, self)
        if dlg.exec():
            self.changed = True
            self.message = dlg.message
            self.accept()


class ActivityEditDialog(Dialog):
    """The activity itself: its name, color, usual location, whether it blocks study time and whether it also happens in breaks; delete the whole activity."""

    def __init__(self, activity, parent=None):
        super().__init__("The Activity Itself", parent, 440)
        self.a = activity
        self.name, self.where = QLineEdit(activity["name"]), QLineEdit(activity["location"] or "")
        self.color = activity["color"] or plan_grid.ACTIVITY_COLOR
        self.color_btn = QPushButton("Change Color")
        self.color_btn.clicked.connect(self._pick)
        self._paint()
        self.busy, self.breaks = QCheckBox("Blocks Study Time"), QCheckBox("Also Happens in Breaks")
        self.busy.setChecked(bool(activity["busy"]))
        self.breaks.setChecked(bool(activity["in_breaks"]))
        form = QFormLayout()
        form.addRow("Name", self.name)
        form.addRow("Color", self.color_btn)
        form.addRow("Usual Location", self.where)
        self.lay.addLayout(form)
        self.lay.addWidget(self.busy)
        self.lay.addWidget(self.breaks)
        self.footer("Save Activity", "Delete Activity")
        self.delete_btn.clicked.connect(self._delete)
        self.save_btn.clicked.connect(self._save)

    def _paint(self):
        self.color_btn.setStyleSheet(f"background: {self.color}; color: #ffffff; border: none;")

    def _pick(self):
        c = QColorDialog.getColor(QColor(self.color), self)
        if c.isValid():
            self.color = c.name()
            self._paint()

    def _save(self):
        if not self.name.text().strip():
            warn(self, "Activity", "An activity needs a name.")
            return
        problem = A.save_activity(self.a["id"], self.name.text(), self.color, self.where.text().strip(), self.busy.isChecked(), self.breaks.isChecked())
        if problem:
            warn(self, "Activity", problem)
            return
        self.message = "The activity was changed."
        self.accept()

    def _delete(self):
        if QMessageBox.question(self, "Delete Activity", "Delete the whole activity with all its weekly times?") == QMessageBox.Yes:
            commit_store.delete_activity(self.a["id"])
            self.message = "The activity was deleted."
            self.accept()


def delete_choice(parent, owner, meeting_id, day):
    """What to delete of a repeating class or activity: only this day, this and the following ones on this weekday, this and everything after it, or the whole series. Returns the scope, or None."""
    try:
        meeting = commit_store.get_meeting(owner, meeting_id)
    except PlannerError:
        warn(parent, "Delete", "This weekly time no longer exists.")
        return None
    weekdays = [d for d in meeting["days"].split(",") if d != ""]
    choices = [("this", "This Event")]
    if len(weekdays) > 1:
        choices.append(("weekday", f"This and Following {day:%A} Events"))
    choices += [("following", "This and All Following Events"), ("all", "All Events")]
    scope = choose_scope(parent, "Deleting a Repeating Event", "What should be deleted?", choices)
    if scope:
        try:
            commit_store.delete_occurrences(owner, meeting_id, day, scope)
        except PlannerError as e:
            warn(parent, "Delete", str(e))
            return None
    return scope


def change_choice(parent, plan):
    """After a class or an activity was dragged: change only this event, this and the following ones on this weekday, this and all following, or all of them. Returns the scope, or None."""
    day = plan["day"]
    choices = [("this", "This Event")]
    if plan["weekdays"] > 1:
        choices.append(("weekday", f"This and Following {day:%A} Events"))
    choices += [("following", "This and All Following Events"), ("all", "All Events")]
    scope = choose_scope(parent, "Changing a Repeating Event", f"New time: {settings.fmt_clock(plan['start'].hour, plan['start'].minute)} to {settings.fmt_clock(plan['end'].hour, plan['end'].minute)}", choices)
    if scope:
        try:
            commit_store.change_occurrences(plan["owner"], plan["meeting"], day, scope, plan["start"], plan["end"])
        except PlannerError as e:
            warn(parent, "Change", str(e))
            return None
    return scope


def confirm_delete(parent, kind, item_id):
    """The bin of an event or a study session asks first. Returns True when it was deleted."""
    try:
        if kind == "event":
            name = A._find_event(item_id).title
        else:
            s = session_store.get_session(item_id)
            name = task_store.get_task(s.task_id).title + " (study session)"
    except PlannerError:
        warn(parent, "Delete", "That no longer exists.")
        return False
    if QMessageBox.question(parent, "Delete?", f"Delete {name}?\n\nThis can not be undone.") != QMessageBox.Yes:
        return False
    if kind == "event":
        commit_store.delete_event(item_id)
    else:
        service.delete_session(item_id)
    return True


# ------------------------------------------------------------------------------------------------------ time and estimates
class LogTimeDialog(Dialog):
    def __init__(self, task_id, parent=None):
        super().__init__("Log Time", parent, 460)
        self.task_id = task_id
        task = task_store.get_task(task_id)
        use = track_store.usage(task_id)
        self.lay.addWidget(QLabel(f"<b>{task.title}</b>"))
        self.lay.addWidget(caption(f"{plan_grid.fmt_minutes(use.used_minutes)} logged of an estimated {plan_grid.fmt_minutes(use.estimate_minutes)}."))
        row = QHBoxLayout()
        self.minutes = QSpinBox()
        self.minutes.setRange(1, track_store.MAX_LOG_MINUTES)
        self.minutes.setSingleStep(5)
        self.minutes.setValue(30)
        row.addWidget(QLabel("Minutes Worked"))
        row.addWidget(self.minutes)
        add = QPushButton("Log Time")
        add.setObjectName("primary")
        add.clicked.connect(self._log)
        row.addWidget(add)
        row.addStretch(1)
        self.lay.addLayout(row)
        self.logs = QVBoxLayout()
        self.lay.addLayout(self.logs)
        self._fill()
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        self.lay.addWidget(close, 0, Qt.AlignRight)

    def _fill(self):
        while self.logs.count():
            item = self.logs.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        logs = track_store.list_logs(task_id=self.task_id)
        if logs:
            head = QLabel("<b>Logged so far</b>")
            self.logs.addWidget(head)
        tz = store.get_term().zone
        for log in reversed(logs[-8:]):
            local = timeutil.to_local(log.start, tz)
            row = QHBoxLayout()
            row.addWidget(QLabel(f"{local:%b} {local.day}, {settings.fmt_clock(local.hour, local.minute)} · {plan_grid.fmt_minutes(log.minutes)} · {'timer' if log.source == 'timer' else 'typed in'}"), 1)
            rm = QPushButton("Remove")
            rm.setToolTip("remove this log")
            rm.clicked.connect(lambda _=False, i=log.id: self._remove(i))
            row.addWidget(rm)
            host = QWidget()
            host.setLayout(row)
            self.logs.addWidget(host)

    def _log(self):
        try:
            service.log_time(self.task_id, int(self.minutes.value()))
        except PlannerError as e:
            warn(self, "Log Time", str(e))
            return
        self.changed = True
        self._fill()

    def _remove(self, log_id):
        service.delete_log(log_id)
        self.changed = True
        self._fill()


class DefaultsDialog(Dialog):
    """The time a new task of a course gets for each category."""

    def __init__(self, parent=None):
        super().__init__("Default Estimates", parent, 560)
        self.courses = {c["id"]: c for c in crud.list_courses(section=None) if crud.course_status(c) != "Completed"}
        if not self.courses:
            self.lay.addWidget(caption("Add a course first."))
            return
        self.course = QComboBox()
        for cid, c in self.courses.items():
            self.course.addItem(crud.label(c), cid)
        self.lay.addWidget(self.course)
        self.lay.addWidget(caption("A new task of this course gets the time below for its category, unless you give it another estimate. Tasks that exist keep their own."))
        self.grid = QGridLayout()
        self.lay.addLayout(self.grid)
        self.spins = {}
        self.footer("Save Defaults")
        self.save_btn.clicked.connect(self._save)
        self.course.currentIndexChanged.connect(self._fill)
        self._fill()

    def _fill(self, *_):
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w:
                w.deleteLater()
        cid = self.course.currentData()
        saved = task_store.get_defaults(cid)
        self.spins = {}
        for i, cat in enumerate(T.CATEGORIES):
            spin = QSpinBox()
            spin.setRange(*T.ESTIMATE_RANGE)
            spin.setSingleStep(5)
            spin.setValue(saved.get(cat, T.DEFAULT_ESTIMATES[cat]))
            self.spins[cat] = spin
            self.grid.addWidget(QLabel(f"{cat} (Minutes)"), i // 3 * 2, i % 3)
            self.grid.addWidget(spin, i // 3 * 2 + 1, i % 3)

    def _save(self):
        cid = self.course.currentData()
        saved = task_store.get_defaults(cid)
        for cat, spin in self.spins.items():
            if spin.value() == T.DEFAULT_ESTIMATES[cat] and cat not in saved:
                continue
            task_store.set_default(cid, cat, spin.value())
        self.accept()


# ------------------------------------------------------------------------------------------------------ the blocks on the left
class BlockDetailsDialog(Dialog):
    def __init__(self, ref, parent=None):
        super().__init__("Details", parent, 520)
        kind, ident = A._ref(ref)
        tz = store.get_term().zone
        text = ""
        if kind == "course":
            c = A._courses().get(ident)
            if not c:
                text = "This course no longer exists."
            else:
                meetings = crud.list_meetings(ident)
                text = (f"<h3>{crud.label(c)}</h3><b>Semester:</b> {c.get('semester') or '(none)'}<br><b>Status:</b> {crud.course_status(c)}<br><b>School:</b> {c.get('school') or '(none)'}<br>"
                        "<b>Weekly times:</b> " + (" · ".join(f"{crud.meeting_days_label(m)} {m['start_time']}-{m['end_time']}" + (f" ({m['location']})" if m["location"] else "") for m in meetings) or "none yet")
                        + f"<br><b>Open tasks:</b> {len(task_store.list_tasks(course_id=ident, include_done=False))}")
        elif kind == "task":
            try:
                t = task_store.get_task(ident)
                use = track_store.usage(ident)
                cushion = service.cushion_report().of(ident)
                courses = A._courses()
                text = (f"<h3>{t.title}</h3><b>For:</b> {'Personal (not school)' if t.personal else (A._course_name(courses, t.course_id) or 'No course')} · <b>Category:</b> {t.category}<br>"
                        f"<b>Due:</b> {A._fmt_due(t.due, tz)}<br><b>Estimate:</b> {plan_grid.fmt_minutes(t.estimate_minutes)} · <b>Used:</b> {plan_grid.fmt_minutes(use.used_minutes)} · "
                        f"<b>Planned:</b> {plan_grid.fmt_minutes(use.planned_minutes)} · <b>Left to plan:</b> {plan_grid.fmt_minutes(use.unplanned_minutes)}"
                        + (f"<br><b>Cushion:</b> {A._cushion_text(cushion.cushion_minutes)} ({LEVEL_LABEL[cushion.level].lower()})" if cushion else ""))
            except PlannerError:
                text = "This task no longer exists."
        else:
            a = next((x for x in commit_store.list_activities() if x["id"] == ident), None)
            if not a:
                text = "This activity no longer exists."
            else:
                with commit_store._conn() as conn:
                    ms = conn.execute("SELECT * FROM activity_meetings WHERE activity_id=? ORDER BY id", (ident,)).fetchall()
                text = (f"<h3>{a['name']}</h3><b>Location:</b> {a['location'] or '(none)'} · <b>Blocks study time:</b> {'yes' if a['busy'] else 'no'} · <b>Also in breaks:</b> {'yes' if a['in_breaks'] else 'no'}<br>"
                        "<b>Weekly times:</b> " + (" · ".join(f"{crud.meeting_days_label(dict(m))} {m['start_time']}-{m['end_time']}" for m in ms) or "none yet")
                        + "<br>Click an activity on the calendar to change its weekly times.")
        lab = QLabel(text)
        lab.setWordWrap(True)
        lab.setTextFormat(Qt.RichText)
        self.lay.addWidget(lab)
        self.open_course = None
        if kind == "course" and A._courses().get(ident):
            btn = QPushButton("Open Course Page")
            btn.clicked.connect(lambda: (setattr(self, "open_course", ident), self.accept()))
            self.lay.addWidget(btn, 0, Qt.AlignLeft)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        self.lay.addWidget(close, 0, Qt.AlignRight)


class RenameDialog(Dialog):
    def __init__(self, ref, parent=None):
        super().__init__("Rename", parent, 440)
        self.ref = ref
        self.kind, _ = A._ref(ref)
        real, shown = A.block_name(ref)
        self.name = QLineEdit(shown)
        self.lay.addWidget(QLabel("Name"))
        self.lay.addWidget(self.name)
        self.lay.addWidget(caption({"course": "A course is renamed only on the Calendar; its real name does not change. Clear the box to go back to it.",
                                    "task": "The task's title changes everywhere.", "activity": "The activity's name changes everywhere."}[self.kind]))
        self.footer("Rename")
        self.save_btn.clicked.connect(self._save)

    def _save(self):
        problem = A.rename_block(self.ref, self.name.text())
        if problem:
            warn(self, "Rename", problem)
            return
        self.changed = True
        self.accept()


class ColorBlockDialog(Dialog):
    def __init__(self, ref, parent=None):
        super().__init__("Change Color", parent, 420)
        self.ref = ref
        kind, ident = A._ref(ref)
        real, shown = A.block_name(ref)
        colors = settings.get_block_colors()
        if kind == "course":
            c = A._courses().get(ident)
            current = colors.get(ref) or (crud.course_color(c) if c else "#6b7280")
        elif kind == "task":
            t = task_store.get_task(ident)
            c = A._courses().get(t.course_id)
            current = colors.get(ref) or (crud.course_color(c) if c else "#6b7280")
        else:
            a = next((x for x in commit_store.list_activities() if x["id"] == ident), None)
            current = (a["color"] if a else None) or plan_grid.ACTIVITY_COLOR
        self.color = current
        self.lay.addWidget(QLabel(f"<b>{shown}</b>"))
        self.btn = QPushButton("Choose Color")
        self.btn.clicked.connect(self._pick)
        self._paint()
        self.lay.addWidget(self.btn)
        self.lay.addWidget(caption({"course": "The course keeps this color everywhere in the app.", "task": "The task has this color on the Calendar; without one it takes its course's color.",
                                    "activity": "The activity keeps this color everywhere."}[kind]))
        row = QHBoxLayout()
        reset = QPushButton("Use the Usual Color")
        reset.clicked.connect(self._reset)
        save = QPushButton("Save Color")
        save.setObjectName("primary")
        save.clicked.connect(self._save)
        row.addWidget(reset)
        row.addStretch(1)
        row.addWidget(save)
        self.lay.addLayout(row)

    def _paint(self):
        self.btn.setStyleSheet(f"background: {self.color}; color: #ffffff; border: none;")

    def _pick(self):
        c = QColorDialog.getColor(QColor(self.color), self)
        if c.isValid():
            self.color = c.name()
            self._paint()

    def _save(self):
        A.recolor_block(self.ref, self.color)
        self.changed = True
        self.accept()

    def _reset(self):
        A.recolor_block(self.ref, None)
        self.changed = True
        self.accept()


def delete_block_dialog(parent, ref):
    """Asks, then deletes a task, an activity or a course (a course only after the database is copied to Backups). Returns True when it was deleted."""
    try:
        kind, _ = A._ref(ref)
        real, shown = A.block_name(ref)
        parts = A.delete_counts(ref)
    except (ValueError, PlannerError):
        warn(parent, "Delete", "That block no longer exists.")
        return False
    text = f"Delete {shown}?\n\nThis removes:\n" + "\n".join(f"- {p}" for p in parts) + "\n\n" + (
        "A course can not be brought back. A copy of the database is saved first in Backups, under Before Delete.\nTo only take it off the Calendar panel, use Hide instead." if kind == "course"
        else "This can not be undone. To only take it off the panel, use Hide instead.")
    if QMessageBox.question(parent, "Delete", text) != QMessageBox.Yes:
        return False
    problem = A.delete_block(ref)
    if problem:
        warn(parent, "Delete", problem)
        return False
    return True
