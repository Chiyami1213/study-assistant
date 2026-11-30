"""Starts Study Assistant: `python run.py`."""
import sys


def startup():
    """What is done once when the app opens: the quiz records find their notes again, a safety copy of the database and settings (datafiles/backup.py) and the course photos get their file names."""
    from core import crud
    from datafiles import backup
    from library import photos
    for step in (crud.relink_quiz_attempts, backup.run, photos.organize_photos):
        try:
            step()
        except Exception:                                                # a failed housekeeping step must not stop the app
            pass


def run(argv=None):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import QApplication

    from core.database import DATA_DIR, init_db

    argv = list(sys.argv if argv is None else argv)
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)       # 125 % and 150 % scaling draw as they are (not rounded to 100 or 200 %), the same on every device
    from qtui import appicon
    appicon.set_app_id()                                               # before the first window: the taskbar groups the windows under the app's own icon
    app = QApplication(argv)
    app.setApplicationName("Study Assistant")
    app.setWindowIcon(appicon.icon())
    from PySide6.QtGui import QFontDatabase
    from pathlib import Path
    for pattern in ("Quicksand-*.ttf", "SourceSansPro-*.otf", "AtkinsonHyperlegible-*.ttf"):          # the text font of the interface (Quicksand) and the font of the old interface (Source Sans), both SIL Open Font License
        for f in sorted((Path(__file__).parent / "fonts").glob(pattern)):
            QFontDatabase.addApplicationFont(str(f))
    from qtui.splash import Splash
    splash = Splash()                                                   # the loading screen with its bar, while the program starts
    splash.show()
    splash.stage(5)
    init_db()
    splash.stage(20)
    from PySide6.QtWebEngineCore import QWebEngineProfile
    profile = QWebEngineProfile.defaultProfile()                       # what the web views keep lives with the user's other files, not in the user profile
    folder = DATA_DIR / "webview_qt"
    folder.mkdir(parents=True, exist_ok=True)
    profile.setPersistentStoragePath(str(folder))
    profile.setCachePath(str(folder / "cache"))
    from PySide6.QtWebEngineCore import QWebEngineSettings
    web = profile.settings()                                           # smooth, animated mouse-wheel scrolling like a browser has (off by default in Qt, which made the wheel move in steps), and the graphics card for animations and canvas
    web.setAttribute(QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, True)
    web.setAttribute(QWebEngineSettings.WebAttribute.Accelerated2dCanvasEnabled, True)
    web.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, True)
    splash.stage(40)
    startup()
    splash.stage(60)
    from qtui.window import MainWindow
    win = MainWindow()
    splash.stage(92)
    win.fit_to_screen()
    splash.finish()
    win.show()
    splash.close()                                                     # after the window is up: closing the last window earlier would end the program
    win.sync_calendars()
    return app.exec()


if __name__ == "__main__":
    sys.exit(run())
