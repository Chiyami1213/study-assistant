"""The icons on the buttons (as in the old interface): a button whose text is in ICONS gets the icon beside its text when it is shown, in the text color of the open appearance (white on a main button).
One filter on the application does it for every page and dialog, however often they are drawn again."""
from PySide6.QtCore import QEvent, QObject, QSize
from PySide6.QtWidgets import QMenu, QPushButton

from qtui import icons

ICONS = {
    "Merge Courses": "merge", "Add Course": "plus", "Add Files": "plus", "Add to Library": "plus", "Add a Term": "plus", "Add New Term": "plus", "Add New Task": "plus", "Add Link": "plus",
    "Update Files": "sync", "Update From Folder": "sync", "Read the Folder Again": "sync", "Sync Now": "sync", "Changed Only": "sync", "Replace Existing": "sync",
    "Set Up Tour": "Courses", "Show the Tutorial Again": "Courses", "Show the Tutorial": "Courses", "Start the Tour": "play", "Skip Tutorial": "close", "Close Tutorial": "close",
    "Add Syllabus": "upload", "Edit Syllabus": "edit", "Edit Outline": "edit", "Edit": "edit", "Build Sheet": "sigma", "Update Sheet": "sigma",
    "Auto Build": "sparkle", "Read the Pasted Outline": "sparkle", "Auto-Plan": "sparkle", "Prompt for AI": "sparkle",
    "Select All": "select_all", "Deselect All": "deselect", "Keep Existing": "lock", "Choose Folder": "folder", "Browse": "folder", "Add Folder": "folder",
    "Open Homework": "description", "Open Exam": "description", "Open Solution": "task_alt", "Show Solution": "fact_check", "Hide Solution": "fact_check",
    "Show Corrected Answer": "fact_check", "Hide Corrected Answer": "fact_check", "Tidy Up": "tidy", "Remove Files": "trash", "Open Course Page": "open_new", "Open on GitHub": "open_new",
    "Stop and Log": "stop", "Start Timer": "play", "Back to Usual": "undo", "View": "eye", "Resume": "play", "I Had It": "check", "Not Yet": "close", "Hint": "bulb", "Save For Later": "bookmark",
    "Back Up Now": "upload", "Export My Files": "upload", "Restore Missing Files": "undo", "Import": "download", "Clear All Library": "trash", "Delete": "trash",
    "Remove Planned Sessions": "event_busy", "Log Time": "clock", "Default Estimates": "timer", "Import From Syllabus": "upload", "Import From Calendar": "Calendar", "Read the Calendar": "download",
    "Open Quiz": "Quiz", "All Courses": "Courses",
}
MENU = {"Edit Task": "edit", "Edit Course": "edit", "Edit Details": "edit", "Rename": "edit", "Start Timer": "play", "Log Time": "clock", "Remove Planned Sessions": "event_busy",
        "Delete Task": "trash", "Delete": "trash", "Remove from Library": "trash", "Default Estimates": "timer", "Import From Syllabus": "upload", "Import From Calendar": "Calendar",
        "Open": "open_new", "Move Up": "chev_up", "Move Down": "chev_down", "Add Files": "plus", "Update From Folder": "sync", "Remove Files": "trash", "Tidy Up": "tidy", "Prompt for AI": "sparkle"}
PLAIN = ("", "primary")                                  # the buttons with a look of their own (tabs, menu items, segments ...) keep theirs


class ButtonIcons(QObject):
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Show and isinstance(obj, QMenu):
            for action in obj.actions():                                     # a menu: no trailing dots, an icon where the old interface had one
                if action.isSeparator():
                    continue
                text = action.text()
                clean = text.rstrip("…").rstrip(".").rstrip() if text.endswith(("…", "...")) else text
                if clean != text:
                    action.setText(clean)
                name = MENU.get(clean)
                if name and (action.icon().isNull() or action.property("ico")):
                    action.setProperty("ico", True)
                    action.setIcon(icons.icon(name, icons.text_color(), 18))
        if event.type() == QEvent.Show and isinstance(obj, QPushButton) and obj.objectName() in PLAIN:
            name = ICONS.get(obj.text().replace("…", "").replace("...", "").strip())
            if name and (obj.icon().isNull() or obj.property("ico")):              # not an icon of the page's own; drawn again in the color of the open appearance
                obj.setProperty("ico", True)
                obj.setIcon(icons.icon(name, "#ffffff" if obj.objectName() == "primary" else icons.text_color(), 18))
                obj.setIconSize(QSize(18, 18))
        if event.type() in (QEvent.Show, QEvent.FontChange, QEvent.StyleChange) and isinstance(obj, QPushButton):
            fit_text(obj)
        return False


FREE = 16777215                                          # QWIDGETSIZE_MAX


def fit_text(button):
    """THE RULE FOR EVERY BUTTON: its text is never cut. A button with text whose fixed or maximum width is narrower than its text, icon and padding need (a width measured before the
    app's style or icon was on it, a larger font) is widened to what it needs. Only the items of the menu rail are cut on purpose (objectName "nav")."""
    if not button.text().strip() or button.objectName() == "nav" or button.maximumWidth() >= FREE:
        return
    need = button.sizeHint().width()
    if button.maximumWidth() < need:
        button.setMinimumWidth(max(button.minimumWidth(), need))
        button.setMaximumWidth(need)


def install(app):
    if getattr(app, "_button_icons", None) is not None:
        return
    app._button_icons = ButtonIcons(app)
    app.installEventFilter(app._button_icons)
