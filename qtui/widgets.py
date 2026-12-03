"""Small widgets the pages share: a switch, a segmented choice, a theme card."""
from PySide6.QtCore import QDate, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF, QTextCharFormat
from PySide6.QtCore import QEvent
from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import QButtonGroup, QCalendarWidget, QCheckBox, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMenu, QPushButton, QSizePolicy, QToolButton, QVBoxLayout, QWidget


class Switch(QCheckBox):
    """An on / off switch with its label at the right."""

    def __init__(self, text="", checked=False, colors=None):
        super().__init__(text)
        self.setChecked(checked)
        self.colors = colors or {}
        self.setCursor(Qt.PointingHandCursor)

    def sizeHint(self):
        h = super().sizeHint()
        h.setWidth(h.width() + 36)
        h.setHeight(max(h.height(), 28))
        return h

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.isChecked()
        track = QColor(self.colors.get("primary", "#ff4b4b")) if on else QColor(self.colors.get("border", "#888888"))
        if not self.isEnabled():
            track.setAlpha(90)
        y = (self.height() - 18) / 2
        p.setPen(Qt.NoPen); p.setBrush(track)
        p.drawRoundedRect(QRectF(0, y, 34, 18), 9, 9)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(17 if on else 2, y + 2, 14, 14))
        p.setPen(QColor(self.colors.get("text", "#dddddd")))
        p.drawText(QRectF(44, 0, self.width() - 44, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self.text())
        p.end()


class Segmented(QWidget):
    """A row of buttons of which one is chosen: `changed(key)`."""
    changed = Signal(str)

    def __init__(self, options, current):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        lay.setSpacing(0)
        for n, (key, label) in enumerate(options):
            b = QPushButton(label)
            b.setObjectName("seg")                                   # the buttons join into one box with thin lines between them
            b.setProperty("pos", "first" if n == 0 else "last" if n == len(options) - 1 else "mid")
            b.setCheckable(True)
            b.setChecked(key == current)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.changed.emit(k))
            self.group.addButton(b)
            lay.addWidget(b)
        lay.addStretch(1)


class _OptionCard(QFrame):
    clicked = Signal(str)

    def __init__(self, key, label, icon_name, icon_color):
        super().__init__()
        from qtui import icons
        self.key = key
        self.setObjectName("optcard")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(130)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(10)
        pic = QLabel()
        pic.setPixmap(icons.icon(icon_name, icon_color, 28).pixmap(28, 28))
        pic.setAlignment(Qt.AlignCenter)
        text = QLabel(label)
        text.setAlignment(Qt.AlignCenter)
        text.setStyleSheet("font-size: 13px;")
        lay.addWidget(pic)
        lay.addWidget(text)

    def mousePressEvent(self, e):
        self.clicked.emit(self.key)


class OptionCards(QWidget):
    """Big choice cards in one row (an icon above its label), as the classic Appearance buttons: `changed(key)`. options = [(key, label, icon name)]."""
    changed = Signal(str)

    def __init__(self, options, current, icon_color="#fafafa"):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        self.cards = {}
        for key, label, icon_name in options:
            card = _OptionCard(key, label, icon_name, icon_color)
            card.setProperty("chosen", key == current)
            card.clicked.connect(self.changed.emit)
            self.cards[key] = card
            lay.addWidget(card, 1)


class FontCard(QFrame):
    """A card of the font styles: a sample in the font itself and its name; `clicked(key)`."""
    clicked = Signal(str)

    def __init__(self, key, name, family, chosen):
        super().__init__()
        self.key = key
        self.setObjectName("optcard")
        self.setProperty("chosen", chosen)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(120)
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(6)
        sample = QLabel("Aa  Study 0123")
        sample.setAlignment(Qt.AlignCenter)
        sample.setStyleSheet(f"font-family: '{family}'; font-size: 24px; font-weight: 600; background: transparent;")
        label = QLabel(name)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet(f"font-family: '{family}'; font-size: 13px; background: transparent;")
        lay.addWidget(sample)
        lay.addWidget(label)

    def mousePressEvent(self, e):
        self.clicked.emit(self.key)


class ThemeCard(QWidget):
    """A color theme as the classic page shows it: a strip of four colors with the name under it; the chosen one has a blue frame. A click chooses it."""
    clicked = Signal(str)

    def __init__(self, key, name, swatches, chosen):
        super().__init__()
        self.key = key
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        strip = QFrame()
        strip.setObjectName("themestrip")
        strip.setProperty("chosen", chosen)
        strip.setFixedHeight(64)
        row = QHBoxLayout(strip)
        row.setContentsMargins(3, 3, 3, 3)
        row.setSpacing(0)
        for i, color in enumerate(swatches):
            tile = QFrame()
            first, last = i == 0, i == len(swatches) - 1
            tile.setStyleSheet(f"background: {color}; border: none; border-top-left-radius: {8 if first else 0}px; border-bottom-left-radius: {8 if first else 0}px; "
                               f"border-top-right-radius: {8 if last else 0}px; border-bottom-right-radius: {8 if last else 0}px;")
            row.addWidget(tile, 1)
        lay.addWidget(strip)
        label = QLabel(name)
        label.setStyleSheet("font-weight: 700; background: transparent;")
        lay.addWidget(label)

    def mousePressEvent(self, e):
        self.clicked.emit(self.key)


class TopButton(QToolButton):
    """A round icon that floats at the bottom right of a scrolling page once the page is scrolled down; a click scrolls back to the top. `area` is the QScrollArea."""
    SIZE, MARGIN, SHOWN_AFTER = 44, 24, 160

    def __init__(self, area, colors):
        super().__init__(area)
        self.area = area
        self.setObjectName("totop")
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("back to top")
        self.set_colors(colors)
        self.clicked.connect(lambda: area.verticalScrollBar().setValue(0))
        area.verticalScrollBar().valueChanged.connect(self._sync)
        area.verticalScrollBar().rangeChanged.connect(lambda *_: self._sync())
        area.installEventFilter(self)
        self.hide()

    def set_colors(self, colors):
        from qtui import icons
        self.setIcon(icons.icon("up", colors["text"], 22))
        self.setStyleSheet(f"QToolButton#totop {{ background: {colors['card']}; border: 1px solid {colors['border']}; border-radius: {self.SIZE // 2}px; }}"
                           f"QToolButton#totop:hover {{ border-color: {colors['accent']}; }}")

    def _sync(self):
        self.setVisible(self.area.verticalScrollBar().value() > self.SHOWN_AFTER)
        self._place()

    def _place(self):
        bar = self.area.verticalScrollBar()
        right = self.area.width() - (bar.width() if bar.isVisible() else 0) - self.MARGIN
        self.move(right - self.SIZE, self.area.height() - self.SIZE - self.MARGIN)
        self.raise_()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Resize:
            self._place()
        return False


class WebTopButton(TopButton):
    """The same round button over a web view (the cards of a quiz scroll inside it): shown once the page is scrolled down, a click scrolls it back to the top."""

    def __init__(self, view, colors):
        QToolButton.__init__(self, view)
        self.area = view
        self.setObjectName("totop")
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("back to top")
        self.set_colors(colors)
        self.clicked.connect(lambda: view.page().runJavaScript("window.scrollTo({top: 0, behavior: 'smooth'});"))
        view.page().scrollPositionChanged.connect(lambda pos: self._sync(pos.y()))
        view.installEventFilter(self)
        self.hide()

    def _sync(self, y=0):
        self.setVisible(y > self.SHOWN_AFTER)
        self._place()

    def _place(self):
        self.move(self.area.width() - self.SIZE - self.MARGIN - 12, self.area.height() - self.SIZE - self.MARGIN)
        self.raise_()


class GradePie(QWidget):
    """A donut of what each part of the grade is worth (the syllabus weights), one chart color for each part (`colors['s1'..'s8']`, then they repeat); the letter grade and the percent in its middle.
    `rows` = [{'item', 'percent'}]; a slice names itself in its tooltip."""
    SIZE = 180

    def __init__(self, rows, top, bottom, colors):
        super().__init__()
        self.rows, self.top, self.bottom, self.colors = rows, top, bottom, colors
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setMouseTracking(True)

    def slice_color(self, i):
        return QColor(self.colors.get(f"s{i % 8 + 1}", "#3987e5"))

    def _spans(self):
        total = sum(r["percent"] for r in self.rows) or 1
        start = 90.0                                                  # twelve o'clock, going clockwise
        for i, r in enumerate(self.rows):
            sweep = r["percent"] / total * 360.0
            yield i, start, sweep
            start -= sweep

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        box = QRectF(6, 6, self.SIZE - 12, self.SIZE - 12)
        ring = (self.SIZE - 12) / 2 - 54 / 84 * (self.SIZE - 12) / 2         # the donut is 30 of 84 thick, like the web chart
        for i, start, sweep in self._spans():
            path = QPainterPath()
            path.arcMoveTo(box, start)
            path.arcTo(box, start, -sweep)
            inner = box.adjusted(ring, ring, -ring, -ring)
            path.arcTo(inner, start - sweep, sweep)
            path.closeSubpath()
            p.setPen(QPen(QColor(self.colors["bg"]), 2.5))
            p.setBrush(self.slice_color(i))
            p.drawPath(path)
        p.setPen(QColor(self.colors["text"]))
        f = p.font()
        f.setPixelSize(26)
        f.setBold(True)
        p.setFont(f)
        p.drawText(QRectF(0, self.SIZE / 2 - 34, self.SIZE, 36), Qt.AlignCenter, self.top)
        f.setPixelSize(12)
        f.setBold(False)
        p.setFont(f)
        p.setOpacity(0.7)
        p.drawText(QRectF(0, self.SIZE / 2 + 2, self.SIZE, 20), Qt.AlignCenter, self.bottom)
        p.end()

    def event(self, e):
        from PySide6.QtWidgets import QToolTip
        if e.type() == QEvent.ToolTip:
            import math
            dx, dy = e.pos().x() - self.SIZE / 2, self.SIZE / 2 - e.pos().y()
            radius = math.hypot(dx, dy)
            if 50 <= radius <= self.SIZE / 2:                           # on the ring, not in the hole or outside
                angle = math.degrees(math.atan2(dy, dx))
                for i, start, sweep in self._spans():
                    if (start - angle) % 360 <= sweep:
                        r = self.rows[i]
                        QToolTip.showText(e.globalPos(), f"{r['item'].lower()}: {r['percent']:g}% of the grade", self)
                        return True
            QToolTip.hideText()
            return True
        return super().event(e)


def page_colors():
    """The palette of the open appearance (what the window uses), for a page that draws with colors of its own."""
    from PySide6.QtGui import QGuiApplication
    from qtui import theme
    return theme.colors(system_dark=QGuiApplication.styleHints().colorScheme().name == "Dark")


class MenuChoice(QPushButton):
    """A button that shows `Prefix: choice` and opens a list of the choices (the chosen one ticked); the list does not repeat the prefix. `changed(key)`."""
    changed = Signal(object)

    def __init__(self, prefix, items, key=None):
        super().__init__()
        self.prefix = prefix
        self.setCursor(Qt.PointingHandCursor)
        self.menu_ = QMenu(self)
        self.setMenu(self.menu_)
        self.set_items(items, key)

    def set_items(self, items, key=None):
        """The choices ([(label, key)]) and the one shown; nobody is told."""
        self.items = list(items)
        self._key = key if key is not None else self.items[0][1]
        self.menu_.clear()
        group = QActionGroup(self.menu_)
        group.setExclusive(True)
        self.actions_ = {}
        for label, k in self.items:
            a = self.menu_.addAction(label)
            a.setCheckable(True)
            a.setActionGroup(group)
            a.triggered.connect(lambda _=False, k=k: self._pick(k))
            self.actions_[k] = a
        self.set_key(self._key)

    def key(self):
        return self._key

    def set_key(self, key):
        """Shows this choice without telling anyone (the page is being filled)."""
        if key not in self.actions_:
            key = self.items[0][1]
        self._key = key
        self.actions_[key].setChecked(True)
        self.setText(f"{self.prefix}:  {dict((k, l) for l, k in self.items)[key]}")

    def _pick(self, key):
        if key != self._key:
            self.set_key(key)
            self.changed.emit(key)


class StyledCalendar(QCalendarWidget):
    """The pop-up calendar of a date box: the month and year on top, one letter for each weekday, no grid, the chosen day in a filled circle, today in a ring, the days of the neighbouring months dim."""

    def __init__(self):
        super().__init__()
        self.setGridVisible(False)
        self.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        self.setHorizontalHeaderFormat(QCalendarWidget.SingleLetterDayNames)
        self.setFirstDayOfWeek(Qt.Sunday)
        self.setMinimumSize(340, 300)
        self.recolor()

    def recolor(self):
        c = page_colors()
        self.colors = c
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(c["text"]))
        fmt.setFontWeight(600)
        fmt.setBackground(QColor(c["bg"]))                              # the weekday letters sit on the page color, not in boxes
        for day in Qt.DayOfWeek:
            self.setWeekdayTextFormat(day, fmt)
        self.setHeaderTextFormat(fmt)
        self.setStyleSheet(f"QCalendarWidget QWidget {{ background: {c['bg']}; color: {c['text']}; }}"
                           f"QCalendarWidget QToolButton {{ background: transparent; color: {c['text']}; font-weight: 700; font-size: 16px; border: none; padding: 4px 8px; }}"
                           f"QCalendarWidget QToolButton:hover {{ color: {c['accent']}; }}"
                           "QCalendarWidget QToolButton::menu-indicator { image: none; }"
                           f"QCalendarWidget QTableView QHeaderView::section, QCalendarWidget QHeaderView::section {{ background: transparent; border: none; padding: 0; color: {c['text']}; font-weight: 600; }}"
                           f"QCalendarWidget QAbstractItemView {{ background: {c['bg']}; selection-background-color: transparent; selection-color: {c['text']}; outline: 0; }}")

    def paintCell(self, painter, rect, date):
        c = self.colors
        outside = date.month() != self.monthShown() or date.year() != self.yearShown()
        selected = date == self.selectedDate()
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        d = min(rect.width(), rect.height()) - 6
        box = QRectF(rect.center().x() - d / 2, rect.center().y() - d / 2, d, d)
        color = QColor(c["text"])
        if outside:
            color.setAlpha(90)
        if selected:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(c["primary"]))
            painter.drawEllipse(box)
            color = QColor("#ffffff")
        elif date == QDate.currentDate():
            painter.setPen(QPen(QColor(c["accent"]), 1.6))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(box)
        font = painter.font()
        font.setBold(selected or not outside)
        painter.setFont(font)
        painter.setPen(color)
        painter.drawText(QRectF(rect), Qt.AlignCenter, str(date.day()))
        painter.restore()


def pick_date(edit):
    """A date box whose pop-up is the styled calendar."""
    edit.setCalendarPopup(True)
    edit.setCalendarWidget(StyledCalendar())
    return edit


class ElidedLabel(QLabel):
    """A label of a fixed number of lines: a text that does not fit ends in "…" (the full text is the tooltip's job of the caller), so cards with long file names stay the same size.
    Lines break at spaces, and anywhere inside a word that is longer than a line (file names have none)."""

    def __init__(self, text="", lines=1, width=None, parent=None):
        super().__init__(parent)
        self._full, self._lines, self._wrap_width = text or "", max(1, lines), width
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)         # the width comes from the layout; the text never asks for more
        self.setMinimumWidth(10)
        self.setTextFormat(Qt.PlainText)
        self.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self._fit()

    def setText(self, text):
        self._full = text or ""
        self._fit()

    def fullText(self):
        return self._full

    def _fit(self):
        from PySide6.QtGui import QFontMetrics, QTextLayout, QTextOption
        fm = QFontMetrics(self.font())
        self.setFixedHeight(fm.lineSpacing() * self._lines + 2)
        width = self.width() - 2 if self.width() > 30 else (self._wrap_width or 120)
        text = " ".join(self._full.split())
        lay = QTextLayout(text, self.font())
        opt = QTextOption()
        opt.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        lay.setTextOption(opt)
        lay.beginLayout()
        spans = []
        while True:
            line = lay.createLine()
            if not line.isValid():
                break
            line.setLineWidth(max(10, width))
            spans.append((line.textStart(), line.textLength()))
        lay.endLayout()
        if len(spans) <= self._lines:
            shown = "\n".join(text[s:s + n].rstrip() for s, n in spans)
        else:
            head = [text[s:s + n].rstrip() for s, n in spans[:self._lines - 1]]
            start = spans[self._lines - 1][0]
            head.append(fm.elidedText(text[start:], Qt.ElideRight, max(10, width)))
            shown = "\n".join(head)
        QLabel.setText(self, shown)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if e.size().width() != e.oldSize().width():
            self._fit()



class DayTimeSlider(QWidget):
    """One day's wake up, start studying and bed times on a bar from 00:00 to 23:59: three round handles to drag (5 minutes at a time, wake up <= start studying < bed). A bed time after midnight
    (00:30 ...) is chosen by dragging the bed handle past the right end of the bar: its value is then 1440 + the minutes after midnight (up to 05:55, what planner.models.DayWindow allows).
    `ruler=True` draws only the hours above the sliders."""
    changed = Signal()
    STEP = 5
    LAST = 1439

    def __init__(self, colors=None, ruler=False, parent=None):
        super().__init__(parent)
        self.colors = colors or {}
        self.ruler = ruler
        self.v = [7 * 60 + 30, 9 * 60 + 30, 24 * 60 + 30]
        self.active = None
        self.dragging = None
        self.setMinimumWidth(220)
        self.setFixedHeight(22 if ruler else 36)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFocusPolicy(Qt.NoFocus if ruler else Qt.StrongFocus)
        self.setCursor(Qt.ArrowCursor if ruler else Qt.PointingHandCursor)

    # the values
    def times(self):
        """(wake, study, bed) in minutes from midnight; the bed time is 1440 and more after midnight."""
        return tuple(self.v)

    def set_times(self, wake, study, bed):
        self.v = [max(0, min(self.LAST, int(wake))), 0, 0]
        self.v[1] = max(self.v[0], min(self.LAST, int(study)))
        self.v[2] = max(self.v[1] + self.STEP, min(1440 + 355, int(bed)))
        self.update()
        self._describe()

    @staticmethod
    def text_of(minutes):
        from core import settings
        return settings.fmt_clock(minutes // 60 % 24, minutes % 60) + (" +1" if minutes >= 1440 else "")

    def summary(self):
        return " · ".join(self.text_of(m) for m in self.v)

    def _describe(self):
        if not self.ruler:
            self.setToolTip(f"wake up {self.text_of(self.v[0])}, start studying {self.text_of(self.v[1])}, bed {self.text_of(self.v[2])}: drag the circles; "
                            "drag the bed circle past the right end for a bed time after midnight".lower())

    # the drawing
    def _bar(self):
        return 14.0, float(self.width() - 22), self.height() / 2.0 + (4 if self.ruler else 0)

    def _x(self, minutes):
        left, right, _y = self._bar()
        return left + (right - left) * min(minutes, self.LAST) / self.LAST

    def paintEvent(self, e):
        from core import settings
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        left, right, y = self._bar()
        border = QColor(self.colors.get("border", "#888888"))
        text = QColor(self.colors.get("text", "#dddddd"))
        if self.ruler:
            f = p.font()
            f.setPixelSize(11)
            p.setFont(f)
            p.setPen(text)
            for m in (0, 360, 720, 1080, self.LAST):
                label = settings.fmt_clock(m // 60 % 24, m % 60) if m != self.LAST else settings.fmt_clock(23, 59)
                x = self._x(m)
                rect = QRectF(x - 40, 0, 80, 14)
                align = Qt.AlignHCenter
                if m == 0:
                    rect, align = QRectF(x - 14, 0, 80, 14), Qt.AlignLeft
                elif m == self.LAST:
                    rect, align = QRectF(x - 66, 0, 80, 14), Qt.AlignRight
                p.drawText(rect, int(align) | int(Qt.AlignVCenter), label)
            return
        p.setPen(Qt.NoPen)
        groove = QColor(border)
        groove.setAlpha(120)
        p.setBrush(groove)
        p.drawRoundedRect(QRectF(left, y - 2, right - left, 4), 2, 2)
        for h in (6, 12, 18):                                                     # faint ticks at 06:00, 12:00 and 18:00
            p.drawRect(QRectF(self._x(h * 60) - 0.5, y - 6, 1, 12))
        x0, x1, x2 = (self._x(m) for m in self.v)
        primary = QColor(self.colors.get("primary", "#4c8dff"))
        awake = QColor(primary)
        awake.setAlpha(70)
        p.setBrush(awake)
        p.drawRoundedRect(QRectF(x0, y - 3, max(2.0, x1 - x0), 6), 3, 3)           # awake, not studying yet
        p.setBrush(primary)
        p.drawRoundedRect(QRectF(x1, y - 3, max(2.0, x2 - x1), 6), 3, 3)           # study time
        if self.v[2] >= 1440:                                                      # a bed time after midnight: a tip at the end of the bar
            p.drawPolygon(QPolygonF([QPointF(right, y - 6), QPointF(right + 9, y), QPointF(right, y + 6)]))
        ring = QColor(self.colors.get("bg", "#0e1117"))
        for i, (m, c) in enumerate(zip(self.v, ("#f5a524", "#4c8dff", "#7c6aff"))):
            x = self._x(m)
            p.setPen(QPen(ring, 2))
            p.setBrush(QColor(c))
            r = 9 if self.active == i else 8
            p.drawEllipse(QPointF(x, y), r, r)
            if self.hasFocus() and self.active == i:
                p.setPen(QPen(text, 1.5))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(x, y), r + 3, r + 3)
        if self.dragging is not None:                                              # the time of the circle being dragged
            f = p.font()
            f.setPixelSize(11)
            f.setBold(True)
            p.setFont(f)
            m = self.v[self.dragging]
            label = self.text_of(m)
            w = p.fontMetrics().horizontalAdvance(label) + 12
            x = min(max(self._x(m), w / 2), self.width() - w / 2)
            box = QRectF(x - w / 2, 0, w, 15)
            p.setPen(Qt.NoPen)
            p.setBrush(text)
            p.drawRoundedRect(box, 5, 5)
            p.setPen(ring)
            p.drawText(box, Qt.AlignCenter, label)

    # the mouse and the keys
    def _nearest(self, x):
        best = min(range(3), key=lambda i: (abs(self._x(self.v[i]) - x), -i if x >= self._x(self.v[i]) else i))
        return best if abs(self._x(self.v[best]) - x) <= 16 else None

    def _minutes_at(self, x, which):
        left, right, _y = self._bar()
        if which == 2 and x > right + 6:                                           # past the end: after midnight, 5 minutes for every 3 pixels
            return 1440 + min(355, int(round((x - right - 6) / 3.0)) * self.STEP)
        m = int(round(((x - left) / (right - left)) * self.LAST / self.STEP)) * self.STEP
        return self.LAST if m > self.LAST - self.STEP else max(0, m)

    def _move(self, which, m):
        lo = 0 if which == 0 else self.v[which - 1] + (self.STEP if which == 2 else 0)
        hi = self.v[1] if which == 0 else (self.v[2] - self.STEP if which == 1 else 1440 + 355)
        m = max(lo, min(hi, m))
        if m != self.v[which]:
            self.v[which] = m
            self.update()
            self._describe()
            self.changed.emit()

    def mousePressEvent(self, e):
        if self.ruler or e.button() != Qt.LeftButton:
            return
        which = self._nearest(e.position().x())
        if which is not None:
            self.dragging = self.active = which
            self.setFocus()
            self.update()

    def mouseMoveEvent(self, e):
        if self.dragging is not None:
            self._move(self.dragging, self._minutes_at(e.position().x(), self.dragging))

    def mouseReleaseEvent(self, e):
        self.dragging = None
        self.update()

    def keyPressEvent(self, e):
        if self.active is None:
            self.active = 1
        step = 60 if e.modifiers() & Qt.ShiftModifier else self.STEP
        if e.key() in (Qt.Key_Left, Qt.Key_Down):
            self._move(self.active, self.v[self.active] - step)
        elif e.key() in (Qt.Key_Right, Qt.Key_Up):
            self._move(self.active, self.v[self.active] + step)
        else:
            super().keyPressEvent(e)

    def focusNextPrevChild(self, nxt):
        step = 1 if nxt else -1
        if self.hasFocus() and self.active is not None and 0 <= self.active + step <= 2:
            self.active += step
            self.update()
            return True
        return super().focusNextPrevChild(nxt)


class CheckList(QListWidget):
    """A scrolling list of tick boxes, one item per line: `add(text, data, checked, tip)`, `checked_data()`, `set_all(on)`, `set_checked(want)` (want(data) -> bool)."""

    def __init__(self, height=220):
        super().__init__()
        self.setObjectName("checklist")                                    # a box of its own with small rows and square ticks (theme.py)
        self.setMinimumHeight(height)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)            # a long name is cut with "..." (its tooltip has all of it)
        self.setTextElideMode(Qt.ElideRight)
        self.itemClicked.connect(self._toggle)

    def add(self, text, data, checked=False, tip=""):
        item = QListWidgetItem(text)
        item.setData(Qt.UserRole, data)
        item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
        item.setCheckState(Qt.Checked if checked else Qt.Unchecked)
        if tip:
            item.setToolTip(tip)
        self.addItem(item)

    def _toggle(self, item):                                               # a click anywhere on the line ticks it, not only on the box
        if self._last_state == item.checkState():
            item.setCheckState(Qt.Unchecked if item.checkState() == Qt.Checked else Qt.Checked)

    _last_state = None

    def mousePressEvent(self, e):
        item = self.itemAt(e.position().toPoint())
        self._last_state = item.checkState() if item is not None else None
        super().mousePressEvent(e)

    def items(self):
        return [self.item(i) for i in range(self.count())]

    def checked_data(self):
        return [it.data(Qt.UserRole) for it in self.items() if it.checkState() == Qt.Checked]

    def set_all(self, on):
        for it in self.items():
            it.setCheckState(Qt.Checked if on else Qt.Unchecked)

    def set_checked(self, want):
        for it in self.items():
            it.setCheckState(Qt.Checked if want(it.data(Qt.UserRole)) else Qt.Unchecked)


class HelpDot(QToolButton):
    """A small circled ? at the right of a heading: the explanation of that part of a page, shown when the mouse is on it or when it is clicked (all lower case, like every tooltip)."""

    def __init__(self, tip, colors=None):
        super().__init__()
        from PySide6.QtGui import QCursor
        from PySide6.QtWidgets import QToolTip
        colors = colors or {}
        self.setText("?")
        self.setToolTip(tip.lower())
        self.setCursor(Qt.WhatsThisCursor)
        self.setFixedSize(26, 26)
        color = colors.get("text", "#e8e9ec")
        self.setStyleSheet(f"QToolButton {{ border: 1.5px solid {color}; border-radius: 13px; background: transparent; color: {color}; font-weight: 700; font-size: 13px; padding: 0; }}"
                           f"QToolButton:hover {{ background: {colors.get('hover', '#2a2c33')}; }}")
        self.clicked.connect(lambda: QToolTip.showText(QCursor.pos(), self.toolTip(), self))


def with_help(widget, tip, colors=None):
    """`widget` (a heading) in a row with a HelpDot at the right end."""
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.addWidget(widget, 1)
    row.addWidget(HelpDot(tip, colors), 0, Qt.AlignVCenter)
    return row

