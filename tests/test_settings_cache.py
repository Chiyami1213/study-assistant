"""`settings._load` keeps the parsed file until it changes; every caller gets a copy of its own."""
import json

from core import settings


def test_a_caller_may_change_what_it_got_without_changing_the_settings():
    settings.set_color_theme("graphite")
    first = settings._load()
    first["color_theme"] = "changed in memory only"
    first.setdefault("nested", {})["x"] = 1
    again = settings._load()
    assert again["color_theme"] == "graphite" and "nested" not in again


def test_a_save_and_a_change_of_the_file_are_seen():
    settings.set_color_theme("graphite")
    assert settings._load()["color_theme"] == "graphite"
    settings.set_color_theme("blue" if "blue" in settings.COLOR_THEMES else next(k for k in settings.COLOR_THEMES if k != "graphite"))
    assert settings._load()["color_theme"] != "graphite"
    data = settings._load()
    data["color_theme"] = "graphite"
    settings.SETTINGS_FILE.write_text(json.dumps(data) + " ", encoding="utf-8")         # another program wrote the file (a different size)
    assert settings.get_color_theme() == "graphite"
