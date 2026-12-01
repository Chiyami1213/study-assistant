"""Launcher of Study Assistant:

    python launcher.py            the same as python run.py
    StudyAssistant.exe            the same, packaged by tools/build_exe.py

The exe bundles Python and the libraries only (Qt with its web engine, pymupdf ...): the program's own folders (core, library, study, planner, datafiles, desktop, qtui) are read from the project folder,
so edits to the code and everything saved in the app are shared. A hard crash inside a library leaves no message, so Python writes where every thread was into <data folder>/logs/crash.log.
"""
import importlib
import os
import sys
import time
from pathlib import Path


def _bundled_libraries():
    """Never called: it only lets the build see which Qt modules the interface uses (qtui itself is read from the project folder, so the build cannot see its imports)."""
    from PySide6 import QtCore, QtGui, QtNetwork, QtPdf, QtPdfWidgets, QtSvg, QtWebChannel, QtWebEngineCore, QtWebEngineWidgets, QtWidgets  # noqa: F401


def find_project():
    """The folder that holds qtui: STUDY_ASSISTANT_HOME, project_path.txt next to the exe, or the exe's folder and its parents."""
    if os.environ.get("STUDY_ASSISTANT_HOME"):
        return Path(os.environ["STUDY_ASSISTANT_HOME"])
    here = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
    pointer = here / "project_path.txt"
    if pointer.exists():
        p = Path(pointer.read_text(encoding="utf-8").strip())
        if (p / "qtui" / "main.py").exists():
            return p
    for p in (here, *here.parents):
        if (p / "qtui" / "main.py").exists():
            return p
    raise SystemExit("Study Assistant: the project folder (with qtui) was not found. Set STUDY_ASSISTANT_HOME or write its path into project_path.txt next to the exe.")


_CRASH_FILE = None


def _crash_report():
    """With this, a hard crash (an access violation inside a library) is written, with the place of every thread, into <data folder>/logs/crash.log."""
    global _CRASH_FILE
    try:
        import faulthandler
        folder = importlib.import_module("core.database").DATA_DIR / "logs"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "crash.log"
        if path.exists() and path.stat().st_size > 1 << 20:
            path.write_text("", encoding="utf-8")
        _CRASH_FILE = open(path, "a", encoding="utf-8")
        _CRASH_FILE.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} started (pid {os.getpid()})\n")
        _CRASH_FILE.flush()
        faulthandler.enable(file=_CRASH_FILE, all_threads=True)
    except Exception:
        pass


def main():
    project = find_project()
    sys.path.insert(0, str(project))
    os.chdir(project)
    _crash_report()
    sys.exit(importlib.import_module("qtui.main").run())              # by name: PyInstaller must not bundle the program's own packages


if __name__ == "__main__":
    main()
