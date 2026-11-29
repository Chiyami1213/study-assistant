"""Small widgets the pages share: a switch, a segmented choice, a theme card."""
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QButtonGroup, QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QToolButton, QVBoxLayout, QWidget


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
