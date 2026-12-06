"""The window that asks what to export or import: tick the courses and the document types (Library types). Pure choice: the logic is `datafiles/partial.py`.
`SelectionDialog(parent, title, intro, catalog, action).selection()` -> (set of course ids, set of kinds) after the student pressed the action button."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QDialog, QFrame, QGroupBox, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget


class SelectionDialog(QDialog):
    def __init__(self, parent, title, intro, catalog, action):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(760, 560)
        self.resize(820, 640)
        root = QVBoxLayout(self)
        root.setSpacing(10)
        head = QLabel(f"<b>{title}</b>")
        head.setObjectName("h2")
        root.addWidget(head)
        note = QLabel(intro)
        note.setWordWrap(True)
        note.setObjectName("caption")
        root.addWidget(note)
        row = QHBoxLayout()
        row.setSpacing(14)
        files = lambda n: f"{n} file{'' if n == 1 else 's'}"
        groups = None
        if any(c.get("active") for c in catalog["courses"]) and not all(c.get("active") for c in catalog["courses"]):
            groups = {catalog["courses"][0]["id"]: "Active This Semester",                         # the catalog lists the active courses first
                      next(c["id"] for c in catalog["courses"] if not c.get("active")): "Other Courses"}
        self.courses = self._column("Courses", [(c["id"], f"{c['label']}  ({files(c['books'])})") for c in catalog["courses"]], "a file is chosen when its course and its type are both ticked", row, groups)
        self.kinds = self._column("Document Types", [(k["kind"], f"{k['kind']}  ({k['count']})") for k in catalog["kinds"]], "the type a file has in the library", row)
        root.addLayout(row, 1)
        self.summary = QLabel("")
        self.summary.setObjectName("caption")
        self.summary.setWordWrap(True)
        root.addWidget(self.summary)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        self.go = QPushButton(action)
        self.go.setDefault(True)
        self.go.clicked.connect(self.accept)
        for b in (cancel, self.go):
            b.setMinimumWidth(110)
            buttons.addWidget(b)
        root.addLayout(buttons)
        self._changed()

    def _column(self, name, items, tip, row, groups=None):
        box = QGroupBox(name)
        box.setToolTip(tip)
        lay = QVBoxLayout(box)
        bar = QHBoxLayout()
        all_b, none_b = QPushButton("Select All"), QPushButton("Clear")
        for b in (all_b, none_b):
            b.setMinimumWidth(96)
            bar.addWidget(b)
        bar.addStretch(1)
        lay.addLayout(bar)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        host = QWidget()
        host.setObjectName("page")
        inner = QVBoxLayout(host)
        inner.setSpacing(6)
        boxes = []
        for key, text in items:
            if groups and key in groups:
                head = QLabel(f"<b>{groups[key]}</b>")
                head.setContentsMargins(0, 6 if inner.count() else 0, 0, 0)
                inner.addWidget(head)
            cb = QCheckBox(text)
            cb.setChecked(True)
            cb.toggled.connect(self._changed)
            inner.addWidget(cb)
            boxes.append((key, cb))
        inner.addStretch(1)
        scroll.setWidget(host)
        lay.addWidget(scroll, 1)
        all_b.clicked.connect(lambda: [cb.setChecked(True) for _k, cb in boxes])
        none_b.clicked.connect(lambda: [cb.setChecked(False) for _k, cb in boxes])
        row.addWidget(box, 1)
        return boxes

    @staticmethod
    def _picked(boxes):
        return {k for k, cb in boxes if cb.isChecked()}

    def selection(self):
        return self._picked(self.courses), self._picked(self.kinds)

    def _changed(self, *_):
        c, k = self.selection()
        self.summary.setText(f"{len(c)} of {len(self.courses)} courses and {len(k)} of {len(self.kinds)} document types chosen.")
        self.go.setEnabled(bool(c) and bool(k))
