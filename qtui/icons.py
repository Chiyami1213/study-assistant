"""The menu icons, drawn with QPainter (no icon font or image files, so they look the same on Windows and on a Mac and take the color they are given)."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF


def _pen(color, w=1.8):
    pen = QPen(QColor(color), w)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def _home(p):
    p.drawPolyline(QPolygonF([QPointF(3, 12), QPointF(12, 4), QPointF(21, 12)]))
    p.drawPolyline(QPolygonF([QPointF(5.5, 10.5), QPointF(5.5, 20), QPointF(18.5, 20), QPointF(18.5, 10.5)]))
    p.drawRect(QRectF(10, 13.5, 4, 6.5))


def _calendar(p):
    p.drawRoundedRect(QRectF(3.5, 5, 17, 15.5), 2.5, 2.5)
    p.drawLine(QPointF(3.5, 10), QPointF(20.5, 10))
    p.drawLine(QPointF(8, 3), QPointF(8, 6.5))
    p.drawLine(QPointF(16, 3), QPointF(16, 6.5))
    for x in (8, 12, 16):
        p.drawPoint(QPointF(x, 14))
        p.drawPoint(QPointF(x, 17.2))


def _library(p):
    p.drawRoundedRect(QRectF(3.5, 4, 5, 16), 1, 1)
    p.drawRoundedRect(QRectF(9.5, 4, 5, 16), 1, 1)
    p.drawLine(QPointF(16, 6), QPointF(20.2, 5)); p.drawLine(QPointF(20.2, 5), QPointF(21.5, 17.5)); p.drawLine(QPointF(21.5, 17.5), QPointF(17.3, 19))
    p.drawLine(QPointF(16, 6), QPointF(17.3, 19))


def _reader(p):
    path = QPainterPath()
    path.moveTo(12, 6.5); path.cubicTo(9, 4.5, 5.5, 4.5, 3, 5.5); path.lineTo(3, 18.5); path.cubicTo(5.5, 17.5, 9, 17.5, 12, 19.5)
    path.cubicTo(15, 17.5, 18.5, 17.5, 21, 18.5); path.lineTo(21, 5.5); path.cubicTo(18.5, 4.5, 15, 4.5, 12, 6.5)
    p.drawPath(path)
    p.drawLine(QPointF(12, 6.5), QPointF(12, 19.5))


def _courses(p):                       # a graduation cap
    p.drawPolygon(QPolygonF([QPointF(12, 5), QPointF(22, 10), QPointF(12, 15), QPointF(2, 10)]))
    p.drawPolyline(QPolygonF([QPointF(6, 12.5), QPointF(6, 17), QPointF(12, 19.5), QPointF(18, 17), QPointF(18, 12.5)]))
    p.drawLine(QPointF(22, 10), QPointF(22, 16))


def _settings(p):                      # a gear
    p.drawEllipse(QPointF(12, 12), 3.2, 3.2)
    p.drawEllipse(QPointF(12, 12), 7, 7)
    import math
    for k in range(8):
        a = k * math.pi / 4
        p.drawLine(QPointF(12 + 7 * math.cos(a), 12 + 7 * math.sin(a)), QPointF(12 + 9.6 * math.cos(a), 12 + 9.6 * math.sin(a)))


def _rest(p):                          # a person sitting in rest
    p.drawEllipse(QPointF(12, 6), 2.2, 2.2)
    p.drawPolyline(QPolygonF([QPointF(12, 9), QPointF(12, 14)]))
    p.drawPolyline(QPolygonF([QPointF(6, 11), QPointF(12, 10), QPointF(18, 11)]))
    path = QPainterPath()
    path.moveTo(4, 19); path.cubicTo(8, 14, 16, 14, 20, 19); path.lineTo(4, 19)
    p.drawPath(path)


def _quiz(p):                          # a question mark in a circle
    p.drawEllipse(QPointF(12, 12), 8.5, 8.5)
    path = QPainterPath()
    path.moveTo(9.3, 9.6); path.cubicTo(9.5, 6.8, 14.8, 6.8, 14.8, 9.8); path.cubicTo(14.8, 11.8, 12, 11.6, 12, 14)
    p.drawPath(path)
    p.drawPoint(QPointF(12, 16.8))


def _course(p):                        # a book
    p.drawRoundedRect(QRectF(5, 3.5, 14, 17), 2, 2)
    p.drawLine(QPointF(8.5, 3.5), QPointF(8.5, 20.5))
    p.drawLine(QPointF(11.5, 8), QPointF(16, 8))


def _sun(p):
    import math
    p.drawEllipse(QPointF(12, 12), 4, 4)
    for k in range(8):
        a = k * math.pi / 4
        p.drawLine(QPointF(12 + 6.8 * math.cos(a), 12 + 6.8 * math.sin(a)), QPointF(12 + 9.2 * math.cos(a), 12 + 9.2 * math.sin(a)))


def _moon(p):
    path = QPainterPath()
    path.moveTo(19.5, 14.5)
    path.cubicTo(13, 16.5, 7.5, 11.5, 9.5, 4.5)
    path.cubicTo(4.5, 6, 3, 12.5, 6.5, 16.8)
    path.cubicTo(10, 21, 17, 20, 19.5, 14.5)
    p.drawPath(path)


def _monitor(p):
    p.drawRoundedRect(QRectF(3, 4.5, 18, 12), 1.8, 1.8)
    p.drawLine(QPointF(8.5, 20), QPointF(15.5, 20))
    p.drawLine(QPointF(12, 16.5), QPointF(12, 20))


def _check(p):
    p.drawPolyline(QPolygonF([QPointF(5, 12.5), QPointF(10, 17.5), QPointF(19, 7)]))


def _up(p):
    p.drawPolyline(QPolygonF([QPointF(6, 14), QPointF(12, 8), QPointF(18, 14)]))
    p.drawLine(QPointF(12, 8), QPointF(12, 18))


def _chev_right(p):
    p.drawPolyline(QPolygonF([QPointF(9, 6), QPointF(15, 12), QPointF(9, 18)]))


def _chev_down(p):
    p.drawPolyline(QPolygonF([QPointF(6, 9), QPointF(12, 15), QPointF(18, 9)]))


def _circle_glass(p, cx=10.5, cy=10.5, r=6.5):
    p.drawEllipse(QPointF(cx, cy), r, r)
    p.drawLine(QPointF(cx + r * 0.72, cy + r * 0.72), QPointF(20.5, 20.5))


def _search(p):
    _circle_glass(p)


def _zoom_in(p):
    _circle_glass(p)
    p.drawLine(QPointF(7.5, 10.5), QPointF(13.5, 10.5))
    p.drawLine(QPointF(10.5, 7.5), QPointF(10.5, 13.5))


def _zoom_out(p):
    _circle_glass(p)
    p.drawLine(QPointF(7.5, 10.5), QPointF(13.5, 10.5))


def _fit(p):                                                     # fit to width: two bars with an arrow between them
    p.drawLine(QPointF(4, 5), QPointF(4, 19))
    p.drawLine(QPointF(20, 5), QPointF(20, 19))
    p.drawLine(QPointF(7.5, 12), QPointF(16.5, 12))
    p.drawPolyline(QPolygonF([QPointF(10.5, 8.5), QPointF(7, 12), QPointF(10.5, 15.5)]))
    p.drawPolyline(QPolygonF([QPointF(13.5, 8.5), QPointF(17, 12), QPointF(13.5, 15.5)]))


def _chev_up(p):
    p.drawPolyline(QPolygonF([QPointF(6, 15), QPointF(12, 9), QPointF(18, 15)]))


def _page(p):                                                    # one page
    p.drawRoundedRect(QRectF(7, 3.5, 10, 17), 1.5, 1.5)


def _double(p):                                                  # two pages side by side
    p.drawRoundedRect(QRectF(3, 5, 8.5, 14), 1.2, 1.2)
    p.drawRoundedRect(QRectF(12.5, 5, 8.5, 14), 1.2, 1.2)


def _scroll(p):                                                  # pages one under the other
    p.drawRoundedRect(QRectF(4, 3.5, 16, 7.5), 1.5, 1.5)
    p.drawRoundedRect(QRectF(4, 13, 16, 7.5), 1.5, 1.5)


def _scroll2(p):                                                 # two columns
    p.drawRoundedRect(QRectF(4, 3.5, 7, 17), 1.5, 1.5)
    p.drawRoundedRect(QRectF(13, 3.5, 7, 17), 1.5, 1.5)


def _plus(p):
    p.drawLine(QPointF(12, 5), QPointF(12, 19))
    p.drawLine(QPointF(5, 12), QPointF(19, 12))


def _sync(p):
    p.drawArc(QRectF(4.5, 4.5, 15, 15), 40 * 16, 220 * 16)
    p.drawArc(QRectF(4.5, 4.5, 15, 15), 220 * 16, 220 * 16)
    p.drawPolyline(QPolygonF([QPointF(15.5, 3.5), QPointF(18.5, 7), QPointF(14.5, 8.5)]))
    p.drawPolyline(QPolygonF([QPointF(8.5, 20.5), QPointF(5.5, 17), QPointF(9.5, 15.5)]))


def _trash(p):
    p.drawLine(QPointF(4.5, 7), QPointF(19.5, 7))
    p.drawPolyline(QPolygonF([QPointF(9, 7), QPointF(9, 4.5), QPointF(15, 4.5), QPointF(15, 7)]))
    p.drawPolyline(QPolygonF([QPointF(6.5, 7), QPointF(7.5, 20), QPointF(16.5, 20), QPointF(17.5, 7)]))


def _sparkle(p):
    path = QPainterPath()
    path.moveTo(12, 3.5); path.cubicTo(12.8, 8.5, 15.5, 11.2, 20.5, 12); path.cubicTo(15.5, 12.8, 12.8, 15.5, 12, 20.5)
    path.cubicTo(11.2, 15.5, 8.5, 12.8, 3.5, 12); path.cubicTo(8.5, 11.2, 11.2, 8.5, 12, 3.5)
    p.drawPath(path)


def _tidy(p):                                                    # lines getting shorter: tidying up
    p.drawLine(QPointF(4, 6.5), QPointF(20, 6.5))
    p.drawLine(QPointF(4, 12), QPointF(15, 12))
    p.drawLine(QPointF(4, 17.5), QPointF(10, 17.5))


DRAWERS = {"search": _search, "zoom_in": _zoom_in, "zoom_out": _zoom_out, "fit": _fit, "chev_up": _chev_up, "page": _page, "double": _double, "scroll": _scroll, "scroll2": _scroll2,
           "plus": _plus, "sync": _sync, "trash": _trash, "sparkle": _sparkle, "tidy": _tidy, "chev_right": _chev_right, "chev_down": _chev_down, "up": _up, "check": _check, "sun": _sun, "moon": _moon, "monitor": _monitor, "Home": _home, "Calendar": _calendar, "Library": _library, "Note Reader": _reader, "Courses": _courses, "Settings": _settings, "Rest Now": _rest, "Quiz": _quiz, "course": _course}


def icon(name, color="#d5d7dd", size=24):
    """The icon `name` as a QIcon of `size` pixels (drawn at twice that for sharp edges on a high-density screen)."""
    scale = 2
    pm = QPixmap(size * scale, size * scale)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size * scale / 24, size * scale / 24)
    p.setPen(_pen(color))
    p.setBrush(Qt.NoBrush)
    DRAWERS.get(name, _course)(p)
    p.end()
    pm.setDevicePixelRatio(scale)
    return QIcon(pm)


def text_color():
    """The text color of the page for the open appearance (what the window uses), for icons on buttons and menus."""
    from PySide6.QtGui import QGuiApplication
    from qtui import theme
    return theme.colors(system_dark=QGuiApplication.styleHints().colorScheme().name == "Dark")["text"]


def themed(name, size=20):
    """An icon in the text color of the page."""
    return icon(name, text_color(), size)
