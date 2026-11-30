"""The icon of the app (a mortarboard on a dark rounded square with a red edge, the same picture the exe gets from `tools/build_exe.py`), drawn with QPainter so the window, the taskbar and the task switcher
show it without any image file."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF


def _pixmap(size):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    k = size / 256.0
    p.scale(k, k)
    p.setBrush(QColor(14, 17, 23))
    p.setPen(QPen(QColor(255, 75, 75), 8))
    p.drawRoundedRect(QRectF(12, 12, 232, 232), 48, 48)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255))
    p.drawPolygon(QPolygonF([QPointF(128, 60), QPointF(222, 108), QPointF(128, 156), QPointF(34, 108)]))
    p.setBrush(QColor(220, 224, 232))
    p.drawPolygon(QPolygonF([QPointF(70, 136), QPointF(70, 176), QPointF(128, 200), QPointF(186, 176), QPointF(186, 136), QPointF(128, 162)]))
    p.end()
    return pm


def icon():
    """The app icon in the sizes a window, a taskbar and a task switcher ask for."""
    ic = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        ic.addPixmap(_pixmap(size))
    return ic


# a new name each time the taskbar keeps showing an old picture: Windows remembers the icon it first saw for an identity
APP_ID = "StudyAssistant.Desktop.Qt"


def set_app_id():
    """Windows: its own identity for the taskbar, so the icon of this app (not the one of python.exe) is shown and its windows group under it."""
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        pass
