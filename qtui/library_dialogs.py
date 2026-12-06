"""The windows of the Library: file details, the confirmation of an import and removing files."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from core import crud, settings
from core.database import data_path
from library import browse, covers, syllabus
from library import importer as LI


def _courses():
    return {c["id"]: crud.label(c) for c in crud.list_courses(section=None)}


def remove_book(book):
    """Takes a file out of the Library: its row, its cover and the stored copy (the original file on the student's drive is never touched)."""
    p = data_path(book["pdf_path"])
    crud.delete_book(book["id"])
    covers.remove_cover(book["id"])
    try:
        if p.exists():
            p.unlink()
    except OSError:
        pass


class EditBookDialog(QDialog):
    """Title, type, lecture, author, edition, year and courses of a file; Remove from Library."""

    def __init__(self, book, parent=None):
        super().__init__(parent)
        self.book = book
        self.removed = False
        self.setWindowTitle("Edit Details")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        stored = QLabel(f"Stored File: {book['pdf_path']}")
        stored.setObjectName("muted")
        lay.addWidget(stored)
        form = QFormLayout()
        self.kind = QComboBox()
        self.kind.addItems(browse.KINDS)
        self.kind.setCurrentText(book["kind"] if book["kind"] in browse.KINDS else "Textbook")
        self.title = QLineEdit(book["title"])
        self.lecture = QLineEdit(book.get("lecture") or "")
        self.lecture_label = QLabel()
        self.author = QLineEdit(book["author"] or "")
        self.edition = QLineEdit(book["edition"] or "")
        self.year = QLineEdit(book.get("year") or "")
        form.addRow("Type", self.kind)
        form.addRow("Title", self.title)
        form.addRow(self.lecture_label, self.lecture)
        form.addRow("Author", self.author)
        form.addRow("Edition", self.edition)
        form.addRow("Year", self.year)
        lay.addLayout(form)
        lay.addWidget(QLabel("Courses (Optional)"))
        self.courses = QListWidget()
        self.courses.setMaximumHeight(150)
        for cid, label in _courses().items():
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, cid)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if cid in book["course_ids"] else Qt.Unchecked)
            self.courses.addItem(item)
        lay.addWidget(self.courses)
        row = QHBoxLayout()
        remove = QPushButton("Remove from Library")
        remove.clicked.connect(self._remove)
        row.addWidget(remove)
        row.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        row.addWidget(buttons)
        lay.addLayout(row)
        self.kind.currentTextChanged.connect(self._kind_changed)
        self._kind_changed(self.kind.currentText())

    def _kind_changed(self, kind):
        shown = kind in ("Lecture Notes", "Notes") + browse.HW_KINDS
        self.lecture.setVisible(shown)
        self.lecture_label.setVisible(shown)
        self.lecture_label.setText("Homework Number" if kind in browse.HW_KINDS else "Lecture")

    def _save(self):
        ids = [self.courses.item(i).data(Qt.UserRole) for i in range(self.courses.count()) if self.courses.item(i).checkState() == Qt.Checked]
        kind = self.kind.currentText()
        lecture = self.lecture.text().strip() if self.lecture.isVisible() else ""
        crud.update_book(self.book["id"], self.title.text().strip() or self.book["title"], self.author.text().strip(), self.edition.text().strip(), kind, ids,
                         self.year.text().strip(), lecture)
        if kind == "Syllabus" and self.book["pdf_path"].lower().endswith(".pdf"):
            try:
                syllabus.auto_build(ids, self.book["id"], data_path(self.book["pdf_path"]))
            except Exception:
                pass
        self.accept()

    def _remove(self):
        ask = QMessageBox.question(self, "Remove from Library", "This also deletes the stored copy in the data folder. Your original file is not touched. Remove it?")
        if ask == QMessageBox.Yes:
            remove_book(self.book)
            self.removed = True
            self.accept()


class ImportDialog(QDialog):
    """The page where the student confirms an import: every file found with its guessed type, title, lecture and course (all editable); unchecked files are not imported.
    `chosen()` returns the checked candidates with what was edited."""
    COLS = ["Import", "Status", "File", "Type", "Title", "Lecture / HW No.", "Course", "If in Library"]

    def __init__(self, candidates, parent=None, heading="Import Files"):
        super().__init__(parent)
        self.candidates = candidates
        self.setWindowTitle(heading)
        self.resize(1180, 640)
        self.courses = _courses()
        lay = QVBoxLayout(self)
        self.caption = QLabel(f"{len(candidates)} file{'s' if len(candidates) != 1 else ''} found. Untick the ones you do not want; change the type, title, lecture or course where the guess is wrong.")
        self.caption.setWordWrap(True)
        lay.addWidget(self.caption)
        bar = QHBoxLayout()
        for text, which, tip in (("Select All", "all", "ticks every file in the list"), ("Deselect All", "none", "unticks every file in the list"),
                                 ("Changed Only", "changed", "ticks only the files that changed since they were imported"),
                                 ("Replace Existing", "replace", "the files the Library has already replace its stored copies"),
                                 ("Keep Existing", "keep", "the Library's copies of the files it has already stay as they are")):
            if which == "changed" and not any(c.status == "Changed" for c in candidates):
                continue
            if which in ("replace", "keep") and not any(c.book_id for c in candidates):
                continue
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(lambda _=False, w=which: self._select(w))
            bar.addWidget(b)
        bar.addStretch(1)
        lay.addLayout(bar)
        self.table = QTableWidget(len(candidates), len(self.COLS))
        self.table.setHorizontalHeaderLabels(self.COLS)
        self.table.verticalHeader().hide()
        self.table.setSelectionMode(QTableWidget.NoSelection)
        self.table.setTextElideMode(Qt.ElideLeft)                          # a long path keeps its end: the file name
        head = self.table.horizontalHeader()
        head.setSectionResizeMode(QHeaderView.Interactive)
        for i, w in enumerate((60, 90, 280, 150, 240, 110, 150, 110)):
            self.table.setColumnWidth(i, w)
        head.setStretchLastSection(True)
        lay.addWidget(self.table, 1)
        self._fill()
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Import")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _fill(self):
        self.table.setRowCount(len(self.candidates))
        for r, c in enumerate(self.candidates):
            box = QCheckBox()
            box.setChecked(c.picked if c.picked is not None else c.status != "In Library")
            holder = QTableWidgetItem()
            self.table.setItem(r, 0, holder)
            self.table.setCellWidget(r, 0, box)
            for col, text in ((1, c.status), (2, c.key if len(c.key) < 90 else "..." + c.key[-87:])):
                it = QTableWidgetItem(text)
                if col == 2:
                    it.setToolTip(c.key)
                it.setFlags(Qt.ItemIsEnabled)
                self.table.setItem(r, col, it)
            kind = QComboBox()
            kind.addItems(browse.KINDS)
            kind.setCurrentText(c.kind if c.kind in browse.KINDS else "Textbook")
            self.table.setCellWidget(r, 3, kind)
            self.table.setCellWidget(r, 4, QLineEdit(c.title))
            self.table.setCellWidget(r, 5, QLineEdit(c.lecture or ""))
            course = QComboBox()
            course.addItem("(none)", None)
            for cid, label in self.courses.items():
                course.addItem(label, cid)
            course.setCurrentIndex(max(0, course.findData(c.course_ids[0])) if c.course_ids else 0)
            self.table.setCellWidget(r, 6, course)
            existing = QComboBox()
            existing.addItems(["Replace", "Keep"])
            existing.setCurrentText(c.existing)
            existing.setEnabled(bool(c.book_id))
            self.table.setCellWidget(r, 7, existing)

    def _read(self):
        """What the table says now, written back to the candidates."""
        for r, c in enumerate(self.candidates):
            c.picked = self.table.cellWidget(r, 0).isChecked()
            c.kind = self.table.cellWidget(r, 3).currentText()
            c.title = self.table.cellWidget(r, 4).text().strip() or c.title
            c.lecture = self.table.cellWidget(r, 5).text().strip()
            cid = self.table.cellWidget(r, 6).currentData()
            c.course_ids = [cid] if cid else []
            if c.book_id:
                c.existing = self.table.cellWidget(r, 7).currentText()

    def _select(self, which):
        self._read()
        LI.select(self.candidates, which)
        self._fill()

    def chosen(self):
        self._read()
        return [c for c in self.candidates if c.picked]


class RemoveDialog(QDialog):
    """Tick many files and remove them from the Library at once (the original files are never touched)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Remove Files")
        self.resize(720, 640)
        self.books = sorted(crud.list_books(), key=lambda b: b["title"].lower())
        self.courses = crud.list_courses(section=None)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Tick the files to remove from the Library. Only the Library's stored copies are deleted; your original files are never touched."))
        row = QHBoxLayout()
        self.course = QComboBox()
        self.course.addItem("All Courses", None)
        for c in self.courses:
            self.course.addItem(crud.label(c), c["id"])
        self.kind = QComboBox()
        self.kind.addItem("All Types", None)
        self.kind.addItems(browse.KINDS)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search")
        for w in (self.course, self.kind, self.search):
            row.addWidget(w)
        lay.addLayout(row)
        bar = QHBoxLayout()
        for text, fn in (("Select All", lambda: self._tick(True)), ("Deselect All", lambda: self._tick(False))):
            b = QPushButton(text)
            b.clicked.connect(fn)
            bar.addWidget(b)
        bar.addStretch(1)
        lay.addLayout(bar)
        self.list = QListWidget()
        lay.addWidget(self.list, 1)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self._remove)
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        self.ticked = set()
        for w in (self.course, self.kind):
            w.currentIndexChanged.connect(self._fill)
        self.search.textChanged.connect(self._fill)
        self.list.itemChanged.connect(self._changed)
        self.removed = 0
        self._fill()

    def _visible(self):
        text, cid, kind = self.search.text().strip().lower(), self.course.currentData(), self.kind.currentData() if self.kind.currentIndex() else None
        out = []
        for b in self.books:
            if cid and cid not in b["course_ids"]:
                continue
            if kind and b["kind"] != kind:
                continue
            if text and text not in b["title"].lower() and text not in b["kind"].lower():
                continue
            out.append(b)
        return out

    def _fill(self, *_):
        self.list.blockSignals(True)
        self.list.clear()
        self.shown = self._visible()
        for b in self.shown:
            item = QListWidgetItem(f"{b['title']}   ·   {b['kind']}")
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if b["id"] in self.ticked else Qt.Unchecked)
            item.setData(Qt.UserRole, b["id"])
            self.list.addItem(item)
        self.list.blockSignals(False)
        self._count()

    def _changed(self, item):
        (self.ticked.add if item.checkState() == Qt.Checked else self.ticked.discard)(item.data(Qt.UserRole))
        self._count()

    def _tick(self, on):
        for b in self.shown:
            (self.ticked.add if on else self.ticked.discard)(b["id"])
        self._fill()

    def _count(self):
        ok = self.buttons.button(QDialogButtonBox.Ok)
        ok.setText(f"Remove {len(self.ticked)} File{'s' if len(self.ticked) != 1 else ''}")
        ok.setEnabled(bool(self.ticked))

    def _remove(self):
        n = len(self.ticked)
        if QMessageBox.question(self, "Remove Files", f"Remove {n} file{'s' if n != 1 else ''} from the Library? This cannot be undone.") != QMessageBox.Yes:
            return
        for b in self.books:
            if b["id"] in self.ticked:
                remove_book(b)
                self.removed += 1
        self.accept()


def file_candidates(names, course_id=None):
    """Candidates of files chosen one by one (pdf, html) and of zips (every file inside): the single and the bulk import of Add Files and Update Files."""
    from pathlib import Path
    entries, out = [], []
    for n in names:
        p = Path(n)
        if p.suffix.lower() == ".zip":
            out += LI.zip_candidates(p.read_bytes(), course_id)
        else:
            st = p.stat()
            entries.append((p.name, p.name, st.st_size, st.st_mtime, (lambda p=p: p.read_bytes())))
    if entries:
        out += LI.classify(entries, {}, course_id)
    return sorted(out, key=LI.priority)


class UpdateFilesDialog(ImportDialog):
    """Update Files (a course page) and Update From Folder (the Library): the folder the files are kept in is remembered (for each course, else the Library's general folder) and read
    when the window opens. It says how many files are new, changed or already in the Library; New and Changed Only (the usual) or Replace All; Add Files brings single files or zips too.
    `chosen()` is what to import (`LI.import_all`); the files of the folder that are in the Library already are remembered on Import, so a later change is noticed."""
    MODES = (("fresh", "New and Changed Only", "ticks only the files that are new or changed since they were imported; a changed file replaces its stored copy"),
             ("everything", "Replace All", "ticks every file of the folder: new ones are added and every file the library has already is replaced"))

    def __init__(self, course_id=None, parent=None, heading="Update Files"):
        super().__init__([], parent, heading)
        from PySide6.QtWidgets import QFileDialog
        from qtui.widgets import Segmented
        self._file_dialog = QFileDialog
        self.course_id = course_id
        self.extra = []                                                   # files added one by one (Add Files)
        lay = self.layout()
        top = QHBoxLayout()
        top.addWidget(QLabel(f"<b>Folder for {'This Course' if course_id else 'the Library'}</b>"))
        self.path = QLineEdit(settings.get_import_folder(course_id))
        self.path.setPlaceholderText("the folder your pdf and html files are kept in (only read, never changed)")
        self.path.setToolTip("the folder is remembered" + (" for this course; with none of its own, the library's folder is used" if course_id else ""))
        self.path.editingFinished.connect(self._typed)
        top.addWidget(self.path, 1)
        for text, fn, tip in (("Choose Folder", self._choose, "pick the folder your files are kept in"), ("Read Folder Again", self.scan, "reads the folder again, for files you added just now"),
                              ("Add Files", self._add_files, "add one file, several files or zips (every file inside) to the list")):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(lambda _=False, f=fn: f())
            top.addWidget(b)
        lay.insertLayout(0, top)
        mode = QHBoxLayout()
        mode.addWidget(QLabel("Update"))
        self.mode = Segmented([(k, t) for k, t, _tip in self.MODES], "fresh")
        self.mode.setToolTip("; ".join(f"{t.lower()}: {tip}" for _k, t, tip in self.MODES))
        self.mode.changed.connect(self._mode)
        mode.addWidget(self.mode)
        mode.addStretch(1)
        lay.insertLayout(1, mode)
        self.folder_cands, self.mode_key = [], "fresh"
        self.scan()

    def _typed(self):
        from pathlib import Path
        text = self.path.text().strip()
        if text and Path(text).is_dir() and text != settings.get_import_folder(self.course_id):
            settings.set_import_folder(text, self.course_id)
            self.scan()

    def _choose(self):
        picked = self._file_dialog.getExistingDirectory(self, "Choose the Folder Your Files Are Kept In", self.path.text().strip() or "")
        if picked:
            settings.set_import_folder(picked, self.course_id)
            self.path.setText(picked)
            self.scan()

    def _add_files(self):
        names, _ = self._file_dialog.getOpenFileNames(self, "Add Files", self.path.text().strip() or "", "PDF, HTML and ZIP files (*.pdf *.html *.htm *.zip)")
        if names:
            self._read()
            self.extra += file_candidates(names, self.course_id)
            self._show()

    def scan(self):
        """Read the folder (again): the new, the changed and the files already in the Library."""
        from pathlib import Path
        from PySide6.QtWidgets import QApplication
        self._read()
        folder = self.path.text().strip()
        self.folder_cands, self.note = [], ""
        if not folder:
            self.note = "Choose the folder your files are kept in (it is only read, never changed), or Add Files."
        elif not Path(folder).is_dir():
            self.note = "That folder cannot be found. Choose it again."
        else:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                self.folder_cands = LI.folder_candidates(folder, self.course_id)
            finally:
                QApplication.restoreOverrideCursor()
        self._show()

    def _show(self):
        self.candidates = self.folder_cands + self.extra
        LI.select(self.candidates, self.mode_key)
        c = self.folder_cands
        count = (f"{len(c)} file{'s' if len(c) != 1 else ''} in the folder: {sum(x.status == 'New' for x in c)} new, {sum(x.status == 'Changed' for x in c)} changed since they were imported, "
                 f"{sum(x.status == 'In Library' for x in c)} already in the Library." if c else self.note or "No pdf or html files in that folder.")
        if self.extra:
            count += f" {len(self.extra)} added with Add Files."
        if c and not any(x.status != "In Library" for x in c) and not self.extra:
            count += " The Library is up to date with this folder."
        self.caption.setText(count)
        self._fill()

    def _mode(self, key):
        self.mode_key = key
        self._read()
        LI.select(self.candidates, key)
        self._fill()

    def accept(self):
        self._read()
        for c in self.folder_cands:                                      # remember the files that were already there, so a later change is noticed
            if c.status == "In Library" and c.book_id and not c.picked:
                settings.remember_import_source(c.key, c.size, c.mtime, c.book_id)
        super().accept()
