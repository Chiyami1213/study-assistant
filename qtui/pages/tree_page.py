"""The tree of knowledge (native): the courses as a mind map, a bubble in the middle (All Disciplines), bubbles for the domains, fields and topics around it, and a bubble for each course. The layout is the pure
`library.coursetree.layout` (shared with the classic page). A click on a bubble with branches folds them into it (and back); a click on a course opens it; a bubble can be dragged (its branches follow, a double-click
on the map puts them back); the wheel zooms, dragging the map moves it."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QGraphicsItem, QGraphicsLineItem, QGraphicsScene, QGraphicsView, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from core import crud
from library import photos
from library import coursetree as CT

LINE = QColor("#3b8fd4")
SIZES = {0: 27, 1: 21, 2: 17, 3: 14}
WRAP = {0: 12, 1: 13, 2: 12, 3: 11}


def _hsl(h, s, l):
    c = QColor()
    c.setHslF((h % 360) / 360.0, s, l)
    return c


class Bubble(QGraphicsItem):
    """One bubble of the map. `data` is a node of `course_tree.layout`."""

    def __init__(self, view, data, colors, selected, photo):
        super().__init__()
        self.view, self.data, self.colors = view, data, colors
        self.r = data["r"]
        self.level = data["level"]
        self.base = QPointF(data["x"], data["y"])
        self.offset = QPointF(0, 0)
        self.collapsed = False
        self.hidden_by = None                          # the bubble whose fold hides this one
        self.selected, self.photo = selected, photo
        self.hover = False
        self.press = None
        self.moved = False
        self.line = None
        self.setZValue(5 - self.level)
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.PointingHandCursor if self.level == 4 or data["kids"] else Qt.ArrowCursor)
        self.setPos(self.base)
        course = data.get("course")
        self.tip = (f"{crud.show_code(course.get('code') or course.get('name') or '')} {course.get('name') or ''} - "
                    + ("this is a self-study course" if crud.course_status(course) == "Self-Study" else crud.course_status(course))) if course else ""
        self.setToolTip(self.tip.lower() if self.tip else "")

    def boundingRect(self):
        m = 12
        return QRectF(-self.r - m, -self.r - m, 2 * (self.r + m), 2 * (self.r + m))

    def shape(self):
        p = QPainterPath()
        p.addEllipse(QPointF(0, 0), self.r, self.r)
        return p

    # ---- painting
    def paint(self, p, option, widget=None):
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        d, r, lv = self.data, self.r, self.level
        bg = QColor(self.colors.get("bg", "#0e1117"))
        text = QColor(self.colors.get("text", "#fafafa"))
        h = d.get("hue", 210)
        if lv == 0:
            fill, stroke, width = QColor("#0b9be3"), QColor("#8fd3ff"), 4
        elif lv == 1:
            fill, stroke, width = _hsl(h, 1.0, 0.32), _hsl(h, 0.9, 0.60), 3
        elif lv == 2:
            fill, stroke, width = _hsl(h, 0.8, 0.40), _hsl(h, 0.85, 0.68), 3
        elif lv == 3:
            fill, stroke, width = bg, _hsl(h, 0.8, 0.62), 4
        else:
            color = QColor(crud.course_color(d["course"]))
            fill = QColor(color.red(), color.green(), color.blue(), 77) if self.selected else bg
            stroke, width = color, 6 if self.selected else 5
            if self.photo is not None:
                fill = QColor(color.red(), color.green(), color.blue(), 46) if self.selected else QColor(0, 0, 0, 0)
        if self.hover or self.press is not None:
            fill = fill.lighter(118) if lv < 3 else fill
        if lv == 4 and self.photo is not None:
            clip = QPainterPath()
            clip.addEllipse(QPointF(0, 0), r, r)
            p.save()
            p.setClipPath(clip)
            p.setOpacity(0.5)
            p.drawPixmap(QRectF(-r, -r, 2 * r, 2 * r).toRect(), self.photo.scaled(int(2 * r), int(2 * r), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
            p.restore()
        pen = QPen(stroke, width)
        if lv == 4 and crud.course_status(d["course"]) == "Self-Study":
            pen.setStyle(Qt.CustomDashLine)
            pen.setDashPattern([9 / width, 5 / width])
        p.setPen(pen)
        p.setBrush(QBrush(fill))
        p.drawEllipse(QPointF(0, 0), r, r)
        if lv == 4:
            self._course_text(p, text)
        else:
            self._branch_text(p, lv, d, text if lv >= 3 else QColor("#ffffff"))

    def _branch_text(self, p, lv, d, color):
        size = SIZES[lv]
        font = QFont(self.colors.get("font", "Quicksand"))
        font.setPixelSize(size)
        font.setBold(True)
        p.setFont(font)
        p.setPen(color)
        lines = CT._lines(d["label"], WRAP[lv])
        step = size * 1.15
        top = -(len(lines) - 1) * size * 0.58 + size * 0.35
        for i, line in enumerate(lines):
            y = top + step * i
            p.drawText(QRectF(-self.r, y - size, 2 * self.r, size * 1.4), Qt.AlignHCenter | Qt.AlignVCenter, line)
        small = QFont(font)
        small.setPixelSize(13)
        small.setBold(False)
        p.setFont(small)
        p.setOpacity(0.78)
        badge = f"{d.get('count', 0)} courses" if lv == 0 else str(d.get("count", 0))
        p.drawText(QRectF(-self.r, self.r - (34 if lv == 0 else 26), 2 * self.r, 20), Qt.AlignHCenter | Qt.AlignVCenter, badge)
        if self.collapsed and d["kids"]:
            big = QFont(font)
            big.setPixelSize(26)
            p.setFont(big)
            p.setOpacity(0.9)
            p.drawText(QRectF(-self.r, -self.r + 6, 2 * self.r, 34), Qt.AlignHCenter | Qt.AlignVCenter, "+")
        p.setOpacity(1.0)

    def _course_text(self, p, text):
        c = self.data["course"]
        raw = crud.show_code(c.get("code") or c.get("name") or "Course")
        code_lines = [s.strip() + (" /" if i < raw.count(" / ") else "") for i, s in enumerate(raw.split(" / "))] if " / " in raw else CT._lines(raw, 11, 3)
        name = "" if (not c.get("code") or c.get("name") == c.get("code")) else c.get("name") or ""
        name_lines = CT._lines(name, 14, 3)[:max(0, 4 - len(code_lines))]
        total = len(code_lines) + len(name_lines)
        y = -(total - 1) * 7 - 7
        big, small = QFont(self.colors.get("font", "Quicksand")), QFont(self.colors.get("font", "Quicksand"))
        big.setPixelSize(15)
        big.setWeight(QFont.ExtraBold)
        small.setPixelSize(11)
        for i, s in enumerate(code_lines):
            p.setFont(big)
            self._outlined(p, QRectF(-self.r, y, 2 * self.r, 18), s, text)
            y += 14
        y += 2
        for s in name_lines:
            p.setFont(small)
            p.setOpacity(0.85)
            self._outlined(p, QRectF(-self.r, y, 2 * self.r, 16), s, text)
            p.setOpacity(1.0)
            y += 13

    def _outlined(self, p, rect, s, color):
        if self.photo is not None:                                   # a photo behind the text: a dark edge keeps it readable
            p.setPen(QColor(14, 17, 23, 200))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                p.drawText(rect.translated(dx, dy), Qt.AlignHCenter | Qt.AlignVCenter, s)
        p.setPen(color)
        p.drawText(rect, Qt.AlignHCenter | Qt.AlignVCenter, s)

    # ---- mouse
    def hoverEnterEvent(self, e):
        self.hover = True
        self.update()

    def hoverLeaveEvent(self, e):
        self.hover = False
        self.update()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        self.press, self.moved = e.scenePos(), False
        self.last = e.scenePos()
        self.setCursor(Qt.ClosedHandCursor if self.data["parent"] else Qt.ArrowCursor)
        e.accept()

    def mouseMoveEvent(self, e):
        if self.press is None or not self.data["parent"]:
            return
        if not self.moved and (e.scenePos() - self.press).manhattanLength() < 5:
            return
        self.moved = True
        delta = e.scenePos() - self.last
        self.last = e.scenePos()
        self.view.drag_subtree(self, delta)

    def mouseReleaseEvent(self, e):
        was_click = self.press is not None and not self.moved
        self.press = None
        self.setCursor(Qt.PointingHandCursor if self.level == 4 or self.data["kids"] else Qt.ArrowCursor)
        if was_click:
            if self.level == 4:
                self.view.course_clicked.emit(self.data["course"]["id"])
            elif self.data["kids"]:
                self.view.toggle(self)
        self.update()


class MapView(QGraphicsView):
    course_clicked = Signal(int)

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFrameShape(QGraphicsView.NoFrame)
        self.bubbles = {}
        self.anim = None
        self.fitted = False

    # ---- building
    def build(self, courses, colors, selected=None):
        self.scene().clear()
        self.bubbles = {}
        self.colors = colors
        self.setBackgroundBrush(QColor(colors.get("bg", "#0e1117")))
        if not courses:
            return
        nodes, (ex, ey) = CT.layout(courses)
        for n in nodes:
            photo = None
            if n["level"] == 4:
                path = photos.photo_path(n["course"]["id"])
                if path:
                    pm = QPixmap(str(path))
                    photo = None if pm.isNull() else pm
            b = Bubble(self, n, colors, selected is not None and n["level"] == 4 and n["course"]["id"] == selected, photo)
            self.bubbles[n["id"]] = b
            self.scene().addItem(b)
        for n in nodes:                                           # the line from a bubble to its parent
            if n["parent"]:
                ln = QGraphicsLineItem()
                ln.setPen(QPen(LINE, 3 if n["level"] >= 3 else 5, Qt.SolidLine, Qt.RoundCap))
                ln.setOpacity(0.85)
                ln.setZValue(-1)
                self.scene().addItem(ln)
                self.bubbles[n["id"]].line = ln
        for b in self.bubbles.values():
            self._line(b)
        self.scene().setSceneRect(QRectF(-ex, -ey, 2 * ex, 2 * ey).adjusted(-60, -60, 60, 60))
        self.home = QRectF(-ex, -ey, 2 * ex, 2 * ey)
        self.fit()

    def _line(self, b):
        d = b.data
        if not d["parent"] or b.line is None:
            return
        parent = self.bubbles[d["parent"]]
        dx, dy = parent.pos().x() - b.pos().x(), parent.pos().y() - b.pos().y()
        ends = CT.border_line(dx, dy, b.r, parent.r)
        b.line.setVisible(bool(ends) and b.isVisible())
        if ends:
            b.line.setLine(b.pos().x() + ends[0], b.pos().y() + ends[1], b.pos().x() + ends[2], b.pos().y() + ends[3])

    def children_of(self, b):
        return [x for x in self.bubbles.values() if x.data["parent"] == b.data["id"]]

    def subtree(self, b):
        out, stack = [b], [b]
        while stack:
            for c in self.children_of(stack.pop()):
                out.append(c)
                stack.append(c)
        return out

    # ---- drag a bubble (its branches follow)
    def drag_subtree(self, b, delta):
        for x in self.subtree(b):
            x.offset += delta
            x.setPos(x.base + x.offset)
        for x in self.bubbles.values():
            self._line(x)

    def reset_offsets(self):
        for x in self.bubbles.values():
            x.offset = QPointF(0, 0)
            x.setPos(x.base)
        for x in self.bubbles.values():
            self._line(x)

    # ---- fold and unfold
    def toggle(self, b):
        self.set_collapsed(b, not b.collapsed)

    def set_collapsed(self, b, value, animate=True):
        if b.collapsed == value:
            return
        b.collapsed = value
        b.update()
        kids = [x for x in self.subtree(b) if x is not b]
        if value:
            for x in kids:
                x.hidden_by = x.hidden_by or b
        else:
            for x in kids:
                if x.hidden_by is b:
                    x.hidden_by = None
        targets = [x for x in kids if x.isVisible()] if value else [x for x in kids if x.hidden_by is None and not x.isVisible()]
        center = b.pos()
        starts = {x: x.pos() for x in targets}
        ends = {x: x.base + x.offset for x in targets}
        if not value:
            for x in targets:
                x.setPos(center)
                x.setScale(0.01)
                x.setVisible(True)
        if not targets:
            return
        anim = QVariantAnimation(self)
        anim.setDuration(380 if animate else 1)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)

        def step(t):
            t = float(t)
            for x in targets:
                if value:
                    x.setPos(starts[x] + (center - starts[x]) * t)
                    x.setScale(max(0.01, 1 - t))
                    x.setOpacity(1 - t)
                else:
                    x.setPos(center + (ends[x] - center) * t)
                    x.setScale(max(0.01, t))
                    x.setOpacity(t)
            for x in self.bubbles.values():
                self._line(x)

        def finish():
            for x in targets:
                if value:
                    x.setVisible(False)
                    x.setScale(1)
                    x.setOpacity(1)
                    x.setPos(x.base + x.offset)
                else:
                    x.setScale(1)
                    x.setOpacity(1)
                    x.setPos(x.base + x.offset)
            for x in self.bubbles.values():
                self._line(x)

        anim.valueChanged.connect(step)
        anim.finished.connect(finish)
        self.anim = anim
        anim.start()

    def collapse_all(self, close):
        for b in sorted(self.bubbles.values(), key=lambda x: -x.level):
            if b.data["kids"] and b.data["parent"]:
                self.set_collapsed(b, close, animate=False)

    # ---- view
    def fit(self):
        if hasattr(self, "home"):
            self.fitInView(self.home.adjusted(-30, -30, 30, 30), Qt.KeepAspectRatio)
            self.fitted = True

    def zoom(self, factor):
        self.scale(factor, factor)

    def wheelEvent(self, e):
        self.zoom(1.15 if e.angleDelta().y() > 0 else 1 / 1.15)

    def mouseDoubleClickEvent(self, e):
        if not self.itemAt(e.position().toPoint()):
            self.reset_offsets()
        else:
            super().mouseDoubleClickEvent(e)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.fitted and not self.anim:
            self.fit()


class TreePage(QWidget):
    course_requested = Signal(int)
    back_requested = Signal()

    def __init__(self, colors):
        super().__init__()
        self.setObjectName("page")
        self.colors = colors
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 16, 24, 8)
        bar = QHBoxLayout()
        back = QPushButton("‹ All Courses")
        back.clicked.connect(self.back_requested.emit)
        bar.addWidget(back)
        title = QLabel("Tree of Knowledge")
        title.setObjectName("h1")
        bar.addWidget(title)
        bar.addStretch(1)
        root.addLayout(bar)
        top = QHBoxLayout()
        note = QLabel("Click a bubble to fold or unfold its branches; click a course to open it. Drag a bubble to move it (double-click the map to put them back). Scroll to zoom, drag the map to move it.")
        note.setObjectName("muted")
        note.setWordWrap(True)
        top.addWidget(note, 1)
        self.view = MapView()
        for text, tip, fn in (("−", "zoom out", lambda: self.view.zoom(1 / 1.2)), ("+", "zoom in", lambda: self.view.zoom(1.2)), ("Fit", "show the whole map", self.view.fit),
                              ("Reset View", "show the whole map and put every bubble back where it was", self._reset), ("Collapse All", "fold every branch into its bubble", self._collapse)):
            b = QPushButton(text)
            b.setToolTip(tip)
            if len(text) == 1:
                b.setFixedWidth(40)
                b.setStyleSheet("padding: 7px 0;")
            b.clicked.connect(lambda _=False, f=fn: f())
            top.addWidget(b)
        root.addLayout(top)
        root.addWidget(self.view, 1)
        self.view.course_clicked.connect(self.course_requested.emit)
        self.collapsed = False

    def set_colors(self, colors):
        self.colors = colors

    def refresh(self, selected=None):
        self.collapsed = False
        self.view.build(crud.list_courses(section=None), self.colors, selected)

    def _reset(self):
        self.view.reset_offsets()
        self.view.fit()

    def _collapse(self):
        self.collapsed = not self.collapsed
        self.view.collapse_all(self.collapsed)
        self.sender().setText("Expand All" if self.collapsed else "Collapse All")
