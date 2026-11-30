"""Smooth opening and closing of the parts of a page that fold (the groups of the Task List, the timeline of the Library, the lists of the Calendar panel, the sections of Settings ...).

`slide(body, show)` grows or shrinks the height of `body` with an ease-in-out curve instead of making it appear at once. It works on any widget, whatever it holds. The widget is only hidden when it is closed,
and is back to its natural size when it is open. `is_open(body)` says what the widget is meant to show (a closing one is still on the screen for a moment)."""
from PySide6.QtCore import QEasingCurve, QPropertyAnimation

DURATION = 190
FREE = 16777215                                  # QWIDGETSIZE_MAX: no limit


def is_open(body):
    return bool(getattr(body, "_sa_open", not body.isHidden()))


def _natural(body):
    lay = body.layout()
    width = body.width() if body.width() > 50 else (body.parentWidget().width() if body.parentWidget() else 400)
    if lay is not None and lay.hasHeightForWidth():
        return lay.totalHeightForWidth(width)
    return max(body.sizeHint().height(), lay.sizeHint().height() if lay is not None else 0)


def slide(body, show, animate=True, duration=DURATION):
    """Open (`show`) or close `body`. With `animate` False the change is at once (a page that is still being built)."""
    old = getattr(body, "_sa_anim", None)
    if old is not None:
        old.stop()
    body._sa_open = bool(show)
    parent = body.parentWidget()
    if not animate or parent is None or not parent.isVisible():
        body.setMaximumHeight(FREE)
        body.setVisible(bool(show))
        return
    if show:
        body.setMaximumHeight(0)
        body.setVisible(True)
        end = _natural(body)
        start = 0
    else:
        start, end = body.height(), 0
    anim = QPropertyAnimation(body, b"maximumHeight", body)
    anim.setDuration(duration)
    anim.setStartValue(start)
    anim.setEndValue(end)
    anim.setEasingCurve(QEasingCurve.InOutCubic)

    def done():
        body.setMaximumHeight(FREE)
        body.setVisible(bool(show))
        body._sa_anim = None
    anim.finished.connect(done)
    body._sa_anim = anim
    anim.start()
