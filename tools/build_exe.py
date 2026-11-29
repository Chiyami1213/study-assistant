"""Build the desktop app:  python tools/build_exe.py   ->   dist/StudyAssistant/StudyAssistant.exe

The exe bundles Python and the libraries only (and Qt with its web engine, which is why it is large): the program's own folders (core, library, study, planner, datafiles, desktop, qtui) are read from the
project folder at run time, so code edits and saved data are shared.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))                    # version.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "StudyAssistant"
STDLIB = ["base64", "calendar", "colorsys", "csv", "datetime", "difflib", "hashlib", "html", "importlib", "io", "json",
          "math", "pathlib", "re", "shutil", "sqlite3", "subprocess", "tempfile", "textwrap", "urllib.parse",
          "urllib.request", "uuid", "warnings", "zipfile", "zoneinfo", "collections", "itertools", "functools",
          "dataclasses", "random", "statistics", "time", "string", "mimetypes", "unicodedata", "xml.etree.ElementTree",
          "bisect", "ctypes", "platform", "socket", "threading", "webbrowser", "zlib", "faulthandler", "queue", "ssl"]            # everything the program imports at run time (it is not bundled by analysis)
# Libraries the app does not use but that a build machine may have (PyMuPDF can list onnxruntime and opencv as optional extras): left out, they add some 250 MB.
EXCLUDE = ["cv2", "onnxruntime", "scipy", "matplotlib", "pandas", "PyQt5", "PyQt6", "qtpy", "numba", "llvmlite", "skimage", "pyqtgraph"]
LIBS = ["pymupdf", "fitz", "pypdf", "PIL", "pillow_heif"]      # not the app's own packages (core, library ...): the exe reads those from the project folder
# Qt modules the program does not use: they would add hundreds of megabytes (the Qt build of a developer machine has all of them).
EXCLUDE_QT = ["PySide6.Qt3DAnimation", "PySide6.Qt3DCore", "PySide6.Qt3DExtras", "PySide6.Qt3DInput", "PySide6.Qt3DLogic", "PySide6.Qt3DRender", "PySide6.QtCharts", "PySide6.QtDataVisualization",
              "PySide6.QtGraphs", "PySide6.QtGraphsWidgets", "PySide6.QtQuick3D", "PySide6.QtQuick3DRuntimeRender", "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets", "PySide6.QtBluetooth",
              "PySide6.QtNfc", "PySide6.QtPositioning", "PySide6.QtLocation", "PySide6.QtSensors", "PySide6.QtSerialPort", "PySide6.QtSerialBus", "PySide6.QtRemoteObjects", "PySide6.QtSql",
              "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtScxml", "PySide6.QtSpatialAudio", "PySide6.QtStateMachine", "PySide6.QtTextToSpeech", "PySide6.QtVirtualKeyboard",
              "PySide6.QtWebSockets", "PySide6.QtWebView", "PySide6.QtHttpServer", "PySide6.QtPdfQuick", "PySide6.QtQuick", "PySide6.QtQuickControls2", "PySide6.QtQuickWidgets", "PySide6.QtQml",
              "PySide6.QtShaderTools", "PySide6.QtWebEngineQuick", "PySide6.QtNetworkAuth", "PySide6.QtUiTools"]


def make_icon(path):
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 8, 248, 248), 48, fill=(14, 17, 23, 255), outline=(255, 75, 75, 255), width=8)
    d.polygon([(128, 60), (222, 108), (128, 156), (34, 108)], fill=(255, 255, 255, 255))      # mortarboard
    d.polygon([(70, 136), (70, 176), (128, 200), (186, 176), (186, 136), (128, 162)], fill=(220, 224, 232, 255))
    img.save(path, sizes=[(256, 256), (64, 64), (32, 32), (16, 16)])


def main():
    icon = ROOT / "build" / "app.ico"
    icon.parent.mkdir(exist_ok=True)
    make_icon(icon)
    import buildinfo
    version_file = buildinfo.write_version_file(ROOT / "build" / "version_info.txt", "Study Assistant", NAME)
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--windowed", "--noupx",
           "--name", NAME, "--icon", str(icon), "--version-file", str(version_file),
           "--collect-data", "tzdata", "--collect-all", "pymupdf", "--collect-all", "pillow_heif",
           "--collect-submodules", "pypdf", "--collect-submodules", "PIL"]
    for m in STDLIB + LIBS:
        cmd += ["--hidden-import", m]
    for m in EXCLUDE + EXCLUDE_QT:
        cmd += ["--exclude-module", m]
    cmd += ["--distpath", str(ROOT / "dist"), "--workpath", str(ROOT / "build"), "--specpath", str(ROOT / "build"), str(ROOT / "launcher.py")]
    subprocess.run(cmd, check=True, cwd=ROOT)
    out = ROOT / "dist" / NAME
    (out / "project_path.txt").unlink(missing_ok=True)      # never ship a path of the developer's own: the exe finds qtui in its parent folders
    print("Built:", out / f"{NAME}.exe")
    import build_installer                      # the installer that goes into the release zip (build_release.py)
    print("Built:", build_installer.build())


if __name__ == "__main__":
    main()
