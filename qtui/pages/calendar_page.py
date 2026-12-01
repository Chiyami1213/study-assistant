"""The Calendar (native): the week or the day as a time grid (classes, activities, events, exams, study sessions, free time, the time now), the month, the terms and Auto-Plan, the blocks on the left to drag
into the schedule, the study timer, and the Task List beside it. A block of the grid is moved, resized or opened (drag it, drag its top or bottom edge, click it); dragging over empty time adds a study
session or an event; a block of the panel dropped on the grid adds its weekly time or a study session. The windows are in `qtui/planner_dialogs.py`."""
import calendar
import time
from datetime import date, datetime, timedelta

from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSplitter, QStackedWidget, QVBoxLayout,
                               QWidget)

from core import crud, settings
from planner import actions as A
from planner import commit_store, gridview, service, session_store, store as planner_store, task_store, timeutil, track_store
from planner.models import PlannerError
from qtui import icons, planner_dialogs as PD
from qtui.calendar_panel import MIME, BlocksPanel
from qtui.pages.tasklist_page import TaskListPage
from qtui.task_dialogs import TaskDialog
from qtui.widgets import Segmented
from planner import plan_grid

WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
MONTHS = list(calendar.month_name)
GUTTER, HEAD_H, PILL_H = 58, 50, 20
SNAP = 15                                  # minutes: a drag lands on a quarter of an hour
EDGE = 7                                   # pixels at the top and bottom of a block that resize it


def _span_title(view, days):
    a, b = days[0], days[-1]
    if view == "Day":
        return f"{WEEKDAYS[(a.weekday() + 1) % 7]}, {MONTHS[a.month][:3]} {a.day}, {a.year}"
    return (f"{MONTHS[a.month][:3]} {a.day} – {b.day}" if a.month == b.month else f"{MONTHS[a.month][:3]} {a.day} – {MONTHS[b.month][:3]} {b.day}") + f", {b.year}"


class PlannerGrid(QWidget):
    """The time grid of the days shown, painted in one piece: a click on a block says which one (`clicked(item, day)`)."""
    clicked = Signal(object, object)              # a block (no editing): kept for older callers
    open_requested = Signal(str)                  # "session:12", "event:4" or "occ:course:3:2026-09-07"
    edited = Signal(str, str, object, int)        # action (move, resize, resizetop), the block's ref, the day and the minute it was dragged to
    created = Signal(object, int, int)            # a day and the start and end minute of empty time that was dragged over
    dropped = Signal(str, object, int)            # a block of the panel (course:3, activity:2, event:0) dropped at a day and a minute
    delete_requested = Signal(str)
    scaled = Signal(int)                          # the height of an hour (pixels) after the hour labels were dragged
    suggestion_ticked = Signal(int)               # the check box of a study session that Auto-Plan suggests: add it to the calendar

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.drag = None
        self.pills = []
        self.palette_colors = {"bg": "#0e1117", "text": "#e6e6e6", "border": "#2a2c33", "accent": "#4c8dff", "card": "#1b1c20"}
        self.data = None
        self.days = []
        self.hits = []
        self.top_offset = 0                           # how far the grid is scrolled: the day header is drawn at this height, so it stays on top

    def set_top_offset(self, y):
        self.top_offset = max(0, int(y))
        self.update()

    def set_data(self, days, today, data, colors):
        self.days, self.today, self.data, self.palette_colors = days, today, data, colors
        items, allday, off, lo, hi, now_min, free, hour_px = data
        rows = max([len(allday.get(d, [])) for d in days] + [0])
        self.allday_h = (rows * (PILL_H + 3) + 8) if rows else 6
        self.setMinimumHeight(HEAD_H + self.allday_h + (hi - lo) * hour_px + 10)
        self.update()

    def _col(self, i):
        w = (self.width() - GUTTER) / max(1, len(self.days))
        return GUTTER + i * w, w

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = self.palette_colors
        p.fillRect(self.rect(), QColor(c["bg"]))
        self.hits = []
        self.pills = []
        if not self.data:
            p.end()
            return
        items, allday, off, lo, hi, now_min, free, hour_px = self.data
        text, border, accent = QColor(c["text"]), QColor(c["border"]), QColor(c["accent"])
        body_top = HEAD_H + self.allday_h
        font = QFont(self.font())
        small = QFont(font)
        small.setPixelSize(11)
        bold = QFont(font)
        bold.setBold(True)
        p.setFont(small)
        # the hours
        for h in range(lo, hi):
            y = body_top + (h - lo) * hour_px
            p.setPen(QPen(border, 1))
            p.drawLine(GUTTER, y, self.width(), y)
            p.setPen(text)
            p.drawText(QRectF(0, y - 2, GUTTER - 8, 16), Qt.AlignRight | Qt.AlignTop, settings.fmt_clock(h, 0))
        for i, d in enumerate(self.days):
            x, w = self._col(i)
            p.setPen(QPen(border, 1))
            p.drawLine(int(x), body_top, int(x), self.height())
            if d in off:
                p.fillRect(QRectF(x, body_top, w, self.height() - body_top), QColor(128, 128, 128, 26))
            if d == self.today:
                a = QColor(accent)
                p.fillRect(QRectF(x, body_top, w, self.height() - body_top), QColor(a.red(), a.green(), a.blue(), 22))
            for it in free.get(d, []):
                r = QRectF(x + 2, body_top + (it.start - lo * 60) * hour_px / 60, w - 4, (it.end - it.start) * hour_px / 60)
                p.fillRect(r, QColor(124, 106, 255, 28))
                p.setPen(QColor(124, 106, 255, 170))
                p.drawText(r.adjusted(6, 2, -4, 0), Qt.AlignTop | Qt.AlignLeft, it.title)
            for it, lane, count in plan_grid.lanes(items.get(d, [])):
                top = body_top + (it.start - lo * 60) * hour_px / 60
                height = max((it.end - it.start) * hour_px / 60 - 2, 18)
                bw = (w - 4) / count
                r = QRectF(x + 2 + lane * bw, top, bw - 2, height)
                self._block(p, it, r, small, bold)
                self.hits.append((r, it, d))
            if d == self.today and now_min is not None and lo * 60 <= now_min <= hi * 60:
                y = body_top + (now_min - lo * 60) * hour_px / 60
                p.setPen(QPen(QColor("#e0392b"), 2))
                p.drawLine(int(x), int(y), int(x + w), int(y))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(border, 1))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 10, 10)
        self._paint_ghost(p)
        self._paint_header(p, self.top_offset, small, bold)
        p.end()

    def _paint_header(self, p, y0, small, bold):
        """The weekday names, the day numbers and the all-day strip. They stay at the top of the view while the hours scroll under them (`y0` is how far the grid is scrolled)."""
        c = self.palette_colors
        items, allday, off, lo, hi, now_min, free, hour_px = self.data
        text, border, accent = QColor(c["text"]), QColor(c["border"]), QColor(c["accent"])
        body_top = HEAD_H + self.allday_h
        p.save()
        p.fillRect(QRectF(1, y0 + (1 if y0 == 0 else 0), self.width() - 2, body_top - (1 if y0 == 0 else 0)), QColor(c["bg"]))
        p.translate(0, y0)
        # headers and the all-day strip
        for i, d in enumerate(self.days):
            x, w = self._col(i)
            today = d == self.today
            p.setPen(accent if today else text)
            p.setFont(small)
            p.drawText(QRectF(x, 4, w, 16), Qt.AlignCenter, WEEKDAYS[(d.weekday() + 1) % 7])
            p.setFont(bold)
            if today:
                p.setBrush(accent)
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(x + w / 2, 33), 14, 14)
                p.setPen(QColor("#ffffff"))
            p.drawText(QRectF(x, 20, w, 26), Qt.AlignCenter, f"{d.day:02d}")
            y = HEAD_H + 4
            for row in allday.get(d, []):
                label, color = row[0], row[1]
                r = QRectF(x + 3, y, w - 6, PILL_H)
                p.setBrush(QColor(color))
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(r, 5, 5)
                p.setPen(QColor("#ffffff"))
                p.setFont(small)
                p.drawText(r.adjusted(6, 0, -4, 0), Qt.AlignVCenter | Qt.AlignLeft, p.fontMetrics().elidedText(label, Qt.ElideRight, int(r.width() - 10)))
                if len(row) > 2 and row[2]:
                    self.pills.append((r.translated(0, y0), row[2]))
                y += PILL_H + 3
        p.setPen(QPen(border, 1))
        p.drawLine(0, body_top, self.width(), body_top)
        p.restore()

    def _block(self, p, it, r, small, bold):
        color = QColor(it.color)
        if it.kind == "commute":
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(color, Qt.BDiagPattern))
            p.drawRoundedRect(r, 4, 4)
            return
        if it.kind == "personal":                                              # a shower or a meal: a soft box with a plain edge
            fill = QColor(color)
            fill.setAlpha(60)
            p.setBrush(fill)
            p.setPen(QPen(color, 1))
            p.drawRoundedRect(r, 6, 6)
            p.setPen(QColor(self.palette_colors["text"]))
            if r.height() < 44:                                                 # a short one (30 minutes): the name and the time on one line
                p.setFont(bold)
                p.drawText(r.adjusted(6, 0, -4, 0), Qt.AlignVCenter | Qt.AlignLeft, p.fontMetrics().elidedText(f"{it.title}  {plan_grid.hhmm(it.start)} - {plan_grid.hhmm(it.end)}", Qt.ElideRight, int(r.width() - 10)))
                return
        elif it.kind == "suggestion":                                         # what Auto-Plan suggests: a light dotted box with a check box at its bottom right
            fill = QColor(color)
            fill.setAlpha(24)
            p.setBrush(fill)
            p.setPen(QPen(color, 1.6, Qt.DotLine))
            p.drawRoundedRect(r, 6, 6)
            p.setPen(QColor(self.palette_colors["text"]))
        elif it.kind == "session":
            fill = QColor(color)
            fill.setAlpha(46)
            p.setBrush(fill)
            pen = QPen(color, 1.5, Qt.DashLine)
            p.setPen(pen)
            p.drawRoundedRect(r, 6, 6)
            if it.progress > 0:
                used = QColor(color)
                used.setAlpha(120)
                p.fillRect(QRectF(r.x() + 1, r.bottom() - 4, (r.width() - 2) * min(1.0, it.progress), 3), used)
            if it.level:
                p.setBrush(QColor(plan_grid.LEVEL_COLORS.get(it.level, "#6b7280")))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(r.right() - 9, r.top() + 9), 4, 4)
            p.setPen(QColor(self.palette_colors["text"]))
        else:
            g = QLinearGradient(r.topLeft(), r.bottomRight())
            g.setColorAt(0, color)
            g.setColorAt(1, QColor(crud.darken(it.color)))
            p.setBrush(QBrush(g))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(r, 6, 6)
            p.setPen(QColor("#ffffff"))
        p.setFont(small)
        inner = r.adjusted(6, 3, -6, -2)
        p.drawText(inner, Qt.AlignTop | Qt.AlignLeft, f"{plan_grid.hhmm(it.start)} - {plan_grid.hhmm(it.end)}")
        if inner.height() > 28:
            p.setFont(bold)
            wanted = p.fontMetrics().boundingRect(QRect(0, 0, max(10, int(inner.width())), 2000), int(Qt.TextWordWrap), it.title).height()      # a long title takes more lines
            p.drawText(inner.adjusted(0, 14, 0, 0), Qt.AlignTop | Qt.AlignLeft | Qt.TextWordWrap, it.title)
            below = 14 + wanted + 2                                             # the second line starts under the last line of the title, never over it
            if it.sub and inner.height() > below + 14 and it.kind != "commute":
                p.setFont(small)
                p.save()
                p.setClipRect(inner)                                           # a long line (what to review) wraps, and never runs out of its block
                p.drawText(inner.adjusted(0, below, -18 if it.kind == "suggestion" else 0, 0), Qt.AlignTop | Qt.AlignLeft | Qt.TextWordWrap, it.sub)
                p.restore()
        if it.kind == "suggestion":
            box = self._check_rect(r)
            p.setBrush(QColor(self.palette_colors["bg"]))
            p.setPen(QPen(QColor(self.palette_colors["text"]), 1.6))
            p.drawRoundedRect(box, 4, 4)

    @staticmethod
    def _check_rect(r):
        """The check box at the bottom right of a suggested session (in the middle of the right edge when the block is short)."""
        size = 16.0
        y = r.bottom() - size - 6 if r.height() >= 40 else r.center().y() - size / 2
        return QRectF(r.right() - size - 6, y, size, size)

    def _hit(self, pos):
        for r, it, d in reversed(self.hits):
            if r.contains(pos):
                return it, d
        return None

    def _geometry(self):
        items, allday, off, lo, hi, now_min, free, hour_px = self.data
        return lo, hi, hour_px, HEAD_H + self.allday_h

    def _day_at(self, x):
        if not self.days:
            return None
        w = (self.width() - GUTTER) / len(self.days)
        i = int((x - GUTTER) // w)
        return self.days[max(0, min(len(self.days) - 1, i))] if x >= GUTTER else None

    def _minutes_at(self, y):
        lo, hi, hour_px, top = self._geometry()
        return lo * 60 + (y - top) * 60.0 / hour_px

    @staticmethod
    def _snap(minutes):
        return int(round(minutes / SNAP) * SNAP)

    def _editable(self, it):
        return bool(it.ref) and it.kind not in ("commute", "personal", "suggestion")

    def _zone(self, it, r, pos):
        if not self._editable(it):
            return "open"
        if pos.y() <= r.top() + EDGE:
            return "resizetop"
        if pos.y() >= r.bottom() - EDGE:
            return "resize"
        return "move"

    def _under_header(self, pos):
        """The scrolled-away part of the grid that the pinned header covers (the pills of the header itself are tested before this)."""
        return bool(self.data) and self.top_offset > 0 and self.top_offset <= pos.y() < self.top_offset + HEAD_H + self.allday_h

    def _on_axis(self, pos):
        """The strip of hour labels at the left of the grid: dragging it up or down scales the hours."""
        return bool(self.data) and pos.x() < GUTTER and pos.y() >= self._geometry()[3]

    def _scale_to(self, px):
        items, allday, off, lo, hi, now_min, free, _old = self.data
        px = max(settings.HOUR_PX_RANGE[0], min(settings.HOUR_PX_RANGE[1], int(px)))
        self.data = (items, allday, off, lo, hi, now_min, free, px)
        self.setMinimumHeight(HEAD_H + self.allday_h + (hi - lo) * px + 10)
        self.update()
        return px

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton or not self.data:
            return
        pos = e.position()
        for r, ref in self.pills:
            if r.contains(pos):
                self.open_requested.emit(ref)
                return
        if self._under_header(pos):
            return
        if self._on_axis(pos):
            self.drag = {"kind": "scale", "press": pos, "start": self._geometry()[2], "px": self._geometry()[2], "moved": False}
            return
        for r, it, d in reversed(self.hits):
            if it.kind == "suggestion" and r.contains(pos):                     # a suggestion is not dragged or opened: only its check box does something
                if self._check_rect(r).adjusted(-5, -5, 5, 5).contains(pos):
                    self.suggestion_ticked.emit(int(it.ref.split(":")[1]))
                return
        for r, it, d in reversed(self.hits):
            if r.contains(pos) and it.kind not in ("commute", "personal"):
                kind = self._zone(it, r, pos)
                self.drag = {"kind": kind, "item": it, "day": d, "rect": r, "press": pos, "moved": False, "ghost": QRectF(r), "target": (d, it.start, it.end)}
                return
        body_top = self._geometry()[3]
        day = self._day_at(pos.x())
        if day is not None and pos.y() >= body_top:
            m = self._snap(self._minutes_at(pos.y()))
            self.drag = {"kind": "create", "day": day, "press": pos, "moved": False, "start": m, "end": m, "ghost": None}

    def mouseMoveEvent(self, e):
        pos = e.position()
        if self.drag:
            self._dragging(pos)
            return
        if self._under_header(pos):
            self.setCursor(Qt.PointingHandCursor if any(r.contains(pos) for r, _ in self.pills) else Qt.ArrowCursor)
            self.setToolTip("")
            return
        if self._on_axis(pos):
            self.setCursor(Qt.SizeVerCursor)
            self.setToolTip("drag up or down to change the height of an hour")
            return
        hit = self._hit(pos)
        if hit and hit[0].kind == "suggestion":
            r = next(r for r, i, dd in reversed(self.hits) if i is hit[0])
            on_box = self._check_rect(r).adjusted(-5, -5, 5, 5).contains(pos)
            self.setCursor(Qt.PointingHandCursor if on_box else Qt.ArrowCursor)
            self.setToolTip("tick the box to add this study session to your calendar" if on_box else f"{hit[0].title}\n{plan_grid.hhmm(hit[0].start)} - {plan_grid.hhmm(hit[0].end)}\n{hit[0].sub}")
            return
        if hit:
            it, d = hit
            r = next(r for r, i, dd in reversed(self.hits) if i is it)
            zone = self._zone(it, r, pos)
            self.setCursor({"resize": Qt.SizeVerCursor, "resizetop": Qt.SizeVerCursor, "move": Qt.OpenHandCursor, "open": Qt.PointingHandCursor}.get(zone, Qt.ArrowCursor) if it.kind != "commute" else Qt.ArrowCursor)
            self.setToolTip(f"{it.title}\n{plan_grid.hhmm(it.start)} - {plan_grid.hhmm(it.end)}" + (f"\n{it.sub}" if it.sub else ""))
        else:
            self.setCursor(Qt.PointingHandCursor if any(r.contains(pos) for r, _ in self.pills) else Qt.ArrowCursor)
            self.setToolTip("")

    def _dragging(self, pos):
        d = self.drag
        if d["kind"] == "scale":
            d["moved"] = True
            d["px"] = self._scale_to(d["start"] + (pos.y() - d["press"].y()) * 0.5)
            return
        if not d["moved"] and (pos - d["press"]).manhattanLength() < 5:
            return
        d["moved"] = True
        lo, hi, hour_px, top = self._geometry()
        if d["kind"] == "create":
            m = self._snap(self._minutes_at(pos.y()))
            d["end"] = max(lo * 60, min(hi * 60, m))
            a, b = sorted((d["start"], d["end"]))
            x, w = self._col(self.days.index(d["day"]))
            d["ghost"] = QRectF(x + 2, top + (a - lo * 60) * hour_px / 60, w - 4, max(4, (b - a) * hour_px / 60))
            self.update()
            return
        it, r = d["item"], d["rect"]
        dm = (pos.y() - d["press"].y()) * 60.0 / hour_px
        if d["kind"] == "move":
            start = max(0, self._snap(it.start + dm))
            day = self._day_at(pos.x()) or d["day"]
            length = it.end - it.start
            x, w = self._col(self.days.index(day))
            d["target"] = (day, start, start + length)
            d["ghost"] = QRectF(x + 2, top + (start - lo * 60) * hour_px / 60, w - 4, r.height())
        elif d["kind"] == "resize":
            end = max(it.start + SNAP, self._snap(it.end + dm))
            d["target"] = (d["day"], it.start, end)
            d["ghost"] = QRectF(r.x(), r.y(), r.width(), max(10, (end - it.start) * hour_px / 60))
        else:
            start = min(it.end - SNAP, self._snap(it.start + dm))
            d["target"] = (d["day"], start, it.end)
            y = top + (start - lo * 60) * hour_px / 60
            d["ghost"] = QRectF(r.x(), y, r.width(), r.bottom() - y)
        self.update()

    def mouseReleaseEvent(self, e):
        d, self.drag = self.drag, None
        self.update()
        if e.button() != Qt.LeftButton or not d:
            return
        if d["kind"] == "scale":
            if d["moved"]:
                self.scaled.emit(d["px"])
            return
        if d["kind"] == "create":
            if d["moved"]:
                a, b = sorted((d["start"], d["end"]))
                if b - a >= SNAP:
                    self.created.emit(d["day"], a, b)
            return
        it = d["item"]
        ref = it.ref or it.open_ref
        if not d["moved"]:
            self.clicked.emit(it, d["day"])
            if ref:
                self.open_requested.emit(it.open_ref or ref)
            return
        day, start, end = d["target"]
        if d["kind"] == "move":
            self.edited.emit("move", ref, day, start)
        elif d["kind"] == "resize":
            self.edited.emit("resize", ref, day, end)
        else:
            self.edited.emit("resizetop", ref, day, start)

    def contextMenuEvent(self, e):
        hit = self._hit(e.pos())
        if not hit or hit[0].kind in ("commute", "personal", "suggestion"):
            return
        it, d = hit
        ref = it.open_ref or it.ref
        if not ref:
            return
        menu = QMenu(self)
        menu.addAction("Open", lambda: self.open_requested.emit(ref))
        if it.ref:
            menu.addAction("Delete…", lambda: self.delete_requested.emit(it.ref))
        menu.exec(e.globalPos())

    def _paint_ghost(self, p):
        d = self.drag
        if not d or not d.get("moved") or not d.get("ghost"):
            return
        accent = QColor(self.palette_colors["accent"])
        fill = QColor(accent.red(), accent.green(), accent.blue(), 70)
        p.setBrush(fill)
        p.setPen(QPen(accent, 2, Qt.DashLine))
        p.drawRoundedRect(d["ghost"], 6, 6)
        if d["kind"] == "create":
            a, b = sorted((d["start"], d["end"]))
            label = f"{plan_grid.hhmm(a)} - {plan_grid.hhmm(b)}"
        else:
            _day, a, b = d["target"]
            label = f"{plan_grid.hhmm(a)} - {plan_grid.hhmm(b)}"
        p.setPen(QColor(self.palette_colors["text"]))
        p.drawText(d["ghost"].adjusted(6, 3, -4, 0), Qt.AlignTop | Qt.AlignLeft, label)

    # ---- a block of the panel dropped on the grid
    def dragEnterEvent(self, e):
        if e.mimeData().hasFormat(MIME):
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        if not e.mimeData().hasFormat(MIME) or not self.data:
            return
        pos = e.position()
        day = self._day_at(pos.x())
        lo, hi, hour_px, top = self._geometry()
        if day is None or pos.y() < top:
            self.drag = None
            self.update()
            return
        m = max(lo * 60, self._snap(self._minutes_at(pos.y())))
        x, w = self._col(self.days.index(day))
        self.drag = {"kind": "drop", "moved": True, "target": (day, m, m + 60), "ghost": QRectF(x + 2, top + (m - lo * 60) * hour_px / 60, w - 4, hour_px)}
        e.acceptProposedAction()
        self.update()

    def dragLeaveEvent(self, e):
        self.drag = None
        self.update()

    def dropEvent(self, e):
        d, self.drag = self.drag, None
        self.update()
        if d and d["kind"] == "drop" and e.mimeData().hasFormat(MIME):
            day, m, _ = d["target"]
            self.dropped.emit(bytes(e.mimeData().data(MIME)).decode(), day, m)
            e.acceptProposedAction()


class TimerBar(QFrame):
    """While the study timer runs: what is being studied, the running time, and the buttons to stop (and log the time) or to throw it away."""
    changed = Signal()
    message = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 6, 12, 6)
        self.what = QLabel()
        self.clock = QLabel()
        self.clock.setStyleSheet("font-weight: 700; background: transparent;")
        stop, cancel = QPushButton("Stop and Log"), QPushButton("Cancel")
        stop.setObjectName("primary")
        stop.setToolTip("stops the timer and adds the time to the task")
        cancel.setToolTip("throws the timer away without logging anything")
        stop.clicked.connect(self._stop)
        cancel.clicked.connect(self._cancel)
        lay.addWidget(self.what, 1)
        lay.addWidget(self.clock)
        lay.addWidget(stop)
        lay.addWidget(cancel)
        self.timer = None
        self.tick = QTimer(self)
        self.tick.setInterval(1000)
        self.tick.timeout.connect(self._tick)
        self.hide()

    def refresh(self):
        timer = track_store.running_timer()
        if not timer:
            self.timer = None
            self.tick.stop()
            self.hide()
            return
        try:
            task = task_store.get_task(timer.task_id)
        except PlannerError:
            track_store.cancel_timer()
            self.hide()
            return
        self.timer = timer
        self.what.setText(f"<b>Studying {task.title}</b>")
        self.show()
        self._tick()
        self.tick.start()

    def _tick(self):
        if self.timer is None:
            return
        secs = max(0, int((datetime.now(timeutil.UTC) - self.timer.started).total_seconds()))
        self.clock.setText(f"{secs // 3600:d}:{secs % 3600 // 60:02d}:{secs % 60:02d}")

    def _stop(self):
        timer = self.timer
        try:
            task = task_store.get_task(timer.task_id)
        except PlannerError:
            task = None
        result, _ = service.stop_timer()
        if result.discarded:
            self.message.emit("Under half a minute: nothing was logged.")
        else:
            from planner import tracking
            self.message.emit(f"Logged {plan_grid.fmt_minutes(result.minutes)} on {task.title if task else 'the task'}." +
                              (f" The timer had run longer than {tracking.MAX_TIMER_HOURS} hours; the time was cut there." if result.capped else ""))
        self.refresh()
        self.changed.emit()

    def _cancel(self):
        service.cancel_timer()
        self.refresh()
        self.changed.emit()


class CalendarPage(QWidget):
    changed = Signal()
    course_requested = Signal(int)

    def __init__(self, colors):
        super().__init__()
        self.setObjectName("page")
        self.colors = colors
        self.page = "Calendar"
        self.view = "Week"
        self.anchor = date.today()
        self.month = (self.anchor.year, self.anchor.month)
        self.show_free = True
        self.dismissed = set()
        self._changed_soon = QTimer(self)
        self._changed_soon.setSingleShot(True)
        self._changed_soon.timeout.connect(lambda: (self.panel.refresh(), self.changed.emit()))
        self.suggestion = {}                                                     # {number: Chunk}: the study sessions Auto-Plan suggests and the student has not ticked yet (kept in settings.json until ticked, discarded or over)
        self._load_suggestions()
        root = QVBoxLayout(self)
        root.setContentsMargins(40, 76, 40, 12)
        root.setSpacing(8)
        top = QHBoxLayout()
        title = self.title = QLabel("Calendar")
        title.setObjectName("h1")
        top.addWidget(title)
        self.pages = Segmented([("Calendar", "Calendar"), ("Task List", "Task List")], self.page)
        self.pages.changed.connect(self._set_page)
        top.addWidget(self.pages)
        top.addStretch(1)
        self.term = QComboBox()
        self.term.setMinimumWidth(180)
        self.term.setProperty("tour", "term_box")
        self.term.setToolTip("the term the Calendar and the lists show")
        self.term.currentIndexChanged.connect(self._term_changed)
        top.addWidget(self.term)
        gear = QPushButton()
        gear.setIcon(icons.themed("Settings", 20))
        gear.setIconSize(QSize(20, 20))
        gear.setFixedSize(40, 40)
        gear.setCursor(Qt.PointingHandCursor)
        gear.setToolTip("the study planner's settings: time zone, wake and bed times, the smallest study block")
        gear.clicked.connect(self.planner_settings)
        self.gear = gear
        top.addWidget(gear)
        root.addLayout(top)
        self.timer_bar = TimerBar()
        self.timer_bar.changed.connect(self._timer_changed)
        self.timer_bar.message.connect(self.say)
        root.addWidget(self.timer_bar)
        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)
        # the calendar: the panel of blocks at the left, the grid at the right
        cal = QWidget()
        cl = QVBoxLayout(cal)
        cl.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        self.fold = QPushButton()                                          # a small arrow: folds and shows the panel of blocks
        self.fold.setFixedSize(34, 34)
        self.fold.setCursor(Qt.PointingHandCursor)
        self.fold.clicked.connect(self._fold)
        self.viewseg = Segmented([(v, v) for v in ("Day", "Week", "Month")], self.view)
        self.viewseg.changed.connect(self._set_view)
        prev, nxt, today = QPushButton("‹ Prev"), QPushButton("Next ›"), QPushButton("Today")
        prev.clicked.connect(lambda: self._step(-1))
        nxt.clicked.connect(lambda: self._step(1))
        today.clicked.connect(self._today)
        self.span = QLabel()
        self.span.setStyleSheet("font-size: 17px; font-weight: 700;")
        plan = QPushButton("Auto-Plan")
        plan.setObjectName("primary")
        plan.setProperty("tour", "autoplan")
        plan.setToolTip("suggests study sessions for the tasks that have a due date, spread evenly over the days; tick the ones you want on your calendar")
        plan.clicked.connect(self.auto_plan)
        sched = QPushButton("Edit Schedule")
        sched.setProperty("tour", "edit_schedule")
        sched.setToolTip("the weekly class times")
        sched.clicked.connect(self.edit_schedule)
        for w in (self.fold, self.viewseg, prev, today, nxt, self.span):
            bar.addWidget(w)
        bar.addStretch(1)
        self.clear_plan = QPushButton("Clear Auto-Plan")
        self.clear_plan.setToolTip("removes the study sessions that auto-plan made and that have not started")
        self.clear_plan.clicked.connect(self._clear_plan)
        for w in (sched, plan, self.clear_plan):
            bar.addWidget(w)
        cl.addLayout(bar)
        self.banner = QFrame()
        self.banner.setStyleSheet("QFrame { background: rgba(224,57,43,0.16); border: 1px solid #e0392b; border-radius: 8px; }")
        bl = QHBoxLayout(self.banner)
        bl.setContentsMargins(12, 8, 8, 8)
        self.banner_text = QLabel()
        self.banner_text.setWordWrap(True)
        self.banner_text.setStyleSheet("border: none; background: transparent;")
        never, close = QPushButton("Don't Show Again"), QPushButton("✕")
        never.setToolTip("turns this warning off; it can be turned on again in Settings > Study Planner")
        close.setToolTip("dismiss this warning")
        close.setFixedWidth(36)
        never.clicked.connect(self._banner_never)
        close.clicked.connect(self._banner_dismiss)
        bl.addWidget(self.banner_text, 1)
        bl.addWidget(never)
        bl.addWidget(close)
        self.banner.hide()
        cl.addWidget(self.banner)
        self.split = QSplitter(Qt.Horizontal)
        self.split.setChildrenCollapsible(False)
        self.panel = BlocksPanel()
        self.panel.changed.connect(self._blocks_changed)
        self.panel.course_requested.connect(self.course_requested.emit)
        self.panel.message.connect(self.say)
        self.panel.add_task.connect(lambda: self.add_task())
        self.split.addWidget(self.panel)
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        tools = QHBoxLayout()
        from qtui.widgets import Switch
        self.free_box = Switch("Show Free Time", True, self.colors)
        self.free_box.setToolTip("shades the time that is free for study and writes how long each stretch is")
        self.free_box.toggled.connect(self._set_free)
        tools.setContentsMargins(0, 0, 0, 0)
        tools.addWidget(self.free_box)
        tools.addStretch(1)
        rl.addLayout(tools)
        self.cstack = QStackedWidget()
        rl.addWidget(self.cstack, 1)
        self.grid = PlannerGrid()
        self.grid.open_requested.connect(self._open)
        self.grid.edited.connect(self._edited)
        self.grid.created.connect(self._created)
        self.grid.dropped.connect(self._dropped)
        self.grid.scaled.connect(self._zoom_to)
        self.grid.suggestion_ticked.connect(self._accept_one)
        self.grid.delete_requested.connect(self._delete)
        self.gscroll = QScrollArea()
        self.gscroll.setWidgetResizable(True)
        self.gscroll.setFrameShape(QFrame.NoFrame)
        self.gscroll.setWidget(self.grid)
        self.gscroll.verticalScrollBar().valueChanged.connect(self.grid.set_top_offset)            # the day header stays on top while the hours scroll
        self.cstack.addWidget(self.gscroll)
        self.mscroll = QScrollArea()
        self.mscroll.setWidgetResizable(True)
        self.mscroll.setFrameShape(QFrame.NoFrame)
        self.cstack.addWidget(self.mscroll)
        self.hint = QLabel("Drag a block from the left into the schedule, drag a session or an event to move it, drag its bottom edge to change its length, or drag over empty time to add one. Click one to open it.")
        self.hint.setObjectName("muted")
        self.hint.setWordWrap(True)
        rl.addWidget(self.hint)
        self.split.addWidget(right)
        self.split.setStretchFactor(0, 0)
        self.split.setStretchFactor(1, 1)
        self.split.splitterMoved.connect(self._panel_resized)
        cl.addWidget(self.split, 1)
        self.stack.addWidget(cal)
        self.tasks = TaskListPage()
        self.tasks.changed.connect(self._tasks_changed)
        self.stack.addWidget(self.tasks)
        # a short message at the foot of the page
        self.toast = QLabel(self)
        self.toast.setStyleSheet("background: rgba(30,32,38,0.95); color: #ffffff; border-radius: 8px; padding: 9px 16px;")
        self.toast.hide()
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self.toast.hide)
        self.reload_terms()
        self._panel_state()
        self.refresh()

    # ---------------------------------------------------------------- messages
    def say(self, text):
        if not text:
            return
        self.toast.setText(text)
        self.toast.adjustSize()
        self.toast.move(max(10, (self.width() - self.toast.width()) // 2), self.height() - self.toast.height() - 24)
        self.toast.show()
        self.toast.raise_()
        self._toast_timer.start(4500)

    # ---------------------------------------------------------------- terms, state
    def set_colors(self, colors):
        if colors == self.colors:                                     # the colors the page was drawn with (start-up): nothing to draw again
            return
        self.colors = colors
        self.free_box.colors = colors
        self.free_box.update()
        self.refresh()

    def reload_terms(self):
        terms = settings.list_terms()
        active = settings.get_active_term()
        self.term.blockSignals(True)
        self.term.clear()
        for t in terms:
            self.term.addItem(t["name"], t["id"])
        self.term.addItem("Add a Term…" if not terms else "Manage Terms…", 0)
        if active:
            self.term.setCurrentIndex(max(0, self.term.findData(active["id"])))
        self.term.blockSignals(False)

    def _term_changed(self, *_):
        tid = self.term.currentData()
        if tid == 0:
            self.reload_terms()
            self.manage_terms()
            return
        if tid is None:
            return
        self.anchor = A.switch_term(tid)
        self.month = (self.anchor.year, self.anchor.month)
        self.refresh()
        self.panel.refresh()

    def manage_terms(self, new=False):
        while True:
            dlg = PD.NewTermDialog(self.window()) if (new or not settings.list_terms()) else PD.TermsDialog(self.window())
            dlg.exec()
            if getattr(dlg, "anchor", None):
                self.anchor = dlg.anchor
                self.month = (self.anchor.year, self.anchor.month)
            if getattr(dlg, "new_requested", False):
                new = True
                continue
            break
        self.reload_terms()
        self.refresh()
        self.panel.refresh()
        self.changed.emit()

    def _set_page(self, key):
        self.page = key
        self.title.setText(key)
        self.refresh()

    def show_calendar_page(self, key):
        """Calendar or Task List (the tour shows either)."""
        for b in self.pages.group.buttons():
            b.setChecked(b.text() == key)
        self._set_page(key)

    def _set_view(self, key):
        self.view = key
        self.refresh()

    def _step(self, n):
        if self.view == "Month":
            y, m = self.month
            m += n
            y += (m - 1) // 12
            self.month = (y, (m - 1) % 12 + 1)
        else:
            self.anchor += timedelta(days=n * (7 if self.view == "Week" else 1))
        self.refresh()

    def _today(self):
        self.anchor = date.today()
        self.month = (self.anchor.year, self.anchor.month)
        self.refresh()

    def _set_free(self, on):
        self.show_free = on
        self.refresh()

    def _zoom_to(self, px):
        settings.set_calendar_hour_px(px)
        self.refresh()

    def planner_settings(self):
        """The gear: the study planner's settings (they were a section of Settings)."""
        from qtui.planner_settings import PlannerSettingsDialog
        PlannerSettingsDialog(self.colors, self.window()).exec()
        self.refresh()

    # ---------------------------------------------------------------- the left panel
    def _panel_state(self):
        opened = settings.get_calendar_panel_open()
        self.panel.setVisible(opened)
        self.fold.setToolTip("fold the left panel" if opened else "show the left panel")
        self.fold.setIcon(icons.themed("chev_left" if opened else "chev_right", 20))
        self.fold.setIconSize(QSize(20, 20))
        width = settings.get_calendar_panel_width()
        self.split.setSizes([width, 1000])

    def _fold(self):
        settings.set_calendar_panel_open(not settings.get_calendar_panel_open())
        self._panel_state()

    def _panel_resized(self, *_):
        if self.panel.isVisible():
            settings.set_calendar_panel_width(self.split.sizes()[0])

    def _blocks_changed(self):
        self.refresh()
        self.changed.emit()

    # ---------------------------------------------------------------- drawing
    def refresh(self):
        self.timer_bar.refresh()
        if self.page == "Task List":
            self.stack.setCurrentWidget(self.tasks)
            self.tasks.refresh()
            return
        self.stack.setCurrentIndex(0)
        today = date.today()
        try:
            service.split_around_personal()                                     # a meal in the middle of a study session splits it in two
        except Exception:
            pass
        try:
            report = service.cushion_report()
        except Exception:
            report = None
        self._prune_suggestions()
        self._banner(report)
        left = session_store.count_auto()
        self.clear_plan.setEnabled(bool(left))
        month = self.view == "Month"
        self.hint.setVisible(not month)
        self.free_box.setVisible(not month)
        self.clear_plan.setVisible(not month)
        self.panel.setVisible(settings.get_calendar_panel_open() and not month)
        if month:
            self._month(today)
            return
        first = gridview._week_start(self.anchor)
        days = [first + timedelta(days=i) for i in range(7)] if self.view == "Week" else [self.anchor]
        self.span.setText(_span_title(self.view, days))
        data = gridview.grid_data(days, today, report or service.cushion_report(), self.show_free, tuple(self.suggestion.items()))
        self.grid.set_data(days, today, data, self.colors)
        self.cstack.setCurrentWidget(self.gscroll)

    def _banner(self, report):
        if not report or not report.any_negative or not settings.get_fit_warning() or self.view == "Month":
            self.banner.hide()
            return
        short = {c.task_id for c in report.negative_items}
        if short <= self.dismissed:
            self.banner.hide()
            return
        self._short = short
        tasks = {t.id: t for t in task_store.list_tasks()}
        tz = planner_store.get_term().zone
        lines = []
        for c in report.negative_items[:4]:
            t = tasks.get(c.task_id)
            if t:
                lines.append(f"<b>{t.title}</b> ({self.tasks._fmt_due(t.due, tz)}): short by {plan_grid.fmt_minutes(-c.cushion_minutes)}")
        more = len(report.negative_items) - len(lines)
        self.banner_text.setText("<b>Some work does not fit before its deadline.</b> " + " · ".join(lines) + (f" · and {more} more" if more > 0 else "") + ". Free up time, lower an estimate or move a deadline.")
        self.banner.show()

    def _banner_dismiss(self):
        self.dismissed |= getattr(self, "_short", set())
        self.banner.hide()

    def _banner_never(self):
        settings.set_fit_warning(False)
        self.banner.hide()

    def _month(self, today):
        year, month = self.month
        self.span.setText(f"{MONTHS[month]} {year}")
        items = gridview._items_by_day(year, month)
        host = QWidget()
        host.setObjectName("page")
        g = QGridLayout(host)
        g.setSpacing(6)
        for i, name in enumerate(WEEKDAYS):
            lab = QLabel(name)
            lab.setAlignment(Qt.AlignCenter)
            lab.setObjectName("muted")
            g.addWidget(lab, 0, i)
        for r, week in enumerate(calendar.Calendar(firstweekday=6).monthdatescalendar(year, month), 1):
            for i, day in enumerate(week):
                cell = QFrame()
                cell.setObjectName("card")
                cell.setMinimumHeight(112)
                cell.setStyleSheet("QFrame#card { border: 2px solid #4c8dff; border-radius: 8px; }" if day == today and day.month == month else "")
                lay = QVBoxLayout(cell)
                lay.setContentsMargins(6, 4, 6, 4)
                lay.setSpacing(2)
                if day.month != month:
                    cell.setObjectName("")
                    cell.setStyleSheet("background: transparent;")
                    g.addWidget(cell, r, i)
                    continue
                num = QLabel(str(day.day))
                num.setStyleSheet("font-weight: 700; background: transparent;")
                lay.addWidget(num)
                rows = items.get(day.isoformat(), [])
                for label, color in rows[:3]:
                    chip = QLabel(label)
                    chip.setStyleSheet(f"background: {color}; color: #ffffff; border-radius: 4px; padding: 1px 6px; font-size: 11px;")
                    chip.setToolTip(label)
                    lay.addWidget(chip)
                if len(rows) > 3:
                    more = QLabel(f"+{len(rows) - 3} more")
                    more.setObjectName("muted")
                    lay.addWidget(more)
                lay.addStretch(1)
                g.addWidget(cell, r, i)
        self.mscroll.setWidget(host)
        self.cstack.setCurrentWidget(self.mscroll)

    # ---------------------------------------------------------------- what a click, a drag or a drop on the grid means
    def _done(self, dlg=None, text=""):
        """After a change: the message, the grid and the other pages draw again."""
        if getattr(dlg, "anchor", None):
            self.anchor = dlg.anchor
            self.month = (self.anchor.year, self.anchor.month)
        self.say(text or getattr(dlg, "message", ""))
        self.refresh()
        self.panel.refresh()
        self.changed.emit()

    def _open(self, what):
        try:
            if what.startswith("occ:"):
                _, owner, mid, day = what.split(":")
                if owner not in A.OWNER_WORD:
                    return
                dlg = PD.OccurrenceDialog(owner, int(mid), date.fromisoformat(day), self.window())
            else:
                kind, _, raw = what.partition(":")
                dlg = PD.SessionDialog(int(raw), self.window()) if kind == "session" else PD.EventDialog(int(raw), self.window())
        except (PlannerError, ValueError):
            self.say("That could not be opened.")
            return
        dlg.exec()
        if dlg.changed:
            self._done(dlg)

    def _delete(self, ref):
        try:
            if ref.startswith("occ:"):
                _, owner, mid, day = ref.split(":")
                if not PD.delete_choice(self.window(), owner, int(mid), date.fromisoformat(day)):
                    return
            else:
                kind, _, raw = ref.partition(":")
                if kind not in ("event", "session") or not PD.confirm_delete(self.window(), kind, int(raw)):
                    return
        except ValueError:
            self.say("That could not be deleted.")
            return
        self._done(None, "Deleted.")

    def _created(self, day, a, b):
        dlg = PD.CreateDialog(day, a, b, None, self.window())
        dlg.exec()
        if dlg.changed:
            self.anchor = day
            self._done(dlg)

    def _dropped(self, what, day, minutes):
        tz = planner_store.get_term().zone
        kind, _, raw = what.partition(":")
        try:
            ident = int(raw)
            if kind == "event":
                dlg = PD.CreateDialog(day, minutes, min(minutes + 60, 24 * 60), "Event", self.window())
            elif kind in ("course", "activity"):
                dlg = PD.MeetingDialog(kind, ident, day, minutes, self.window())
            elif kind == "task":
                start = A._local(tz, day, minutes)
                end = start + timedelta(minutes=A._drop_duration(ident))
                if PD.apply(self.window(), lambda force: service.add_session(ident, start, end, force=force), start, end, None, task_store.get_task(ident).personal):
                    self._done(None, "The study session was added.")
                return
            else:
                return
        except (ValueError, PlannerError) as e:
            self.say(str(e) or "That could not be added.")
            return
        dlg.exec()
        if dlg.changed:
            self._done(dlg)

    def _edited(self, action, ref, day, minutes):
        """A block dragged to another time or day (move), or its bottom edge (resize) or top edge (resizetop) dragged."""
        tz = planner_store.get_term().zone
        win = self.window()
        try:
            if ref.startswith("occ:"):                                             # a class or an activity: this day, or every week
                plan = A.occurrence_plan(action, ref, day, minutes)
                if isinstance(plan, dict):
                    if PD.change_choice(win, plan):
                        self._done(None, "The weekly time was changed.")
                elif plan:
                    self.say(plan)
                self.refresh()
                return
            kind, _, raw = ref.partition(":")
            item_id = int(raw)
            text = ""
            if kind == "session":
                cur = session_store.get_session(item_id)
                personal = task_store.get_task(cur.task_id).personal
                if action == "move":
                    new_start = A._local(tz, day, minutes)
                    new_end = new_start + (cur.end - cur.start)
                    ok = PD.apply(win, lambda force: service.move_session(item_id, new_start, force=force), new_start, new_end, item_id, personal)
                    text = "The study session was moved."
                elif action == "resizetop":
                    new_start = A._local(tz, day, minutes)
                    ok = PD.apply(win, lambda force: service.update_session(item_id, new_start, cur.end, force=force), new_start, cur.end, item_id, personal)
                    text = "The study session was changed."
                else:
                    new_end = A._local(tz, day, minutes)
                    ok = PD.apply(win, lambda force: service.resize_session(item_id, new_end=new_end, force=force), cur.start, new_end, item_id, personal)
                    text = "The study session was resized."
            else:
                ev = A._find_event(item_id)
                start, end = ev.start, ev.end
                if action == "move":
                    start = A._local(tz, day, minutes)
                    end = start + (ev.end - ev.start)
                    text = "The event was moved."
                elif action == "resizetop":
                    start = A._local(tz, day, minutes)
                    text = "The event was changed."
                else:
                    end = A._local(tz, day, minutes)
                    text = "The event was resized."
                commit_store.update_event(item_id, ev.title, start, end, ev.all_day, ev.location, ev.commute_before, ev.commute_after, ev.busy, ev.course_id)
                ok = True
            if ok:
                self._done(None, text)
            else:
                self.refresh()
        except PlannerError as e:
            self.say(str(e))
            self.refresh()
        except (ValueError, StopIteration, IndexError):
            self.say("That change could not be read.")
            self.refresh()

    # ---------------------------------------------------------------- buttons
    def add_task(self):
        if TaskDialog(None, None, False, self.window()).exec():
            self.refresh()
            self.changed.emit()

    def edit_schedule(self):
        dlg = PD.ScheduleDialog(self.window())
        dlg.exec()
        if dlg.changed:
            self._done(dlg)

    def auto_plan(self):
        earliest = None                                                          # looking at a later week or day: plan from the start of it, not from now
        shown = gridview._week_start(self.anchor) if self.view == "Week" else self.anchor
        if self.view != "Month" and shown > date.today():
            earliest = timeutil.day_bounds_utc(shown, planner_store.get_term().zone)[0]
        result = service.suggest_plan(earliest=earliest)                          # a suggestion: nothing is saved until the student ticks the box of a session
        placed, left = len(result.add), len(result.unplaced)
        self.suggestion = dict(enumerate(result.add))
        self._save_suggestions()
        extra = (f" {left} task{'s' if left != 1 else ''} do not fully fit." if left else "") + self._effort_note(result)
        if placed:
            shown = self._days_on_show()
            if not any(shown[0] <= timeutil.local_day(c.start, planner_store.get_term().zone) <= shown[-1] for c in result.add) and self.view != "Month":
                self.anchor = timeutil.local_day(result.add[0].start, planner_store.get_term().zone)       # none on show: go to the first suggested session
            self.say(f"Auto-Plan suggests {placed} study session{'s' if placed != 1 else ''} ({plan_grid.fmt_minutes(sum(c.minutes for c in result.add))}): tick the box of the ones you want on your calendar." + extra)
        else:
            self.say("Nothing to suggest: every task is already covered, or has no due date." + extra)
        self.refresh()

    def _days_on_show(self):
        first = gridview._week_start(self.anchor)
        return [first + timedelta(days=i) for i in range(7)] if self.view == "Week" else [self.anchor]

    def _load_suggestions(self):
        """The suggestions left from before (the app was closed): the ones that still make sense."""
        from planner.sessions import Chunk
        try:
            chunks = [Chunk(i["task"], timeutil.parse_utc(i["start"]), timeutil.parse_utc(i["end"])) for i in settings.get_suggestions()]
            self.suggestion = dict(enumerate(service.current_suggestions(chunks)))
        except Exception:
            self.suggestion = {}

    def _save_suggestions(self):
        settings.set_suggestions([{"task": c.task_id, "start": timeutil.utc_iso(c.start), "end": timeutil.utc_iso(c.end)} for _k, c in sorted(self.suggestion.items())])

    def _prune_suggestions(self, force=False):
        """A suggestion that is over, whose task is done or deleted, or that something now stands in the way of, goes quietly (the student is never made to decide)."""
        if not self.suggestion:
            return
        now = time.monotonic()
        if not force and now - getattr(self, "_pruned_at", 0.0) < 20:                  # the calendar draws very often: look again every 20 seconds
            return
        self._pruned_at = now
        keep = service.current_suggestions(list(self.suggestion.values()))
        if len(keep) != len(self.suggestion):
            self.suggestion = dict(enumerate(keep))
            self._save_suggestions()

    def _accept_one(self, number):
        chunk = self.suggestion.pop(number, None)
        if chunk is None:
            return
        service.accept_sessions([chunk])
        self._save_suggestions()
        self.refresh()
        self._changed_soon.start(1200)                                                   # the other pages hear of it a moment later, once, however many boxes were ticked

    def _effort_note(self, result):
        """" Quiz results gave AE 6451 more time and PHYS 6105 less." for the courses whose quizzes changed the time planned."""
        if not result.extra:
            return ""
        more, less = [], []
        tasks = {t.id: t for t in task_store.list_tasks()}
        courses = {c["id"]: c for c in crud.list_courses(section=None)}
        for task_id, minutes in result.extra:
            c = courses.get(getattr(tasks.get(task_id), "course_id", None))
            name = (crud.show_code(c["code"]) or c["name"]) if c else None
            if name and name not in more + less:
                (more if minutes > 0 else less).append(name)
        parts = [f"{', '.join(names)} {word}" for names, word in ((more, "more time"), (less, "less time")) if names]
        return " Quiz results gave " + " and ".join(parts) + "." if parts else ""

    def _clear_plan(self):
        n = session_store.count_auto()
        ask = QMessageBox.question(self.window(), "Clear Auto-Plan", f"Remove the {n} study session{'s' if n != 1 else ''} Auto-Plan made that {'have' if n != 1 else 'has'} not started? "
                                   "Sessions you placed or changed yourself stay. You can run Auto-Plan again at any time.")
        if ask == QMessageBox.Yes:
            removed, _ = service.clear_auto_plan()
            self._done(None, f"Removed {removed} auto-plan session{'s' if removed != 1 else ''}.")

    def _timer_changed(self):
        self.refresh()
        self.changed.emit()

    def _tasks_changed(self):
        self.timer_bar.refresh()
        self.changed.emit()
