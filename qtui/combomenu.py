"""Every drop-down box of the app opens the same list as the menus (Sort By, Group By ...): a rounded menu with a tick before the chosen item, no coloured bar and no background behind the choices.

A click on a combo box (or Alt+Down, F4, Space) shows a QMenu of its items under the box instead of the toolkit's own list; choosing an item sets it and sends the same signals the list would have sent
(`currentIndexChanged`, `activated`). One filter on the application does it for every box, so a new combo box needs nothing. A box you can type in (the time zone) keeps its own list."""
from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTimer
from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import QComboBox, QMenu

_OPEN_KEYS = (Qt.Key_F4, Qt.Key_Space)


def build_menu(combo):
    """The items of `combo` as a menu (None when there is nothing to choose from)."""
    if combo.count() == 0 or not combo.isEnabled():
        return None
    menu = QMenu(combo)
    group = QActionGroup(menu)
    group.setExclusive(True)
    for i in range(combo.count()):
        action = menu.addAction(combo.itemText(i))
        action.setCheckable(True)
        action.setActionGroup(group)
        action.setChecked(i == combo.currentIndex())
        action.setEnabled(bool(combo.model().flags(combo.model().index(i, 0, combo.rootModelIndex())) & Qt.ItemIsEnabled))
        icon = combo.itemIcon(i)
        if not icon.isNull():
            action.setIcon(icon)
        action.setData(i)
    menu.setMinimumWidth(combo.width())
    return menu


def choose(combo, action):
    """The student picked `action` of the menu: set it and send the signals the toolkit's own list would have sent."""
    if action is None or action.data() is None:
        return
    i = int(action.data())
    if i != combo.currentIndex():
        combo.setCurrentIndex(i)
    combo.activated.emit(i)


def show_menu(combo):
    """The menu under the box; waits for a choice."""
    menu = build_menu(combo)
    if menu is not None:
        choose(combo, menu.exec(combo.mapToGlobal(QPoint(0, combo.height() + 2))))
    return menu


FREE = 16777215                                           # QWIDGETSIZE_MAX
ARROW = 52                                                # the padding and the arrow of a box, beside its text


def fit_text(combo):
    """THE RULE FOR EVERY DROP-DOWN BOX (as for a button, `qtui/buttonicons.fit_text`): the chosen text is never cut. A box with a fixed or maximum width narrower than its longest item needs is widened to
    it. A box meant to shrink (long titles: it has no maximum width) is left alone."""
    if combo.isEditable() or combo.count() == 0 or combo.maximumWidth() >= FREE:
        return
    fm = combo.fontMetrics()
    need = max(fm.horizontalAdvance(combo.itemText(i)) for i in range(combo.count())) + ARROW
    if combo.maximumWidth() < need:
        combo.setMinimumWidth(max(combo.minimumWidth(), need))
        combo.setMaximumWidth(need)


class ComboMenu(QObject):
    def eventFilter(self, obj, event):
        if isinstance(obj, QComboBox) and event.type() in (QEvent.Show, QEvent.FontChange, QEvent.StyleChange):
            fit_text(obj)
        if not isinstance(obj, QComboBox) or obj.isEditable() or not obj.isEnabled():
            return False
        kind = event.type()
        if kind == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            QTimer.singleShot(0, lambda: show_menu(obj))
            return True
        if kind == QEvent.KeyPress and (event.key() in _OPEN_KEYS or (event.key() == Qt.Key_Down and event.modifiers() & Qt.AltModifier)):
            QTimer.singleShot(0, lambda: show_menu(obj))
            return True
        return False


def install(app):
    if getattr(app, "_combo_menu", None) is not None:
        return
    app._combo_menu = ComboMenu(app)
    app.installEventFilter(app._combo_menu)
