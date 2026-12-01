"""The PDF reader of the native interface: pages drawn by Qt PDF into one scrolling canvas, in four views (one page, two pages, scrolling, scrolling two wide), zoom, search with its hits marked,
boxes marked on a page (the place of a problem in a helper, a grader's comment: `marks`) and drawing (pen, highlighter that follows the lines of text, eraser, undo) that is saved as it is drawn into the
same files the classic reader used (`study/annotations.py`: strokes as fractions of the page, so a drawing stays in place at any zoom)."""
from collections import OrderedDict
from pathlib import Path

from PySide6.QtCore import QModelIndex, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen
from PySide6.QtPdf import QPdfDocument, QPdfSearchModel
from PySide6.QtWidgets import QAbstractScrollArea, QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizePolicy, QSpinBox, QToolButton, QVBoxLayout, QWidget

from core.database import data_path
from qtui import icons
from qtui.flow import FlowLayout
from study import annotations

MODES = [("scroll", "Scroll"), ("page", "One Page"), ("double", "Two Pages"), ("scroll2", "Scroll, Two Wide")]
GAP = 12
PEN_COLORS = ["#d62828", "#1d6cb0", "#1b9e5a", "#202020"]
HL_COLORS = ["#ffd400", "#7bdc65", "#ff9ec7", "#8fd3ff"]


_NAMED = {Qt.Key_Escape: "esc", Qt.Key_Return: "enter", Qt.Key_Enter: "enter", Qt.Key_Tab: "tab", Qt.Key_Space: "space", Qt.Key_Backspace: "backspace", Qt.Key_Delete: "delete",
          Qt.Key_Home: "home", Qt.Key_End: "end", Qt.Key_PageUp: "pageup", Qt.Key_PageDown: "pagedown", Qt.Key_Up: "arrowup", Qt.Key_Down: "arrowdown", Qt.Key_Left: "arrowleft", Qt.Key_Right: "arrowright"}


def key_text(e):
    """The key of an event in the words of the Settings page ('d', 'ctrl+z', 'esc'); '' for a modifier alone or a key without a name."""
    key = e.key()
    if key in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta):
        return ""
    if key in _NAMED:
        name = _NAMED[key]
    elif Qt.Key_F1 <= key <= Qt.Key_F12:
        name = f"f{key - Qt.Key_F1 + 1}"
    else:
        name = e.text().lower() if e.text() and e.text().isprintable() else ""
        if e.modifiers() & Qt.ControlModifier and Qt.Key_A <= key <= Qt.Key_Z:
            name = chr(key).lower()
    if not name:
        return ""
    mods = [m for m, flag in (("ctrl", Qt.ControlModifier), ("alt", Qt.AltModifier)) if e.modifiers() & flag]
    if e.modifiers() & Qt.ShiftModifier and len(name) > 1:
        mods.append("shift")
    return "+".join(mods + [name])


class PdfCanvas(QAbstractScrollArea):
    """The pages. `page_changed(n)` (1-based) is the page in the middle of the window; `drawn(page)` when the strokes of a page changed."""
    page_changed = Signal(int)
    drawn = Signal(int)
    hits_changed = Signal(int)
    key_pressed = Signal(str)                         # a key as the Settings page writes it: "d", "ctrl+z", "esc"

    def __init__(self):
        super().__init__()
        self.setFrameShape(QAbstractScrollArea.NoFrame)
        self.viewport().setMouseTracking(True)
        self.doc = QPdfDocument(self)
        self.search = QPdfSearchModel(self)
        self.search.setDocument(self.doc)
        self.search.modelReset.connect(self._hits_changed)
        self.search.rowsInserted.connect(self._hits_changed)
        self.mode, self.zoom = "scroll", 1.0
        self.sizes = []                                   # (width, height) in points of every page
        self.rects = {}                                   # page index -> QRectF in document coordinates
        self.current = 0
        self.cache = OrderedDict()
        self.marks = {}                                   # page index -> [mark dicts]
        self.book_id = None                               # the file drawings are kept for (None: not drawable)
        self.strokes = {}                                 # page number (str) -> [stroke]
        self.lines = {}                                   # page number (str) -> text lines for the highlighter
        self.tool, self.pen_color, self.hl_color = None, PEN_COLORS[0], HL_COLORS[0]
        self.undo = []                                    # (page str, strokes before)
        self.live = None                                  # the stroke being drawn: (page index, stroke)
        self.hit_index = -1
        self.bg = QColor("#3a3d46")
        self.horizontalScrollBar().valueChanged.connect(lambda _=0: self.viewport().update())
        self.verticalScrollBar().valueChanged.connect(self._scrolled)

    def keyPressEvent(self, e):
        text = key_text(e)
        if text:
            self.key_pressed.emit(text)
        super().keyPressEvent(e)

    # ---------------------------------------------------------------- loading
    def load(self, path, page=1):
        self.doc.load(str(path))
        self.sizes = [(max(1.0, self.doc.pagePointSize(i).width()), max(1.0, self.doc.pagePointSize(i).height())) for i in range(self.doc.pageCount())]
        self.cache.clear()
        self.marks, self.strokes, self.lines, self.undo, self.live = {}, {}, {}, [], None
        self.current = max(0, min(len(self.sizes) - 1, int(page or 1) - 1))
        self._layout()
        self.go(self.current + 1)

    def page_count(self):
        return len(self.sizes)

    # ---------------------------------------------------------------- layout
    def _base_width(self):
        vw = self.viewport().width()
        cols = 2 if self.mode in ("double", "scroll2") else 1
        return max(120.0, (vw - GAP * (cols + 1)) / cols)

    def _layout(self):
        """Where every page is, in document coordinates; the scroll bars follow."""
        self.rects = {}
        if not self.sizes:
            self._ranges(0, 0)
            return
        w = self._base_width() * self.zoom
        cols = 2 if self.mode in ("double", "scroll2") else 1
        vw = self.viewport().width()
        if self.mode == "page":
            pw, ph = self.sizes[self.current]
            h = w * ph / pw
            self.rects[self.current] = QRectF(max(GAP, (vw - w) / 2), GAP, w, h)
            self._ranges(max(vw, w + 2 * GAP), h + 2 * GAP)
            return
        if self.mode == "double":
            first = self.current - (self.current % 2)
            x = max(GAP, (vw - (2 * w + GAP)) / 2)
            tall = 0
            for k, i in enumerate(p for p in (first, first + 1) if p < len(self.sizes)):
                pw, ph = self.sizes[i]
                h = w * ph / pw
                self.rects[i] = QRectF(x + k * (w + GAP), GAP, w, h)
                tall = max(tall, h)
            self._ranges(max(vw, 2 * w + 3 * GAP), tall + 2 * GAP)
            return
        y = GAP
        row_h = 0
        total_w = vw
        for i, (pw, ph) in enumerate(self.sizes):
            h = w * ph / pw
            col = i % cols
            x0 = max(GAP, (vw - (cols * w + (cols - 1) * GAP)) / 2)
            self.rects[i] = QRectF(x0 + col * (w + GAP), y, w, h)
            row_h = max(row_h, h)
            if col == cols - 1 or i == len(self.sizes) - 1:
                y += row_h + GAP
                row_h = 0
            total_w = max(total_w, x0 + cols * w + (cols - 1) * GAP + GAP)
        self._ranges(total_w, y)

    def _ranges(self, width, height):
        vp = self.viewport()
        self.horizontalScrollBar().setRange(0, max(0, int(width - vp.width())))
        self.horizontalScrollBar().setPageStep(vp.width())
        self.verticalScrollBar().setRange(0, max(0, int(height - vp.height())))
        self.verticalScrollBar().setPageStep(vp.height())
        self.verticalScrollBar().setSingleStep(40)
        self.horizontalScrollBar().setSingleStep(40)

    def resizeEvent(self, e):
        keep = self.current
        self._layout()
        self.scroll_to(keep, restore=True)
        super().resizeEvent(e)

    def set_mode(self, mode):
        if mode not in dict(MODES):
            return
        keep = self.current
        self.mode = mode
        self._layout()
        self.go(keep + 1)

    def set_zoom(self, factor):
        keep = self.current
        self.zoom = max(0.25, min(5.0, factor))
        self.cache.clear()
        self._layout()
        self.scroll_to(keep, restore=True)
        self.viewport().update()

    # ---------------------------------------------------------------- moving
    def go(self, page):
        """Shows a page (1-based) at the top."""
        if not self.sizes:
            return
        self.current = max(0, min(len(self.sizes) - 1, int(page) - 1))
        if self.mode in ("page", "double"):
            self._layout()
        self.scroll_to(self.current)
        self.page_changed.emit(self.current + 1)
        self.viewport().update()

    def scroll_to(self, index, restore=False, fraction=0.0):
        r = self.rects.get(index)
        if r is None:
            self.verticalScrollBar().setValue(0)
            return
        self.verticalScrollBar().setValue(int(r.top() - GAP + fraction * r.height()))

    def _scrolled(self, _=0):
        if self.mode in ("scroll", "scroll2") and self.rects:
            mid = self.verticalScrollBar().value() + self.viewport().height() * 0.4
            now = self.current
            for i, r in self.rects.items():
                if r.top() - GAP <= mid <= r.bottom() + GAP:
                    now = i
                    break
            if now != self.current:
                self.current = now
                self.page_changed.emit(now + 1)
        self.viewport().update()

    def wheelEvent(self, e):
        if e.modifiers() & Qt.ControlModifier:
            self.set_zoom(self.zoom * (1.12 if e.angleDelta().y() > 0 else 1 / 1.12))
            e.accept()
            return
        bar = self.verticalScrollBar()
        if self.mode in ("page", "double") and e.angleDelta().y():
            first = self.current - (self.current % 2 if self.mode == "double" else 0)
            step = 2 if self.mode == "double" else 1
            if e.angleDelta().y() < 0 and bar.value() >= bar.maximum() and first + step < len(self.sizes):
                self.go(first + step + 1)                              # the next page (or spread) when the bottom is reached
                return
            if e.angleDelta().y() > 0 and bar.value() <= 0 and first - step >= 0:
                self.go(first - step + 1)
                bar.setValue(bar.maximum())
                return
        super().wheelEvent(e)

    # ---------------------------------------------------------------- drawing the pages
    def _image(self, index, size):
        dpr = self.devicePixelRatioF()
        w, h = max(1, int(size.width() * dpr)), max(1, int(size.height() * dpr))
        key = (index, w)
        img = self.cache.get(key)
        if img is None:
            img = self.doc.render(index, QSize(w, h))
            img.setDevicePixelRatio(dpr)
            self.cache[key] = img
            while len(self.cache) > 36:
                self.cache.popitem(last=False)
        else:
            self.cache.move_to_end(key)
        return img

    def paintEvent(self, e):
        p = QPainter(self.viewport())
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.viewport().rect(), self.bg)
        ox, oy = self.horizontalScrollBar().value(), self.verticalScrollBar().value()
        view = QRectF(ox, oy, self.viewport().width(), self.viewport().height())
        hits = self._hit_rects()
        for i, r in self.rects.items():
            if not r.intersects(view):
                continue
            tl = QPointF(r.left() - ox, r.top() - oy)
            box = QRectF(tl, r.size())
            p.fillRect(box, QColor("#ffffff"))
            p.drawImage(box, self._image(i, r.size()))
            self._paint_strokes(p, i, box)
            self._paint_hits(p, i, box, hits)
            self._paint_marks(p, i, box)
        p.end()

    def _to_box(self, box, index, x, y):
        pw, ph = self.sizes[index]
        return QPointF(box.left() + x / pw * box.width(), box.top() + y / ph * box.height())

    def _paint_marks(self, p, index, box):
        for m in self.marks.get(index, []):
            x0, y0, x1, y1 = m["rect"]
            a, b = self._to_box(box, index, x0, y0), self._to_box(box, index, x1, y1)
            r = QRectF(a, b).normalized()
            active = bool(m.get("active"))
            color = QColor(m["color"]) if m.get("color") else QColor("#1d6cb0" if active else "#5a8fc0")
            if m.get("badge"):                                  # a numbered round badge (the grader's comment)
                rad = 12 if active else 9
                p.save()
                p.setPen(QPen(QColor("#ffffff"), 2 if active else 1.2))
                p.setBrush(color)
                p.drawEllipse(r.center(), rad, rad)
                font = p.font()
                font.setPixelSize(12 if active else 10)
                font.setBold(True)
                p.setFont(font)
                p.setPen(QColor("#ffffff"))
                p.drawText(QRectF(r.center().x() - rad, r.center().y() - rad, 2 * rad, 2 * rad), Qt.AlignCenter, str(m.get("label") or ""))
                p.restore()
                continue
            if m.get("sentence"):
                p.fillRect(r, QColor(color.red(), color.green(), color.blue(), 150 if active else 70))
                continue
            p.setPen(QPen(color, 2.5 if active else 1.5))
            p.setBrush(QColor(color.red(), color.green(), color.blue(), 38 if active else 14))
            p.drawRoundedRect(r, 4, 4)
            label = str(m.get("label") or "")[:48]
            if label and (active or m.get("chip")):
                p.setPen(Qt.NoPen)
                p.setBrush(color)
                chip = QRectF(r.left(), r.top() - 20, min(260, 14 + 7.2 * len(label)), 18)
                p.drawRoundedRect(chip, 4, 4)
                p.setPen(QColor("#ffffff"))
                p.drawText(chip.adjusted(6, 0, -4, 0), Qt.AlignVCenter | Qt.AlignLeft, label)

    def _paint_strokes(self, p, index, box):
        strokes = list(self.strokes.get(str(index + 1), []))
        if self.live and self.live[0] == index:
            strokes.append(self.live[1])
        for s in strokes:
            color = QColor(s.get("c") or "#d62828")
            if s["t"] == "hr":
                color.setAlpha(110)
                for x0, y0, x1, y1 in s["r"]:
                    p.fillRect(QRectF(box.left() + x0 * box.width(), box.top() + y0 * box.height(), (x1 - x0) * box.width(), (y1 - y0) * box.height()), color)
                continue
            if s["t"] == "hl":
                color.setAlpha(100)
            pts = s["p"]
            width = max(1.0, float(s.get("w") or 0.004) * box.width())
            pen = QPen(color, width * (3 if s["t"] == "hl" else 1))
            pen.setCapStyle(Qt.RoundCap if s["t"] == "pen" else Qt.FlatCap)
            pen.setJoinStyle(Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            path = QPainterPath(QPointF(box.left() + pts[0][0] * box.width(), box.top() + pts[0][1] * box.height()))
            for x, y in pts[1:]:
                path.lineTo(box.left() + x * box.width(), box.top() + y * box.height())
            if len(pts) == 1:
                path.lineTo(path.currentPosition() + QPointF(0.1, 0))
            p.drawPath(path)

    # ---------------------------------------------------------------- search
    def find(self, text):
        self.hit_index = -1
        self.search.setSearchString(text or "")
        self._hits_changed()

    def _rows(self):
        return self.search.rowCount(QModelIndex())

    def _hits_changed(self, *_):
        self.hits_changed.emit(self._rows())
        self.viewport().update()

    def _hit_rects(self):
        """{page index: [QRectF in points]} of the search hits that are drawn (those on the pages shown)."""
        out = {}
        if not self.search.searchString():
            return out
        for i in self.rects:
            try:
                links = self.search.resultsOnPage(i)
            except Exception:
                links = []
            rects = [r for link in links for r in link.rectangles()]
            if rects:
                out[i] = rects
        return out

    def _paint_hits(self, p, index, box, hits):
        rects = hits.get(index)
        if not rects:
            return
        current = self._current_hit()
        for r in rects:
            a, b = self._to_box(box, index, r.left(), r.top()), self._to_box(box, index, r.right(), r.bottom())
            hot = current is not None and current[0] == index and abs(r.left() - current[1].x()) < 1.5 and abs(r.top() - current[1].y()) < 8
            p.fillRect(QRectF(a, b).normalized(), QColor(255, 140, 0, 150) if hot else QColor(255, 220, 0, 110))

    def _current_hit(self):
        if self.hit_index < 0 or self.hit_index >= self._rows():
            return None
        ix = self.search.index(self.hit_index, 0)
        page = self.search.data(ix, int(QPdfSearchModel.Role.Page))
        loc = self.search.data(ix, int(QPdfSearchModel.Role.Location))
        return (int(page), loc) if page is not None and loc is not None else None

    def step_hit(self, direction):
        n = self._rows()
        if not n:
            return 0
        self.hit_index = (self.hit_index + direction) % n
        hit = self._current_hit()
        if hit:
            page, loc = hit
            self.go(page + 1) if self.mode in ("page", "double") else None
            r = self.rects.get(page)
            if r is not None:
                pw, ph = self.sizes[page]
                self.verticalScrollBar().setValue(max(0, int(r.top() + loc.y() / ph * r.height() - self.viewport().height() * 0.3)))
        self.viewport().update()
        return self.hit_index + 1

    # ---------------------------------------------------------------- marks
    def set_marks(self, marks):
        """marks: [{"n", "label", "page" (0-based), "size": (W, H), "sentence", "active", "rect": (x0, y0, x1, y1) in points of the page}]"""
        self.marks = {}
        for m in marks or []:
            self.marks.setdefault(int(m["page"]), []).append(m)
        self.viewport().update()

    def show_mark(self):
        """Scrolls to the active mark (or the first one)."""
        for index, items in sorted(self.marks.items()):
            for m in items:
                if m.get("active"):
                    r = self.rects.get(index)
                    if self.mode in ("page", "double"):
                        self.go(index + 1)
                        r = self.rects.get(index)
                    if r is not None:
                        pw, ph = self.sizes[index]
                        self.verticalScrollBar().setValue(max(0, int(r.top() + m["rect"][1] / ph * r.height() - 80)))
                    return

    # ---------------------------------------------------------------- drawing
    def attach(self, book_id, path):
        """Makes the file drawable (pen, highlighter) and loads what was drawn."""
        self.book_id = book_id
        self.strokes = annotations.load(book_id) if book_id else {}
        self.lines = {}
        self._words_path = str(path)

    def set_tool(self, tool):
        self.tool = tool if tool in ("pen", "hl", "eraser") else None
        self.viewport().setCursor(Qt.CrossCursor if self.tool else Qt.ArrowCursor)

    def _page_at(self, pos):
        ox, oy = self.horizontalScrollBar().value(), self.verticalScrollBar().value()
        point = QPointF(pos.x() + ox, pos.y() + oy)
        for i, r in self.rects.items():
            if r.contains(point):
                return i, ((point.x() - r.left()) / r.width(), (point.y() - r.top()) / r.height())
        return None, None

    def _text_lines(self, index):
        key = str(index + 1)
        if not self.lines and getattr(self, "_words_path", None):
            try:
                self.lines = annotations.words(self._words_path, Path(self._words_path).stat().st_mtime)
            except Exception:
                self.lines = {}
        return self.lines.get(key) or []

    def mousePressEvent(self, e):
        if not (self.tool and self.book_id and e.button() == Qt.LeftButton):
            return super().mousePressEvent(e)
        index, frac = self._page_at(e.position())
        if index is None:
            return
        if self.tool == "eraser":
            self._erase(index, frac)
            self.live = (index, None)
        elif self.tool == "hl" and self._text_lines(index):
            self.live = (index, {"t": "hr", "c": self.hl_color, "r": [], "_from": frac, "_to": frac})
            self._snap(self.live[1], index)
        else:
            pen = self.tool == "pen"
            self.live = (index, {"t": "pen" if pen else "hl", "c": self.pen_color if pen else self.hl_color, "w": 0.0035 if pen else 0.006, "p": [[round(frac[0], 4), round(frac[1], 4)]]})
        self.viewport().update()

    def mouseMoveEvent(self, e):
        if not self.live:
            return super().mouseMoveEvent(e)
        index, stroke = self.live
        r = self.rects.get(index)
        if r is None:
            return
        ox, oy = self.horizontalScrollBar().value(), self.verticalScrollBar().value()
        frac = (min(1, max(0, (e.position().x() + ox - r.left()) / r.width())), min(1, max(0, (e.position().y() + oy - r.top()) / r.height())))
        if stroke is None:
            self._erase(index, frac)
        elif stroke["t"] == "hr":
            stroke["_to"] = frac
            self._snap(stroke, index)
        else:
            last = stroke["p"][-1]
            if abs(frac[0] - last[0]) + abs(frac[1] - last[1]) > 0.0008:
                stroke["p"].append([round(frac[0], 4), round(frac[1], 4)])
        self.viewport().update()

    def mouseReleaseEvent(self, e):
        if not self.live:
            return super().mouseReleaseEvent(e)
        index, stroke = self.live
        self.live = None
        if stroke is not None:
            clean = {k: v for k, v in stroke.items() if not k.startswith("_")}
            if (clean["t"] == "hr" and clean["r"]) or (clean["t"] != "hr" and clean["p"]):
                key = str(index + 1)
                self.undo.append((key, list(self.strokes.get(key, []))))
                self.strokes[key] = list(self.strokes.get(key, [])) + [clean]
                self._save(index)
        self.viewport().update()

    def _snap(self, stroke, index):
        """The highlighter follows the lines of text between where the press began and where the pointer is now."""
        lines = self._text_lines(index)
        (xa, ya), (xb, yb) = stroke["_from"], stroke["_to"]
        if (yb, xb) < (ya, xa):
            xa, ya, xb, yb = xb, yb, xa, ya
        picked = [ln for ln in lines if ln[1] >= ya - 0.004 and ln[0] <= yb + 0.004]
        boxes = []
        for n, (y0, y1, xs) in enumerate(picked):
            left, right = min(xs), max(xs)
            if n == 0 and len(picked) >= 1:
                left = min(xs[0::2], key=lambda x: abs(x - xa)) if xa > left else left
            if n == len(picked) - 1:
                right = min(xs[1::2], key=lambda x: abs(x - xb)) if xb < right else right
            if right > left:
                boxes.append([round(left, 4), round(y0, 4), round(right, 4), round(y1, 4)])
        stroke["r"] = boxes

    def _erase(self, index, frac):
        key = str(index + 1)
        items = self.strokes.get(key, [])
        keep = []
        for s in items:
            hit = False
            if s["t"] == "hr":
                hit = any(x0 - 0.01 <= frac[0] <= x1 + 0.01 and y0 - 0.008 <= frac[1] <= y1 + 0.008 for x0, y0, x1, y1 in s["r"])
            else:
                hit = any(abs(x - frac[0]) < 0.014 and abs(y - frac[1]) < 0.014 for x, y in s["p"])
            if not hit:
                keep.append(s)
        if len(keep) != len(items):
            self.undo.append((key, list(items)))
            self.strokes[key] = keep
            self._save(index)

    def undo_last(self):
        if not self.undo:
            return
        key, before = self.undo.pop()
        self.strokes[key] = before
        self._save(int(key) - 1)
        self.viewport().update()

    def _save(self, index):
        if self.book_id:
            annotations.set_page(self.book_id, index + 1, self.strokes.get(str(index + 1), []))
            self.drawn.emit(index + 1)

    def clear_drawings(self):
        if self.book_id:
            annotations.clear(self.book_id)
            self.strokes, self.undo = {}, []
            self.viewport().update()


class PdfReader(QWidget):
    """The canvas with its toolbar: a back button (optional), the title, page box, zoom, view, search and (for a file that can be drawn on) the drawing tools."""
    back_requested = Signal()
    page_changed = Signal(int)

    def __init__(self, has_back=True, margins=(24, 16, 24, 8)):
        super().__init__()
        self.setObjectName("page")
        self.book = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(*margins)
        lay.setSpacing(6)
        head = QHBoxLayout()                                   # the title takes the width that is left (it wraps), so a narrow window (a Reference window of the Note Reader) can shrink
        if has_back:
            back = QPushButton("‹ Back")
            back.clicked.connect(self.back_requested.emit)
            head.addWidget(back)
        self.title = QLabel()
        self.title.setStyleSheet("font-size: 17px; font-weight: 700; background: transparent;")
        self.title.setWordWrap(True)
        self.title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        head.addWidget(self.title, 1)
        lay.addLayout(head)
        bar = QHBoxLayout()                                     # one row, the controls evenly spaced: the page box, zoom out, zoom in, fit, the page layout (icons only, the tooltips say what they are)
        bar.setSpacing(0)
        self.page = QSpinBox()
        self.page.setMinimum(1)
        self.page.setFixedWidth(66)
        self.page.setToolTip("the page")
        self.total = QLabel("/ 1")
        self.page.valueChanged.connect(lambda n: self.canvas.go(n))
        zoom_out, zoom_in, fit = QPushButton(), QPushButton(), QPushButton()                  # icons, like the old reader (zoom out, zoom in, fit to the width)
        self.icon_buttons = [(zoom_out, "zoom_out"), (zoom_in, "zoom_in"), (fit, "fit")]
        for small in (zoom_out, zoom_in, fit):
            small.setFixedWidth(38)
            small.setStyleSheet("padding: 7px 0;")
        zoom_out.setToolTip("zoom out")
        zoom_in.setToolTip("zoom in")
        fit.setToolTip("fit the pages to the width of the window")
        zoom_out.clicked.connect(lambda: self.canvas.set_zoom(self.canvas.zoom / 1.15))
        zoom_in.clicked.connect(lambda: self.canvas.set_zoom(self.canvas.zoom * 1.15))
        fit.clicked.connect(lambda: self.canvas.set_zoom(1.0))
        self.mode = QComboBox()
        self.mode.setFixedWidth(62)
        self.mode.setIconSize(QSize(20, 20))
        for key, label in MODES:
            self.mode.addItem(icons.themed(key), "", key)                            # icon only; the tooltip of the item and of the box names the layout
            self.mode.setItemData(self.mode.count() - 1, label.lower(), Qt.ToolTipRole)

        def mode_changed(_=0):
            self.mode.setToolTip("page layout: " + dict(MODES)[self.mode.currentData()].lower())
            self.canvas.set_mode(self.mode.currentData())

        self.mode.currentIndexChanged.connect(mode_changed)
        self.mode.setToolTip("page layout: " + dict(MODES)[self.mode.currentData()].lower())
        pages = QWidget()                                       # the page box and the page count stay together
        pl = QHBoxLayout(pages)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(6)
        pl.addWidget(self.page)
        pl.addWidget(self.total)
        items = (pages, zoom_out, zoom_in, fit, self.mode)
        for n, w in enumerate(items):
            if n:
                bar.addStretch(1)
            bar.addWidget(w)
        bar2 = QHBoxLayout()
        bar2.setSpacing(6)
        self.find = QLineEdit()
        self.find.setPlaceholderText("Find in the file")
        self.find.setClearButtonEnabled(True)
        self.find.setToolTip("search the text of the file; Enter goes to the next match")
        self.hits = QLabel("")
        prev, nxt = QPushButton(), QPushButton()
        self.icon_buttons += [(prev, "chev_up"), (nxt, "chev_down")]
        for b, tip in ((prev, "previous match"), (nxt, "next match")):
            b.setFixedWidth(38)
            b.setStyleSheet("padding: 7px 0;")
            b.setToolTip(tip)
        bar2.addWidget(self.find, 1)
        bar2.addWidget(prev)
        bar2.addWidget(nxt)
        bar2.addWidget(self.hits)
        lay.addLayout(bar2)                                     # the search row first, then the page, the zoom and the layout
        lay.addLayout(bar)
        self.tools = QWidget()
        tl = FlowLayout(self.tools, h=4, v=4)
        tl.setContentsMargins(0, 0, 0, 0)
        self.tool_buttons = {}
        for key, label, tip in (("pen", "Pen", "draw on the page"), ("hl", "Highlighter", "highlight lines of text"), ("eraser", "Eraser", "erase what you drew")):
            b = QToolButton()
            b.setText(label)
            b.setCheckable(True)
            b.setToolTip(tip)
            b.clicked.connect(lambda _=False, k=key: self.choose_tool(k))
            self.tool_buttons[key] = b
            tl.addWidget(b)
        self.color = QComboBox()
        self.color.setToolTip("the color of the pen or the highlighter")
        self.color.currentIndexChanged.connect(self._color)
        undo = QToolButton()
        undo.setText("Undo")
        undo.setToolTip("undo the last drawing")
        undo.clicked.connect(lambda: self.canvas.undo_last())
        tl.addWidget(self.color)
        tl.addWidget(undo)
        lay.addWidget(self.tools)
        self.canvas = PdfCanvas()
        lay.addWidget(self.canvas, 1)
        self.canvas.page_changed.connect(self._shown)
        self.canvas.key_pressed.connect(self._key)
        self.canvas.hits_changed.connect(lambda n: self.hits.setText(f"{n} match{'es' if n != 1 else ''}" if self.find.text() else ""))
        self.find.textChanged.connect(self.canvas.find)
        self.find.returnPressed.connect(lambda: self._step(1))
        prev.clicked.connect(lambda: self._step(-1))
        nxt.clicked.connect(lambda: self._step(1))
        self.tools.hide()
        self.refresh_icons()

    def refresh_icons(self):
        """The icons of the toolbar in the text color of the page (also after Light / Dark was changed)."""
        for button, name in self.icon_buttons:
            button.setIcon(icons.themed(name, 20))
        for i in range(self.mode.count()):
            self.mode.setItemIcon(i, icons.themed(self.mode.itemData(i), 20))

    @property
    def doc(self):
        return self.canvas.doc

    # ---------------------------------------------------------------- API
    def open(self, book, page=1, marks=None, drawable=False, view="scroll"):
        self.book = book
        self.title.setText(book["title"])
        path = data_path(book["pdf_path"])
        self.mode.blockSignals(True)
        self.mode.setCurrentIndex(max(0, self.mode.findData(view)))
        self.mode.blockSignals(False)
        self.canvas.mode, self.canvas.zoom = view if view in dict(MODES) else "scroll", 1.0
        self.canvas.load(path, page)
        n = max(1, self.canvas.page_count())
        self.page.blockSignals(True)
        self.page.setMaximum(n)
        self.page.setValue(max(1, min(n, int(page or 1))))
        self.page.blockSignals(False)
        self.total.setText(f"/ {n}")
        self.find.clear()
        self.canvas.attach(book["id"] if drawable else None, path)
        self.tools.setVisible(bool(drawable))
        self.choose_tool(None)
        self._fill_colors()
        self.canvas.set_marks(marks)

    def go(self, page):
        self.canvas.go(page)

    def set_marks(self, marks, show=True):
        self.canvas.set_marks(marks)
        if show:
            self.canvas.show_mark()

    def choose_tool(self, tool):
        current = self.canvas.tool
        tool = None if tool == current else tool
        self.canvas.set_tool(tool)
        for k, b in self.tool_buttons.items():
            b.setChecked(k == tool)
        self._fill_colors()

    def _fill_colors(self):
        self.color.blockSignals(True)
        self.color.clear()
        colors = HL_COLORS if self.canvas.tool == "hl" else PEN_COLORS
        for c in colors:
            self.color.addItem("", c)
            self.color.setItemData(self.color.count() - 1, QColor(c), Qt.DecorationRole)
        current = self.canvas.hl_color if self.canvas.tool == "hl" else self.canvas.pen_color
        self.color.setCurrentIndex(max(0, colors.index(current) if current in colors else 0))
        self.color.setEnabled(self.canvas.tool in ("pen", "hl"))
        self.color.blockSignals(False)

    def _color(self, _=0):
        c = self.color.currentData()
        if not c:
            return
        if self.canvas.tool == "hl":
            self.canvas.hl_color = c
        else:
            self.canvas.pen_color = c

    def _step(self, direction):
        n = self.canvas.step_hit(direction)
        if n:
            self.hits.setText(f"{n} of {self.canvas.search.rowCount()}")

    def _key(self, text):
        """The drawing keys of Settings > Keyboard Shortcuts (they work while the pointer is in the file and nothing is typed): draw, pen, highlighter, eraser, undo, leave."""
        if not self.canvas.book_id:
            return
        from core import settings
        keys = settings.get_keys()["reader"]
        action = next((a for a, k in keys.items() if k == text), None)
        if action == "draw":
            self.choose_tool(self.canvas.tool or "pen")                    # on: the pen; off when a tool is already on
        elif action in ("pen", "highlighter", "eraser"):
            tool = {"pen": "pen", "highlighter": "hl", "eraser": "eraser"}[action]
            if self.canvas.tool != tool:
                self.choose_tool(tool)
        elif action == "undo":
            self.canvas.undo_last()
        elif action == "leave" and self.canvas.tool:
            self.choose_tool(self.canvas.tool)

    def _shown(self, n):
        self.page.blockSignals(True)
        self.page.setValue(n)
        self.page.blockSignals(False)
        self.page_changed.emit(n)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_F and e.modifiers() & Qt.ControlModifier:
            self.find.setFocus()
            self.find.selectAll()
            return
        super().keyPressEvent(e)
