"""The exe bundles only the libraries `launcher._bundled_libraries` names (the program's own packages are read from the project folder), so every Qt module the program imports must be listed there."""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDERS = ("core", "library", "study", "planner", "datafiles", "desktop", "qtui")


def _qt_modules_used():
    used = set()
    for folder in FOLDERS:
        for path in (ROOT / folder).rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.ImportFrom) and node.module:
                    if node.module == "PySide6":
                        used.update(a.name for a in node.names)
                    elif node.module.startswith("PySide6."):
                        used.add(node.module.split(".")[1])
                elif isinstance(node, ast.Import):
                    used.update(a.name.split(".")[1] for a in node.names if a.name.startswith("PySide6."))
    return used


def test_every_qt_module_is_listed_for_the_build():
    text = (ROOT / "launcher.py").read_text(encoding="utf-8")
    listed = set(re.findall(r"\bQt\w+", text.split("def _bundled_libraries")[1].split("def find_project")[0]))
    used = {m for m in _qt_modules_used() if m.startswith("Qt")}
    assert used - listed == set(), f"the exe would not find: {sorted(used - listed)}"
