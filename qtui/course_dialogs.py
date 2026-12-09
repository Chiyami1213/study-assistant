"""The windows of the Courses page: add a course, edit it (and delete it), add a web link."""
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QCompleter, QGridLayout, QToolButton, QDialog, QScrollArea, QSizePolicy, QWidget, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLayout, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout)

from core import crud
from library import courseicons, coursedata, photos, schools

NEW_CATEGORY = "New Category…"


class _CourseForm(QDialog):
    """The fields a course has: status, name, number, semester, school, category, photo (and a tile color when editing)."""

    def __init__(self, title, course=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(520)
        self.course = course
        self.photo_bytes = None
        self.remove_photo = False
        self.color = crud.course_color(course) if course else None
        lay = QVBoxLayout(self)
        lay.setSizeConstraint(QLayout.SetMinimumSize)   # the window grows with its fields (setMinimumWidth alone would let the layout squeeze the buttons)
        form = QFormLayout()
        self.status = QComboBox()
        self.status.addItems(list(crud.STATUSES))
        if course:
            self.status.setCurrentText(crud.course_status(course))
        self.name = QLineEdit(course["name"] if course and course["name"] != course["code"] else "")
        self.code = QLineEdit(course["code"] or "" if course else "")
        self.code.setPlaceholderText("MATH 101")
        self.sem = QLineEdit(course["semester"] or "" if course else "Fall 2026")
        self.school = SchoolBox(course.get("school") or "" if course else "")
        self.category = QComboBox()
        self.category.setEditable(False)
        self.category.addItem("None")
        self.category.addItems(crud.all_categories())
        self.category.addItem(NEW_CATEGORY)
        cur = course.get("category") if course else None
        self.category.setCurrentText(cur if cur else "None")
        self.new_category = QLineEdit()
        self.new_category.setPlaceholderText("New category name")
        self.new_category.hide()
        self.category.currentTextChanged.connect(lambda t: self.new_category.setVisible(t == NEW_CATEGORY))
        form.addRow("Status", self.status)
        form.addRow("Name", self.name)
        form.addRow("Course Number (Optional for Self-Study)", self.code)
        form.addRow("Semester", self.sem)
        form.addRow("School", self.school)
        form.addRow("Category (Optional)", self.category)
        form.addRow("", self.new_category)
        if course:
            self.color_btn = QPushButton("Choose Tile Color")
            self._paint_color()
            self.color_btn.clicked.connect(self._pick_color)
            form.addRow("Tile Color", self.color_btn)
        icon_row = QHBoxLayout()
        self.icon = course.get("icon") if course else None          # None = the suggested one (from the name, number and category) until one is chosen
        self.icon_btn = QToolButton()
        self.icon_btn.setIconSize(QSize(28, 28))
        self.icon_btn.setToolTip("the icon of this course")
        self.icon_btn.clicked.connect(self._pick_icon)
        pick_icon = QPushButton("Choose Icon…")
        pick_icon.clicked.connect(self._pick_icon)
        icon_row.addWidget(self.icon_btn)
        icon_row.addWidget(pick_icon)
        icon_row.addStretch(1)
        form.addRow("Icon", icon_row)
        for w in (self.name, self.code):
            w.textChanged.connect(self._paint_icon)
        self.category.currentTextChanged.connect(self._paint_icon)
        self._paint_icon()
        row = QHBoxLayout()
        self.photo_label = QLabel("No photo chosen" if not (course and photos.photo_path(course["id"])) else "A photo is set")
        # the note (a long file name, "The photo will be removed") wraps under the buttons and never squeezes them; the buttons keep the width their text needs
        self.photo_label.setWordWrap(True)
        self.photo_label.setObjectName("muted")
        self.photo_buttons = [QPushButton("Choose Photo…")]
        self.photo_buttons[0].clicked.connect(self._pick_photo)
        if course and photos.photo_path(course["id"]):
            rm = QPushButton("Remove Photo")
            rm.clicked.connect(self._remove_photo)
            self.photo_buttons.append(rm)
        for b in self.photo_buttons:
            b.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            row.addWidget(b)
        row.addStretch(1)
        photo = QVBoxLayout()                                           # the note goes under the buttons, on a line of its own
        photo.setSpacing(4)
        photo.addLayout(row)
        photo.addWidget(self.photo_label)
        form.addRow("Photo (Optional)", photo)
        lay.addLayout(form)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self._save)
        self.buttons.rejected.connect(self.reject)
        self.extra_row = QHBoxLayout()
        lay.addLayout(self.extra_row)
        lay.addWidget(self.buttons)
        for w in (self.name, self.code):
            w.textChanged.connect(self._ready)
        self.status.currentTextChanged.connect(self._ready)
        self._ready()

    def _ready(self, *_):
        ok = bool((self.name.text().strip() or self.code.text().strip()) and (self.code.text().strip() or self.status.currentText() == "Self-Study"))
        if not self.course:
            ok = bool(self.name.text().strip() and (self.code.text().strip() or self.status.currentText() == "Self-Study"))
        self.buttons.button(QDialogButtonBox.Save).setEnabled(ok)

    def _paint_color(self):
        self.color_btn.setStyleSheet(f"QPushButton {{ background: {self.color}; color: #ffffff; border: none; border-radius: 8px; padding: 7px 16px; }}")

    def _pick_color(self):
        c = QColorDialog.getColor(QColor(self.color), self, "Tile Color")
        if c.isValid():
            self.color = c.name()
            self._paint_color()

    def icon_value(self):
        """The chosen icon, else the one that fits the course's name, number or category (None: the book)."""
        return self.icon or courseicons.suggest(self.name.text(), self.code.text(), self.category.currentText())

    def _paint_icon(self, *_):
        from qtui import courseicon, icons
        self.icon_btn.setIcon(courseicon.icon(self.icon_value(), 28, icons.text_color()))

    def _pick_icon(self):
        d = IconPicker(self.icon_value(), self.name.text() or self.code.text(), self)
        if d.exec() == QDialog.Accepted and d.chosen:
            self.icon = d.chosen
            self._paint_icon()

    def _pick_photo(self):
        f, _ = QFileDialog.getOpenFileName(self, "Choose Photo", str(Path.home()), "Images (*.png *.jpg *.jpeg *.webp *.heic *.heif *.bmp *.gif)")
        if f:
            self.photo_bytes = Path(f).read_bytes()
            self.remove_photo = False
            self.photo_label.setText(Path(f).name)

    def _remove_photo(self):
        self.remove_photo, self.photo_bytes = True, None
        self.photo_label.setText("The photo will be removed")

    def category_value(self):
        t = self.category.currentText()
        if t == NEW_CATEGORY:
            return crud.normalize_category(self.new_category.text())
        return None if t == "None" else t

    def _save(self):
        raise NotImplementedError


class AddCourseDialog(_CourseForm):
    def __init__(self, parent=None):
        super().__init__("Add Course", None, parent)
        self.buttons.button(QDialogButtonBox.Save).setText("Add Course")
        self.course_id = None

    def _save(self):
        status = self.status.currentText()
        cid = crud.add_course(self.code.text().strip(), self.name.text().strip(), self.sem.text().strip(), 0, status, self.school.text().strip(), self.category_value())
        crud.set_course_icon(cid, self.icon_value())
        if self.photo_bytes and not photos.save_photo(cid, self.photo_bytes):
            QMessageBox.information(self, "Photo", "The course was added, but that photo could not be read.")
        self.course_id = cid
        self.accept()


class EditCourseDialog(_CourseForm):
    def __init__(self, course, parent=None):
        super().__init__("Edit Course", course, parent)
        self.deleted = False
        delete = QPushButton("Delete Course")
        delete.clicked.connect(self._delete)
        self.extra_row.addWidget(delete)
        self.extra_row.addStretch(1)

    def _save(self):
        c, cid = self.course, self.course["id"]
        code, name = self.code.text().strip(), self.name.text().strip()
        crud.update_course_fields(cid, code, name or code, self.sem.text().strip(), self.school.text().strip(), self.category_value())
        crud.set_course_icon(cid, self.icon_value())
        photos.rename_photo(cid)
        status = self.status.currentText()
        if status != crud.course_status(c):
            crud.set_course_status(cid, status)
        crud.set_course_color(cid, self.color if self.color != crud.course_color({**c, "color": None}) else None)
        if self.remove_photo:
            photos.remove_photo(cid)
        if self.photo_bytes and not photos.save_photo(cid, self.photo_bytes):
            QMessageBox.information(self, "Photo", "That photo could not be read.")
        self.accept()

    def _delete(self):
        ask = QMessageBox.question(self, "Delete Course", "This also deletes the course's notes, homework, flashcards and errata. It cannot be undone. Delete it?")
        if ask == QMessageBox.Yes:
            cid = self.course["id"]
            crud.delete_course(cid)
            photos.remove_photo(cid)
            self.deleted = True
            self.accept()


class AddLinkDialog(QDialog):
    def __init__(self, course_id, parent=None):
        super().__init__(parent)
        self.course_id = course_id
        self.setWindowTitle("Add Link")
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.url = QLineEdit()
        self.url.setPlaceholderText("https://")
        self.title = QLineEdit()
        self.title.setPlaceholderText("Class Page")
        form.addRow("URL", self.url)
        form.addRow("Title (Optional)", self.title)
        lay.addLayout(form)
        self.hint = QLabel()
        self.hint.setObjectName("muted")
        lay.addWidget(self.hint)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Save).setText("Add Link")
        self.buttons.accepted.connect(self._save)
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        self.url.textChanged.connect(self._check)
        self._check()

    def _check(self, *_):
        text = self.url.text().strip()
        bad = bool(text) and not crud.normalize_url(text)
        self.hint.setText("That does not look like a web address." if bad else "")
        self.buttons.button(QDialogButtonBox.Save).setEnabled(bool(text) and not bad)

    def _save(self):
        crud.add_link(self.course_id, self.title.text(), self.url.text())
        self.accept()


class GradeDialog(QDialog):
    """The grade of one homework or exam: the score, what it was out of and the grader's comments. `kind` is "homework" or "exam"; `item` is its row (id, title, score, points, grade_note).
    Save writes it (an empty score clears the grade)."""

    def __init__(self, kind, item, parent=None):
        super().__init__(parent)
        self.kind, self.item = kind, item
        self.setWindowTitle("Edit Grade" if item.get("score") is not None else "Add Grade")
        self.setMinimumWidth(440)
        lay = QVBoxLayout(self)
        title = QLabel(f"<b>{item['title']}</b>")
        lay.addWidget(title)
        form = QFormLayout()
        n = lambda x: "" if x is None else f"{x:g}"
        self.score = QLineEdit(n(item.get("score")))
        self.score.setPlaceholderText("48.6")
        self.points = QLineEdit(n(item.get("points")) or "100")
        self.points.setPlaceholderText("100")
        self.note = QPlainTextEdit(item.get("grade_note") or "")
        self.note.setPlaceholderText("Comments from the grader, a late penalty ...")
        self.note.setFixedHeight(80)
        row = QHBoxLayout()
        row.addWidget(self.score, 1)
        row.addWidget(QLabel("out of"))
        row.addWidget(self.points, 1)
        form.addRow("Score", row)
        form.addRow("Notes (Optional)", self.note)
        lay.addLayout(form)
        self.hint = QLabel(" ")
        self.hint.setObjectName("muted")
        self.hint.setWordWrap(True)
        lay.addWidget(self.hint)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.clear_btn = self.buttons.addButton("Clear Grade", QDialogButtonBox.DestructiveRole)
        self.clear_btn.setEnabled(item.get("score") is not None)
        self.clear_btn.setToolTip("takes the grade away again (the homework or exam is listed as not graded)")
        self.clear_btn.clicked.connect(self._clear)
        self.buttons.accepted.connect(self._save)
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        self.score.textChanged.connect(self._check)
        self.points.textChanged.connect(self._check)
        self._check()

    def _parsed(self):
        return coursedata.parse_grade(self.score.text(), self.points.text())

    def _check(self, *_):
        try:
            score, points = self._parsed()
        except ValueError as e:
            self.hint.setText(str(e))
            self.buttons.button(QDialogButtonBox.Save).setEnabled(False)
            return
        self.hint.setText(f"{score / points:.1%}" if score is not None else "An empty score means not graded.")
        self.buttons.button(QDialogButtonBox.Save).setEnabled(True)

    def _write(self, score, points, note):
        if self.kind == "exam":
            crud.set_event_grade(self.item["id"], score, points, note)
        else:
            crud.set_homework_grade(self.item["id"], score, points, note)

    def _save(self):
        score, points = self._parsed()
        self._write(score, points, self.note.toPlainText())
        self.accept()

    def _clear(self):
        self._write(None, None, None)
        self.accept()


class InfoDialog(GradeDialog):
    """Edit Homework / Edit Exam: the grade (as GradeDialog), the notes shown under the row (a homework's instructions, anything of the student's own) and, for an exam, what it covers
    (homework, study guides, lecture slides and a line of their own; `study/examprep.py`), from which its review status and Auto-Plan's study time follow. `course` is the course dict
    (its `part` chooses the part of a merged course)."""

    def __init__(self, kind, item, course, parent=None):
        super().__init__(kind, item, parent)
        self.setWindowTitle("Edit Exam" if kind == "exam" else "Edit Homework")
        self.setMinimumWidth(560)
        lay = self.layout()
        for form in self.findChildren(QFormLayout):                     # the grade's own notes are the grader's comments: Notes below are the student's
            label = form.labelForField(self.note)
            if label is not None:
                label.setText("Grader Comments")
        at = lay.indexOf(self.hint) + 1
        self.notes = QPlainTextEdit((item.get("notes") if kind == "exam" else item.get("problem_md")) or "")
        self.notes.setPlaceholderText("What to hand in, what the instructor said, what is allowed in the exam ..." if kind == "exam" else "What to hand in, hints from the instructor ...")
        self.notes.setFixedHeight(110)
        lay.insertWidget(at, QLabel("<b>Notes</b>"))
        lay.insertWidget(at + 1, self.notes)
        self.scope = None
        if kind == "exam":
            from qtui.widgets import CheckList
            from study import examprep
            part = crud.part_tag(item["title"]) or (course or {}).get("part")
            chapters, homework, slides = examprep.material(item["course_id"] or (course or {}).get("id"), part)
            self._homework, self._chapters = homework, chapters                  # the course's order, to write neighbours as a range
            hw_on, ch_on, sl_on, everything, extra = examprep.picked(item.get("covers"), homework, chapters, slides)
            lay.insertWidget(at + 2, QLabel("<b>What It Covers</b>"))
            at += 1
            box = QWidget()
            bl = QVBoxLayout(box)
            bl.setContentsMargins(0, 0, 0, 0)
            self.everything = QCheckBox("Everything So Far (Cumulative)")
            self.everything.setChecked(everything)
            self.everything.setToolTip("the exam covers the whole course up to now: every study guide counts in its review")
            bl.addWidget(self.everything)
            self.checks = {}
            guides, seen = [], set()
            for c in chapters:                                             # one line per study guide label (two files of one lecture are one line)
                if examprep.label(c) not in seen:
                    seen.add(examprep.label(c))
                    guides.append((examprep.label(c), f"{examprep.label(c)} · {c.get('title') or ''}".rstrip(" ·")))
            lists = QHBoxLayout()                                          # the lists side by side, each scrolls on its own
            lists.setSpacing(12)
            for group, entries, on, stretch in (("Homework", [(t, t) for t in homework], hw_on, 2), ("Study Guides", guides, ch_on, 5),
                                                ("Lecture Slides", [(f"Lec {n}", f"Lec {n}") for n in slides], [f"Lec {n}" for n in sl_on], 2)):
                if not entries:
                    continue
                col = QVBoxLayout()
                col.addWidget(QLabel(f"<b>{group}</b>"))
                lst = CheckList(240)
                for data, text in entries:
                    lst.add(text, data, data in on, text.lower())
                self.checks[group] = lst
                col.addWidget(lst, 1)
                row = QHBoxLayout()
                for name, state in (("All", True), ("None", False)):
                    b = QPushButton(name)
                    b.setToolTip(f"ticks {'every' if state else 'no'} {group.lower()} item")
                    b.clicked.connect(lambda _=False, l=lst, st=state: l.set_all(st))
                    row.addWidget(b)
                row.addStretch(1)
                col.addLayout(row)
                lists.addLayout(col, stretch)
            bl.addLayout(lists, 1)
            self.prep = examprep.preparation_page(item) if item.get("course_id") else None
            fill = QPushButton("Fill From Preparation")
            fill.setToolTip("ticks what the exam's preparation page lists in its coverage map (rows marked low or skip are left out); nothing is saved until you press save"
                            if self.prep else "this exam has no preparation page in the library")
            fill.setEnabled(bool(self.prep))
            fill.clicked.connect(lambda: self._fill_from_prep(homework, chapters, slides))
            bl.insertWidget(0, fill, 0, Qt.AlignLeft)
            self.extra = QLineEdit(extra)
            self.extra.setPlaceholderText("Anything else it covers, in your own words")
            bl.addWidget(QLabel("<b>Other</b>"))
            bl.addWidget(self.extra)
            lay.insertWidget(at + 2, box, 1)
            self.scope = True
            self.setMinimumWidth(760)
        self.deleted = False
        name = "Exam" if kind == "exam" else "Homework"
        self.delete_btn = self.buttons.addButton(f"Delete {name}", QDialogButtonBox.DestructiveRole)
        from qtui import theme
        red = theme.status("bad")
        self.delete_btn.setStyleSheet(f"QPushButton {{ color: {red}; border: 1px solid {red}; background: transparent; }}")
        self.delete_btn.setToolTip(f"deletes this {name.lower()} from the course page; its task in the task list and the files in the library are not touched")
        self.delete_btn.clicked.connect(self._delete)
        self.resize(self.sizeHint().width(), min(860, self.sizeHint().height() + 40))

    def _delete(self):
        """Delete Homework / Delete Exam: after a question, the row of the course page goes (`crud.delete_homework` remembers it, so a Library file or a task does not bring it back).
        The task of the Task List and the Library files are not touched."""
        name = "exam" if self.kind == "exam" else "homework"
        title = self.item.get("title") or name
        if QMessageBox.question(self, f"Delete {name.title()}", f"Delete {title} from this course?\n\nIts task in the Task List and the files in the Library stay.",
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        (crud.delete_event if self.kind == "exam" else crud.delete_homework)(self.item["id"])
        self.deleted = True
        self.accept()

    def _fill_from_prep(self, homework, chapters, slides):
        from study import examprep
        text = examprep.from_preparation(self.prep, homework, chapters, self.extra.text())
        if not text:
            QMessageBox.information(self, "Fill From Preparation", "The preparation page has no coverage map the app can read.")
            return
        hw_on, ch_on, _sl, everything, _extra = examprep.picked(text, homework, chapters, slides)
        self.everything.setChecked(everything)
        for group, on in (("Homework", hw_on), ("Study Guides", ch_on)):
            if group in self.checks:
                self.checks[group].set_checked(lambda d, on=on: everything and group == "Study Guides" or d in on)

    def covers_text(self):
        from study import examprep
        pick = {g: lst.checked_data() for g, lst in self.checks.items()}
        slides = [int(t.split()[-1]) for t in pick.get("Lecture Slides", [])]
        every = self.everything.isChecked()                                 # cumulative: the guides need not be listed
        return examprep.scope_text(pick.get("Homework", []), [] if every else pick.get("Study Guides", []), slides, self.extra.text(), every, self._homework, self._chapters)

    def _write(self, score, points, note):
        super()._write(score, points, note)
        self._write_rest()

    def _write_rest(self):
        if self.kind == "exam":
            crud.set_event_notes(self.item["id"], self.notes.toPlainText())
            crud.set_event_covers(self.item["id"], self.covers_text())
        else:
            crud.set_homework_notes(self.item["id"], self.notes.toPlainText())


class SchoolBox(QComboBox):
    """The School of a course: type to search the US colleges and universities (`library/schools.py`, any part of the name) or pick one from the list; a school that is not
    in the list is kept as typed."""

    def __init__(self, school="", parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.NoInsert)
        used = {c.get("school") for st in crud.STATUSES for c in crud.courses_by_status(st) if c.get("school")}       # schools already typed for a course
        self.addItems(sorted(set(schools.SCHOOLS) | used))
        done = QCompleter(self.model(), self)
        done.setFilterMode(Qt.MatchContains)
        done.setCaseSensitivity(Qt.CaseInsensitive)
        done.setCompletionMode(QCompleter.PopupCompletion)
        self.setCompleter(done)
        self.lineEdit().setPlaceholderText("Type to Search Your School")
        self.setMinimumContentsLength(24)
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setEditText(school)

    def text(self):
        return self.currentText()

    def setText(self, text):
        self.setEditText(text)


class IconPicker(QDialog):
    """Choose the icon of a course: every icon of `library/courseicons.py` by field, a search box (a name, a field or a subject like "orbital") and a field box."""

    COLUMNS = 10

    def __init__(self, current=None, subject="", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Choose Icon")
        self.chosen = None
        self.current = current
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search Icons (a Name or a Subject, e.g. Orbital)")
        self.search.setClearButtonEnabled(True)
        self.field = QComboBox()
        self.field.addItem("All Fields")
        self.field.addItems([f for f, _ in courseicons.FIELDS])
        self.field.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        top.addWidget(self.search, 1)
        top.addWidget(self.field)
        lay.addLayout(top)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        lay.addWidget(self.scroll, 1)
        self.empty = QLabel("No icon matches that search.")
        self.empty.setObjectName("muted")
        lay.addWidget(self.empty)
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.search.textChanged.connect(self.fill)
        self.field.currentTextChanged.connect(self.fill)
        self.resize(760, 560)
        self.fill()

    def matches(self):
        """[(field, [(name, value)])] the search and the field box leave."""
        q = self.search.text().strip().lower()
        hint = courseicons.suggest(q) if len(q) >= 3 else None
        out = []
        for field, names in courseicons.FIELDS:
            if self.field.currentIndex() > 0 and field != self.field.currentText():
                continue
            hit = [(n, courseicons.value(n)) for n in names
                   if not q or q in courseicons.label(n) or q in field.lower() or courseicons.value(n) == hint]
            if hit:
                out.append((field, hit))
        return out

    def fill(self, *_):
        from qtui import courseicon, icons
        body = QWidget()
        v = QVBoxLayout(body)
        color = icons.text_color()
        found = self.matches()
        self.buttons = {}
        for field, items in found:
            head = QLabel(field)
            head.setObjectName("sectionTitle")
            v.addWidget(head)
            grid = QGridLayout()
            grid.setSpacing(6)
            for i, (name, val) in enumerate(items):
                b = QToolButton()
                b.setIcon(courseicon.icon(val, 30, color))
                b.setIconSize(QSize(30, 30))
                b.setFixedSize(52, 52)
                b.setCheckable(True)
                b.setChecked(val == self.current)
                b.setToolTip(courseicons.label(name))
                b.clicked.connect(lambda _=False, val=val: self._choose(val))
                grid.addWidget(b, i // self.COLUMNS, i % self.COLUMNS)
                self.buttons[name] = b
            grid.setColumnStretch(self.COLUMNS, 1)
            v.addLayout(grid)
        v.addStretch(1)
        self.scroll.setWidget(body)
        self.empty.setVisible(not found)

    def _choose(self, val):
        self.chosen = val
        self.accept()
