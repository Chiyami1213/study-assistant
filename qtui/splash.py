"""The loading screen: the dark window with the outlined mortarboard, "Study Assistant", "Starting..." and a red bar from 0 to 100 % (the one the old interface had), shown while the program starts.

The bar fills evenly over `MIN_SPLASH` seconds at least (it is shown for a second even when the start is quick), never gets ahead of the start-up work (`stage`: 0 to 100, set by `qtui/main.py` after each
step) and reaches 100 % when the work is done. `progress` is the pure rule."""
import time

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QWidget

MIN_SPLASH = 1.0                  # seconds


def progress(elapsed, stage):
    """What the bar shows (0 to 100): the even fill of `MIN_SPLASH` seconds, held back by the start-up work done so far (`stage`, 0 to 100)."""
    even = 100.0 * max(0.0, elapsed) / MIN_SPLASH
    return max(0.0, min(100.0, even, float(stage)))


class Splash(QWidget):
    W, H = 460, 330

    def __init__(self):
        super().__init__(None, Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setFixedSize(self.W, self.H)
        self.started = time.monotonic()
        self.stage_value = 0.0
        self.shown_value = 0.0
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.center().x() - self.W // 2, screen.center().y() - self.H // 2)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#0e1117"))
        cx = self.W / 2
        p.save()                                                              # the logo: the outline of the app icon, 104 pixels
        p.translate(cx - 52, 36)
        p.scale(104 / 256.0, 104 / 256.0)
        p.setPen(QPen(QColor("#8b95a7"), 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(10, 10, 236, 236), 52, 52)
        cap = QPainterPath(QPointF(128, 62))
        for x, y in ((222, 108), (128, 154), (34, 108)):
            cap.lineTo(x, y)
        cap.closeSubpath()
        p.drawPath(cap)
        body = QPainterPath(QPointF(72, 136))
        for x, y in ((72, 176), (128, 202), (184, 176), (184, 136)):
            body.lineTo(x, y)
        p.drawPath(body)
        p.drawLine(QPointF(128, 154), QPointF(128, 202))
        p.drawLine(QPointF(222, 108), QPointF(222, 160))
        p.restore()
        title = QFont(self.font())
        title.setPixelSize(26)
        title.setWeight(QFont.DemiBold)
        p.setFont(title)
        p.setPen(QColor("#c9d1d9"))
        p.drawText(QRectF(0, 160, self.W, 36), Qt.AlignCenter, "Study Assistant")
        small = QFont(self.font())
        small.setPixelSize(15)
        p.setFont(small)
        p.setPen(QColor(201, 209, 217, 150))
        p.drawText(QRectF(0, 198, self.W, 22), Qt.AlignCenter, "Starting...")
        track = QRectF(cx - 140, 236, 280, 6)                                  # the bar: 280 by 6 pixels
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#262b36"))
        p.drawRoundedRect(track, 3, 3)
        p.setBrush(QColor("#ff4b4b"))
        p.drawRoundedRect(QRectF(track.x(), track.y(), track.width() * self.shown_value / 100.0, track.height()), 3, 3)
        small.setPixelSize(13)
        p.setFont(small)
        p.setPen(QColor(201, 209, 217, 180))
        p.drawText(QRectF(0, 250, self.W, 20), Qt.AlignCenter, f"{round(self.shown_value)}%")

    def _show_value(self):
        self.shown_value = progress(time.monotonic() - self.started, self.stage_value)
        self.repaint()
        QApplication.processEvents()

    def stage(self, value):
        """The start-up work is `value` percent done."""
        self.stage_value = max(self.stage_value, float(value))
        self._show_value()

    def finish(self):
        """The work is done: the bar runs on to 100 % (at least `MIN_SPLASH` seconds after the start). The caller shows the window and then closes the screen."""
        self.stage_value = 100.0
        while self.shown_value < 100.0:
            self._show_value()
            time.sleep(0.012)
        time.sleep(0.12)
