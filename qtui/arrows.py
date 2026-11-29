"""The small arrows of spin boxes, date and time boxes and drop-downs, drawn flat in the color of the text (a style sheet cannot draw them itself, and the system style draws them as raised buttons).
`files(colors)` writes the arrow pictures once for a color into the cache folder of the data folder and returns their paths (forward slashes, for `url(...)`)."""
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap, QPolygonF

from core.database import DATA_DIR

FOLDER = DATA_DIR / "ui_cache"


def _draw(path, color, up):
    pm = QPixmap(20, 20)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    pts = [QPointF(4, 13), QPointF(10, 6.5), QPointF(16, 13)] if up else [QPointF(4, 7), QPointF(10, 13.5), QPointF(16, 7)]
    p.drawPolygon(QPolygonF(pts))
    p.end()
    pm.save(str(path), "PNG")


def files(colors):
    """{'up': path, 'down': path} of the arrows in the text color of a palette; made when missing."""
    color = QColor(colors.get("text", "#e8e9ec")).name().lstrip("#")
    try:
        FOLDER.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None
    out = {}
    for name in ("up", "down"):
        path = FOLDER / f"arrow-{name}-{color}.png"
        if not path.exists():
            _draw(path, "#" + color, name == "up")
        out[name] = path.as_posix()
    return out
