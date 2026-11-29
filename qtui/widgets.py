"""Small widgets the pages share: a switch, a segmented choice, a theme card."""
from PySide6.QtCore import QDate, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QTextCharFormat
from PySide6.QtCore import QEvent
from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import QButtonGroup, QCalendarWidget, QCheckBox, QFrame, QHBoxLayout, QLabel, QMenu, QPushButton, QSizePolicy, QToolButton, QVBoxLayout, QWidget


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
