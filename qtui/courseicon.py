"""A course icon as a picture in one color (`library/courseicons.py` has the drawings): for the tile of a course, the menu, the banner."""
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from library import courseicons

_CACHE = {}


def pixmap(icon, size, color="#ffffff"):
    """The icon drawn `size` pixels wide (twice that for a sharp edge) in `color`; a book when the course has none."""
    key = (icon or "", size, color)
    if key in _CACHE:
        return _CACHE[key]
    text = courseicons.svg_text(icon) or courseicons.svg_text(None)
    scale = 2
    pm = QPixmap(size * scale, size * scale)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    QSvgRenderer(QByteArray(text.encode("utf-8"))).render(p)
    p.setCompositionMode(QPainter.CompositionMode_SourceIn)               # the drawing is black: it takes the color
    p.fillRect(pm.rect(), QColor(color))
    p.end()
    pm.setDevicePixelRatio(scale)
    _CACHE[key] = pm
    return pm


def icon(course_icon, size=22, color="#d5d7dd"):
    return QIcon(pixmap(course_icon, size, color))
