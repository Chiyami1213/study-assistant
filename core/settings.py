"""User preferences (appearance, color theme, eye rest, quizzes ...) persisted to settings.json in the data folder."""
import json
import marshal
import os
import shutil
import threading
import time
from datetime import datetime

from core.database import DATA_DIR

SETTINGS_FILE = DATA_DIR / "settings.json"
SETTINGS_BACKUP = DATA_DIR / "settings.json.bak"

THEMES = ("light", "dark", "device")

# The colors of the app's own UI (the page, cards, fields, lines) in Light and Dark
PALETTES = {
    "dark": "--bg:#0e1117;--bg2:#1b1c20;--input:#262730;--border:#2a2c33;--text:#e8e9ec;--hover:#23252c;"
            "--active:#252d42;--active-text:#fff;--card:#22242a;--accent:#4c8dff;--qcard:#141b2a;--qline:#2c3550;"
            "--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--s5:#9b6bdf;--s6:#d6458f;--s7:#3fb8c9;--s8:#8fa34a;",
    "light": "--bg:#ffffff;--bg2:#f4f5f7;--input:#eef0f4;--border:#d9dce3;--text:#2b2d33;--hover:#e9ecf1;"
             "--active:#dfe8fb;--active-text:#111;--card:#f5f6f8;--accent:#2f6fe0;--qcard:#f4f6fb;--qline:#d3d9e6;"
             "--s1:#2a78d6;--s2:#eb6834;--s3:#1baf7a;--s4:#eda100;--s5:#7a4fc4;--s6:#c2337a;--s7:#1f9db0;--s8:#6f8530;",
}

# Color themes: Graphite is the original look (dark surfaces in neutral grey, the blue accent). The others change the dark surfaces, the accent and the color of the primary buttons; in the light
# appearance the surfaces take a light tint of the theme (the page, the cards, the fields, the lines) and the accent changes, so a theme can be seen in Light too (it was only the accent, and
# choosing a theme looked like nothing happened). `COLOR_THEMES[key] = (name, dark surfaces, light variables, primary color)`.
_S = ("--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--s5:#9b6bdf;--s6:#d6458f;--s7:#3fb8c9;--s8:#8fa34a;")
COLOR_THEMES = {
    "graphite": ("Graphite", None, "", "#ff4b4b"),
    "ocean": ("Ocean", "--bg:#0a1624;--bg2:#112238;--input:#172e4a;--border:#1f3a5c;--text:#e6eef8;--hover:#15293f;--active:#1b3a63;--active-text:#fff;--card:#12253b;--accent:#38a6ff;--qcard:#0e2036;--qline:#26466e;",
              "--bg:#f3f8fe;--bg2:#e6f0fb;--input:#e1ecf9;--border:#c3d8ee;--hover:#dbe8f6;--card:#e8f1fb;--qcard:#e7f0fb;--qline:#bdd3ec;--accent:#1a7fd1;--active:#cfe3f8;", "#2f8cff"),
    "forest": ("Forest", "--bg:#0c1511;--bg2:#14241c;--input:#1b3126;--border:#243f31;--text:#e6f0ea;--hover:#172a21;--active:#1f4331;--active-text:#fff;--card:#13241b;--accent:#3ec28a;--qcard:#0f1d16;--qline:#2a4d3b;",
               "--bg:#f2f9f5;--bg2:#e3f1e9;--input:#ddeee4;--border:#bfdcca;--hover:#d8eadf;--card:#e6f3ec;--qcard:#e5f2eb;--qline:#b9d9c7;--accent:#1f9d6b;--active:#cdebdb;", "#2fae78"),
    "plum": ("Plum", "--bg:#130f1c;--bg2:#1e1730;--input:#271e3d;--border:#35294f;--text:#efe9f8;--hover:#231a38;--active:#3a2a63;--active-text:#fff;--card:#1d1530;--accent:#b07cff;--qcard:#181226;--qline:#3b2d5c;",
             "--bg:#f8f4fd;--bg2:#eee7f9;--input:#e9e0f7;--border:#d5c8ec;--hover:#e5daf5;--card:#efe8fa;--qcard:#eee7f9;--qline:#cfc0ea;--accent:#7d4fd6;--active:#e0d3f7;", "#9b5de5"),
    # Lemon: yellow buttons carry dark text (--on-primary), and in Light the yellow is a deeper gold (--primary) so that tabs and ticks written in it stay readable on the pale page
    "lemon": ("Lemon", "--bg:#16140a;--bg2:#221f10;--input:#2c2814;--border:#3d371b;--text:#f6f1dc;--hover:#29250f;--active:#4a4116;--active-text:#fff;--card:#201d0e;--accent:#f2c94c;--qcard:#1b1909;--qline:#4a4220;--on-primary:#1a1600;",
              "--bg:#fffdf2;--bg2:#fbf6dc;--input:#f8f1d0;--border:#eadfa8;--hover:#f5edc6;--card:#fcf7e1;--qcard:#fbf5dc;--qline:#e6d99c;--accent:#a07c00;--active:#f6e9a8;--primary:#c99a00;--on-primary:#1a1600;", "#f5c518"),
    "berries": ("Berries", "--bg:#1a0b10;--bg2:#281219;--input:#331822;--border:#4a2230;--text:#f9e8ee;--hover:#2f1520;--active:#5a1f35;--active-text:#fff;--card:#24101a;--accent:#ff5c8a;--qcard:#1f0d15;--qline:#552640;",
                "--bg:#fff5f7;--bg2:#fde7ec;--input:#fbe0e7;--border:#f1c3cf;--hover:#f9dbe3;--card:#fdebf0;--qcard:#fde9ee;--qline:#efbccb;--accent:#c2185b;--active:#f9d0dc;", "#e0245e"),
    "coffee": ("Coffee", "--bg:#14100c;--bg2:#211a14;--input:#2b221a;--border:#3d3024;--text:#f3ebe3;--hover:#261e17;--active:#4a3626;--active-text:#fff;--card:#1e1712;--accent:#d19a66;--qcard:#19130e;--qline:#4b3a2b;",
               "--bg:#fbf7f3;--bg2:#f3ebe2;--input:#efe5da;--border:#dccbb8;--hover:#ebdfd2;--card:#f5eee6;--qcard:#f4ece3;--qline:#d8c5b0;--accent:#8a5a33;--active:#ead9c6;", "#a0673a"),
    "carrot": ("Carrot", "--bg:#1f1005;--bg2:#331a08;--input:#42220a;--border:#6b3410;--text:#fff1e3;--hover:#3a1e09;--active:#8a4210;--active-text:#fff;--card:#2a1607;--accent:#ff9a3c;--qcard:#241306;--qline:#7a3d12;--on-primary:#1a0d00;",
               "--bg:#fff3e6;--bg2:#ffe4c7;--input:#ffdcb8;--border:#f5b27a;--hover:#ffd6ad;--card:#ffead2;--qcard:#ffe4c7;--qline:#f2a868;--accent:#c2570c;--active:#ffc48f;--primary:#d9640f;--on-primary:#ffffff;", "#ff7a00"),
    # High contrast: white text on near-black surfaces of one hue (black on white in Light), bright lines, and the buttons and accent in the complementary color
    "hc_teal": ("Teal and Coral", "--bg:#001414;--bg2:#002626;--input:#003333;--border:#14b8a6;--text:#ffffff;--hover:#003030;--active:#005c5c;--active-text:#fff;--card:#001f1f;--accent:#ff7f6b;--qcard:#001a1a;--qline:#0f9488;--on-primary:#000000;",
                "--bg:#ffffff;--bg2:#e9fbf9;--input:#dbf6f2;--border:#0b7a70;--text:#000000;--hover:#d2f3ee;--card:#f0fcfa;--qcard:#e9fbf9;--qline:#0b7a70;--accent:#b3261e;--active:#bfeee7;--active-text:#000;--primary:#c2341f;--on-primary:#ffffff;", "#ff6b57"),
    "hc_violet": ("Violet and Lime", "--bg:#0d0517;--bg2:#1c0a33;--input:#26104a;--border:#9b5cff;--text:#ffffff;--hover:#200d3d;--active:#45188a;--active-text:#fff;--card:#150829;--accent:#b6ff3b;--qcard:#110622;--qline:#7c3aed;--on-primary:#000000;",
                  "--bg:#ffffff;--bg2:#f6f0ff;--input:#ece0ff;--border:#5b21b6;--text:#000000;--hover:#e9dcff;--card:#faf6ff;--qcard:#f6f0ff;--qline:#5b21b6;--accent:#3f6212;--active:#dccbff;--active-text:#000;--primary:#4d7c0f;--on-primary:#ffffff;", "#a8ff2e"),
    # Color blind: one theme for each main type; besides the surfaces they change the colors that carry a meaning (--good, --mid, --warn, --bad, and --scale for the progress bars), so no two
    # of them are ones that type cannot tell apart (red against green, for the red-green types)
    "cvd_deutan": ("Blue and Orange (Deuteranopia)", "--bg:#000814;--bg2:#001233;--input:#001a4d;--border:#3a6ff0;--text:#ffffff;--hover:#00205c;--active:#003399;--active-text:#fff;--card:#000f2e;--accent:#ff9f1c;--qcard:#000a24;--qline:#2f5bd0;--on-primary:#000000;--scale:#b34700,#e08a00,#e8d44d,#a9cbe8,#3f8fe0;--good:#3f8fe0;--mid:#e8d44d;--warn:#e8d44d;--bad:#b34700;",
                "--bg:#ffffff;--bg2:#eef3ff;--input:#e3ebff;--border:#1f4fd1;--text:#000000;--hover:#dbe5ff;--card:#f3f6ff;--qcard:#eef3ff;--qline:#1f4fd1;--accent:#b34f00;--active:#c9d8ff;--active-text:#000;--primary:#b34f00;--on-primary:#ffffff;--scale:#b34700,#e08a00,#e8d44d,#a9cbe8,#3f8fe0;--good:#3f8fe0;--mid:#e8d44d;--warn:#e8d44d;--bad:#b34700;", "#ff8c1a"),
    "cvd_protan": ("Gold and Blue (Protanopia)", "--bg:#141000;--bg2:#2a2200;--input:#3a2f00;--border:#ffd000;--text:#ffffff;--hover:#302700;--active:#6b5600;--active-text:#fff;--card:#1f1900;--accent:#4d9fff;--qcard:#1a1500;--qline:#d9b000;--scale:#9a5200,#d49400,#e8d44d,#a9cbe8,#4ea1ff;--good:#4ea1ff;--mid:#e8d44d;--warn:#e8d44d;--bad:#9a5200;",
                "--bg:#ffffff;--bg2:#fffbe6;--input:#fff4c2;--border:#8a6d00;--text:#000000;--hover:#fff0b3;--card:#fffdf0;--qcard:#fffbe6;--qline:#8a6d00;--accent:#0047b3;--active:#ffe680;--active-text:#000;--primary:#0047b3;--on-primary:#ffffff;--scale:#9a5200,#d49400,#e8d44d,#a9cbe8,#4ea1ff;--good:#4ea1ff;--mid:#e8d44d;--warn:#e8d44d;--bad:#9a5200;", "#2f7bff"),
    "cvd_tritan": ("Red and Cyan (Tritanopia)", "--bg:#140000;--bg2:#2a0000;--input:#3a0505;--border:#ff3b3b;--text:#ffffff;--hover:#330808;--active:#800000;--active-text:#fff;--card:#1f0000;--accent:#00e5ff;--qcard:#1a0000;--qline:#d62828;--on-primary:#000000;--scale:#d62f22,#ec6b63,#f5a9bf,#9adde5,#008f9c;--good:#00a9b8;--mid:#f29bb7;--warn:#f29bb7;--bad:#d62f22;",
               "--bg:#ffffff;--bg2:#fff0f0;--input:#ffe3e3;--border:#c40000;--text:#000000;--hover:#ffdede;--card:#fff5f5;--qcard:#fff0f0;--qline:#c40000;--accent:#006b7a;--active:#ffc9c9;--active-text:#000;--primary:#00707f;--on-primary:#ffffff;--scale:#d62f22,#ec6b63,#f5a9bf,#9adde5,#008f9c;--good:#00a9b8;--mid:#f29bb7;--warn:#f29bb7;--bad:#d62f22;", "#00d8f0"),
    "cvd_weak": ("Purple and Yellow (Red-Green Weak)", "--bg:#0d0018;--bg2:#1a0033;--input:#24004a;--border:#8a3cff;--text:#ffffff;--hover:#2a0057;--active:#4b0099;--active-text:#fff;--card:#14002b;--accent:#ffd60a;--qcard:#12002a;--qline:#7a2ff0;--on-primary:#000000;--scale:#c0640a,#e39a3a,#e8d44d,#9cc8f0,#2a8ff0;--good:#2a8ff0;--mid:#e8d44d;--warn:#e8d44d;--bad:#c0640a;",
                  "--bg:#ffffff;--bg2:#f5eeff;--input:#ede0ff;--border:#6a1fd1;--text:#000000;--hover:#e8dbff;--card:#f8f3ff;--qcard:#f5eeff;--qline:#6a1fd1;--accent:#5b00c2;--active:#dcc7ff;--active-text:#000;--primary:#5b00c2;--on-primary:#ffd60a;--scale:#c0640a,#e39a3a,#e8d44d,#9cc8f0,#2a8ff0;--good:#2a8ff0;--mid:#e8d44d;--warn:#e8d44d;--bad:#c0640a;", "#ffd60a"),
    "cvd_mono": ("Black and White (Achromatopsia)", "--bg:#0a0a0a;--bg2:#161616;--input:#1f1f1f;--border:#6a6a6a;--text:#ffffff;--hover:#222222;--active:#3a3a3a;--active-text:#fff;--card:#141414;--accent:#ffffff;--qcard:#101010;--qline:#555555;--on-primary:#000000;--scale:#3a3a3a,#646464,#909090,#bebebe,#f0f0f0;--good:#f0f0f0;--mid:#9a9a9a;--warn:#9a9a9a;--bad:#4f4f4f;",
                 "--bg:#ffffff;--bg2:#f2f2f2;--input:#ebebeb;--border:#222222;--text:#000000;--hover:#e5e5e5;--card:#fafafa;--qcard:#f2f2f2;--qline:#444444;--accent:#000000;--active:#d9d9d9;--active-text:#000;--primary:#111111;--on-primary:#ffffff;--scale:#d0d0d0,#a4a4a4,#787878,#4a4a4a,#111111;--good:#111111;--mid:#6a6a6a;--warn:#6a6a6a;--bad:#b8b8b8;", "#f2f2f2"),
}

COLOR_THEMES = {k: (n, (d + _S) if d else None, light, primary) for k, (n, d, light, primary) in COLOR_THEMES.items()}          # every theme has the chart colors too

STATUS_DEFAULTS = {"good": "#2e9e5b", "mid": "#3b82f6", "warn": "#d9a400", "bad": "#d64545", "scale": "#e5484d,#f08a24,#e9b824,#9bc53d,#2e9e5b"}


def theme_colors(key, mode="dark"):
    """The variables of a theme in Light or Dark as a dict (without the leading --): the base palette with the theme's own values over it."""
    import re
    name, dark, light, primary = COLOR_THEMES.get(key) or COLOR_THEMES["graphite"]
    text = (dark or PALETTES["dark"]) if mode == "dark" else PALETTES["light"] + light
    colors = {k: v.strip() for k, v in re.findall(r"--([a-z0-9-]+):([^;]+);", text)}
    colors.setdefault("primary", primary)                               # a theme may give Light a primary of its own (Lemon)
    colors.setdefault("on-primary", "#ffffff")                          # the text on a primary button
    for k, v in STATUS_DEFAULTS.items():                                 # the colors that carry a meaning (done, passed, due soon, failed, the progress scale); the color blind themes give their own
        colors.setdefault(k, v)
    return colors


# Font styles: key -> (name shown in Settings, font family). The files are in qtui/fonts (SIL Open Font License); Quicksand is the default.
FONTS = {"quicksand": ("Quicksand", "Quicksand"), "source": ("Source Sans", "Source Sans Pro"), "atkinson": ("Atkinson Hyperlegible", "Atkinson Hyperlegible")}


def get_font():
    v = _load().get("font_style", "quicksand")
    return v if v in FONTS else "quicksand"


def set_font(key):
    data = _load()
    data["font_style"] = key if key in FONTS else "quicksand"
    _save(data)


def font_family():
    """The font family of the chosen font style."""
    return FONTS[get_font()][1]


# The clock: 24 hour (14:30, the default) or 12 hour (2:30 PM) in every place the app writes a time.
TIME_FORMATS = {"24h": "24 Hour", "12h": "12 Hour"}


def get_time_format():
    v = _load().get("time_format", "24h")
    return v if v in TIME_FORMATS else "24h"


def set_time_format(key):
    data = _load()
    data["time_format"] = key if key in TIME_FORMATS else "24h"
    _save(data)


def fmt_clock(hour, minute=0, hour12=None):
    """A time of day as the chosen clock writes it: 14:05, or 2:05 PM."""
    hour12 = get_time_format() == "12h" if hour12 is None else hour12
    hour %= 24
    if not hour12:
        return f"{hour:02d}:{minute:02d}"
    return f"{hour % 12 or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}"


def clock_text(text):
    """'14:05' (how times are stored) as the chosen clock writes it; anything else is returned as it is."""
    try:
        h, m = str(text).split(":")
        return fmt_clock(int(h), int(m))
    except (ValueError, TypeError):
        return text


def qt_time_format():
    """The display format of a Qt time box."""
    return "h:mm AP" if get_time_format() == "12h" else "HH:mm"


def get_personal_time():
    """The personal time of every day (shower, meals ...): [{"name", "start": "HH:MM", "minutes", "on"}]. Until the student has changed it, the four presets of planner.personal.DEFAULTS."""
    saved = _load().get("personal_time")
    if isinstance(saved, list):
        return [{"name": str(i.get("name", "")), "start": str(i.get("start", "12:00")), "minutes": int(i.get("minutes", 30)), "on": bool(i.get("on", True))} for i in saved if isinstance(i, dict)]
    from planner import personal
    return [dict(i) for i in personal.DEFAULTS]


def set_personal_time(items):
    data = _load()
    data["personal_time"] = [{"name": str(i["name"]).strip(), "start": str(i["start"]), "minutes": int(i["minutes"]), "on": bool(i.get("on", True))} for i in items]
    _save(data)


def get_class_commute():
    """Minutes of travel before and after every class: (before, after); 10 and 10 until changed."""
    v = _load().get("class_commute") or {}
    return int(v.get("before", 10)), int(v.get("after", 10))


def set_class_commute(before, after):
    data = _load()
    data["class_commute"] = {"before": max(0, min(240, int(before))), "after": max(0, min(240, int(after)))}
    _save(data)


def get_planner_spread():
    """Whether Auto-Plan shares a task's time over the days until its deadline (on by default) instead of using the first free days."""
    return bool((_load().get("planner_study") or {}).get("spread", True))


def set_planner_spread(on):
    data = _load()
    data["planner_study"] = {**(data.get("planner_study") or {}), "spread": bool(on)}
    _save(data)


def get_planner_block():
    """The length in minutes of a study block Auto-Plan aims for when it spreads a task over the days (120 until changed): few long blocks, not many short ones."""
    return max(30, min(480, int((_load().get("planner_study") or {}).get("block", 120))))


def set_planner_block(minutes):
    data = _load()
    data["planner_study"] = {**(data.get("planner_study") or {}), "block": max(30, min(480, int(minutes)))}
    _save(data)


def get_planner_auto_block():
    """Whether Auto-Plan chooses the length of the study blocks of each task itself (study/studyfocus.block_minutes; on until changed). Off: every task gets the preferred block."""
    return bool((_load().get("planner_study") or {}).get("auto_block", True))


def set_planner_auto_block(on):
    data = _load()
    data["planner_study"] = {**(data.get("planner_study") or {}), "auto_block": bool(on)}
    _save(data)


def get_suggestions():
    """The study sessions Auto-Plan suggested that the student has not ticked yet: [{"task": id, "start": iso, "end": iso}] (kept until they are ticked, thrown away or past)."""
    saved = _load().get("planner_suggestions")
    return [{"task": int(i["task"]), "start": str(i["start"]), "end": str(i["end"])} for i in saved if isinstance(i, dict) and {"task", "start", "end"} <= set(i)] if isinstance(saved, list) else []


def set_suggestions(items):
    data = _load()
    if items:
        data["planner_suggestions"] = [{"task": int(i["task"]), "start": str(i["start"]), "end": str(i["end"])} for i in items]
    else:
        data.pop("planner_suggestions", None)
    _save(data)


def get_planner_quiz_effort():
    """Whether Auto-Plan gives a course more time when its quizzes went badly and a little less when they went well (on by default)."""
    return bool((_load().get("planner_study") or {}).get("quiz_effort", True))


def set_planner_quiz_effort(on):
    data = _load()
    data["planner_study"] = {**(data.get("planner_study") or {}), "quiz_effort": bool(on)}
    _save(data)


def get_planner_study():
    """Which days the planner may place study on: {"weekends": True, "breaks": False} (weekends are planned as any day; a break is not unless this says so)."""
    v = _load().get("planner_study") or {}
    return {"weekends": bool(v.get("weekends", True)), "breaks": bool(v.get("breaks", False))}


def set_planner_study(**changes):
    data = _load()
    data["planner_study"] = {**(data.get("planner_study") or {}), **get_planner_study(), **{k: bool(v) for k, v in changes.items() if k in ("weekends", "breaks")}}
    _save(data)


def get_color_theme():
    v = _load().get("color_theme", "graphite")
    return v if v in COLOR_THEMES else "graphite"


def set_color_theme(key):
    data = _load()
    data["color_theme"] = key if key in COLOR_THEMES else "graphite"
    _save(data)


def _read(path):
    """The parsed file, None when it is missing or cannot be read (another copy of the app may be writing it at that moment: try again)."""
    for _ in range(4):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except Exception:
            time.sleep(0.05)
    return None


_CACHE = {}                                  # {"key": (file, modified, size), "bytes": the settings as marshal wrote them}


def _stamp():
    try:
        st = SETTINGS_FILE.stat()
        return (str(SETTINGS_FILE), st.st_mtime_ns, st.st_size)
    except OSError:
        return None


def _load():
    """All settings. A file that cannot be read falls back to the last good copy (settings.json.bak), never to an empty set that a save would
    then write over everything.
    The parsed file is kept until the file changes (a page asks for settings hundreds of times while it opens); every caller gets a copy of its own, which it may change."""
    stamp = _stamp()
    if stamp is not None and _CACHE.get("key") == stamp:
        return marshal.loads(_CACHE["bytes"])
    data = _read(SETTINGS_FILE)
    if data is None and SETTINGS_FILE.exists() and SETTINGS_FILE.stat().st_size > 2:
        data = _read(SETTINGS_BACKUP)
        stamp = None                                              # the copy of the last good file: read it again next time
    data = data if isinstance(data, dict) else {}
    if stamp is not None:
        _CACHE["key"], _CACHE["bytes"] = stamp, marshal.dumps(data)
    else:
        _CACHE.clear()
    return data


def _save(data):
    """Written to a temporary file and moved into place, so a reader never sees half a file; the previous good file is kept as .bak."""
    _CACHE.clear()
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = SETTINGS_FILE.with_name(f"settings.{os.getpid()}.{threading.get_ident()}.tmp")       # one per writer
    tmp.write_text(json.dumps(data), encoding="utf-8")
    try:
        if _read(SETTINGS_FILE) is not None:
            shutil.copyfile(SETTINGS_FILE, SETTINGS_BACKUP)
    except OSError:
        pass
    for attempt in range(8):                       # on Windows the move fails while another reader has the file open for a moment
        try:
            os.replace(tmp, SETTINGS_FILE)
            return
        except PermissionError:
            time.sleep(0.03 * (attempt + 1))
    SETTINGS_FILE.write_text(json.dumps(data), encoding="utf-8")
    tmp.unlink(missing_ok=True)


def get_appearance():
    v = _load().get("appearance", "device")
    return v if v in THEMES else "device"


def set_appearance(choice):
    data = _load()
    data["appearance"] = choice
    _save(data)


# Key bindings, one group per reader. A binding is a key such as "d", or a combination such as "ctrl+z"; "esc" is the Escape key.
DEFAULT_KEYS = {
    "reader": {"draw": "d", "pen": "p", "highlighter": "h", "eraser": "e", "undo": "ctrl+z", "leave": "esc"},     # homework and exam PDFs
    "notes": {"find": "ctrl+f", "leave_full": "esc"},                                                              # the Note Reader
    "app": {"menu": "m"},                                                                                          # hide or show the menu bar
}


FEED_KINDS = ("Canvas", "Brightspace", "Google Calendar", "Shovel", "Other")


def list_feeds():
    """The calendar feeds the student subscribed to: [{id, name, kind, url, tasks, events, last_sync, status, seen}]."""
    return [dict(f) for f in _load().get("calendar_feeds", []) if isinstance(f, dict) and f.get("id") and f.get("url")]


def add_feed(feed_id, name, kind, url, tasks=True, events=True):
    """Keep a feed (its address is private: it is only stored in the settings file of this computer). Returns the feed."""
    data = _load()
    feeds = [f for f in data.get("calendar_feeds", []) if f.get("id") != feed_id]
    feed = {"id": feed_id, "name": (name or kind).strip() or kind, "kind": kind if kind in FEED_KINDS else "Other", "url": url.strip(), "tasks": bool(tasks), "events": bool(events),
            "last_sync": None, "status": "", "seen": []}
    data["calendar_feeds"] = feeds + [feed]
    _save(data)
    return feed


def update_feed(feed_id, **fields):
    data = _load()
    for f in data.get("calendar_feeds", []):
        if f.get("id") == feed_id:
            f.update(fields)
    _save(data)


def mark_feed_seen(feed_id, keys):
    """Remember the items of a feed that were shown to the student (so a deleted one is not brought back by the next sync)."""
    data = _load()
    for f in data.get("calendar_feeds", []):
        if f.get("id") == feed_id:
            f["seen"] = sorted(set(f.get("seen") or []) | set(keys))[-5000:]
    _save(data)


def remove_feed(feed_id):
    """Forget a feed (what it brought in stays in the planner)."""
    data = _load()
    data["calendar_feeds"] = [f for f in data.get("calendar_feeds", []) if f.get("id") != feed_id]
    _save(data)


def get_auto_sync():
    """True (the usual): the saved feeds are read again when the app opens (at most every few hours)."""
    return bool(_load().get("calendar_auto_sync", True))


def set_auto_sync(on):
    data = _load()
    data["calendar_auto_sync"] = bool(on)
    _save(data)


def get_backups_dir():
    """The folder chosen for the safety copies, or "" for the usual one (<data folder>\\Backups); see database.backups_dir."""
    value = _load().get("backups_dir")
    return value.strip() if isinstance(value, str) else ""


def set_backups_dir(path):
    data = _load()
    if (path or "").strip():
        data["backups_dir"] = path.strip()
    else:
        data.pop("backups_dir", None)
    _save(data)


def get_tutorial():
    """The state of the getting-started tutorial: {"mode": "active" | "dismissed", "welcomed": bool}, or None before the app decided (see views/tutorial.py)."""
    state = _load().get("tutorial")
    return dict(state) if isinstance(state, dict) else None


def set_tutorial(**fields):
    """Change the tutorial state (mode, welcomed); the other fields stay."""
    data = _load()
    state = dict(data.get("tutorial") or {})
    state.update(fields)
    data["tutorial"] = state
    _save(data)


def get_fit_warning():
    """True (the usual) when the Calendar warns that work does not fit before its deadline; False after the student chose Don't Show Again."""
    return bool(_load().get("fit_warning", True))


def set_fit_warning(show):
    data = _load()
    data["fit_warning"] = bool(show)
    _save(data)




def get_keys():
    saved = _load().get("keys", {})
    return {g: {a: (saved.get(g, {}).get(a) or d) for a, d in acts.items()} for g, acts in DEFAULT_KEYS.items()}


def set_keys(group, **values):
    data = _load()
    keys = data.get("keys", {})
    keys[group] = {**get_keys()[group], **values}
    data["keys"] = keys
    _save(data)


def reset_keys(group):
    data = _load()
    data.setdefault("keys", {}).pop(group, None)
    _save(data)


def get_backup():
    """{dir: where the Library backup is kept, sources: [folders the original files are kept in], last: time of the last backup}"""
    return _load().get("backup", {})


def set_backup(**values):
    data = _load()
    data["backup"] = {**data.get("backup", {}), **values}
    _save(data)


def get_recent_courses():
    """When each course page was last opened: {course id (str): ISO time}."""
    return _load().get("recent_courses", {})


def touch_course(course_id):
    data = _load()
    recent = data.get("recent_courses", {})
    recent[str(course_id)] = datetime.now().isoformat(timespec="seconds")
    data["recent_courses"] = recent
    _save(data)


DEFAULT_EYE_REST = {"rest_seconds": 20, "sound": True, "max_skips": 3, "required_minutes": 5}


def get_eye_rest():
    """Eye rest reminders: seconds of rest each time, sound on/off, skips allowed in a row, length (minutes) of the required rest after that."""
    saved = _load().get("eye_rest", {})
    out = dict(DEFAULT_EYE_REST)
    for k, v in saved.items():
        if k in out and type(v) is type(out[k]):
            out[k] = v
    return out


def set_eye_rest(**values):
    data = _load()
    data["eye_rest"] = {**get_eye_rest(), **values}
    _save(data)


DEFAULT_QUIZ = {"speed_seconds": 5, "use_guide_time": False, "review_parts": ["concept", "speed"]}


def get_quiz():
    """Quiz settings: seconds a speed round gives for each question (the total of a round is that times its number of questions), whether a guide's own time limit is used instead, and
    `review_parts`: the quiz types that count for the exam review (a study guide is done once any of them is taken; conceptual questions and speed round by default)."""
    saved = _load().get("quiz", {})
    out = dict(DEFAULT_QUIZ)
    for k, v in saved.items():
        if k in out and type(v) is type(out[k]):
            out[k] = v
    out["speed_seconds"] = max(1, min(120, out["speed_seconds"]))
    out["review_parts"] = [p for p in out["review_parts"] if p in ("concept", "speed", "guided", "closed")] or list(DEFAULT_QUIZ["review_parts"])     # exam review: the quiz types that count
    return out


def set_quiz(**values):
    data = _load()
    data["quiz"] = {**get_quiz(), **values}
    data["quiz"]["review_parts"] = list(data["quiz"]["review_parts"])
    _save(data)


DEFAULT_HOME = {"midterm_days": 14, "final_days": 21}


def get_home():
    """Home settings: how many days before an exam its countdown tile starts to show. A midterm (or any exam that is not a final) counts from its own day; the finals count from the first final. 0 hides them."""
    saved = _load().get("home", {})
    out = dict(DEFAULT_HOME)
    for k, v in saved.items():
        if k in out and type(v) is int:
            out[k] = max(0, min(120, v))
    return out


def set_home(**values):
    data = _load()
    data["home"] = {**get_home(), **{k: v for k, v in values.items() if k in DEFAULT_HOME}}
    _save(data)


DEFAULT_SEMESTER = {"start": "2026-08-24", "end": "2026-12-08", "exam_end": "2026-12-18"}


# ---------- Terms: each has a name ("Fall 2026") and its dates; one of them is the active (current) term ----------
def guess_term_name(start):
    """A name for a term from its first day: August to December is Fall, January to May Spring, June and July Summer ("Fall 2026")."""
    from datetime import date as _date
    d = start if isinstance(start, _date) else _date.fromisoformat(start)
    season = "Fall" if d.month >= 8 else "Spring" if d.month <= 5 else "Summer"
    return f"{season} {d.year}"


def _terms_of(data):
    """(terms, active id) of a settings dict. An older settings file has one set of term dates (the key "semester"): that becomes the first term."""
    if isinstance(data.get("terms"), list):
        terms = [dict(t) for t in data["terms"]]
        active = data.get("active_term")
        return terms, (active if any(t["id"] == active for t in terms) else (terms[0]["id"] if terms else None))
    sem = data.get("semester")
    if sem:
        full = {**DEFAULT_SEMESTER, **sem}
        return [{"id": 1, "name": guess_term_name(full["start"]), "start": full["start"], "end": full["end"], "exam_end": full["exam_end"]}], 1
    return [], None


def _check_term(name, start, end, exam_end, terms, ignore_id=None):
    from datetime import date as _date
    if not (name or "").strip():
        raise ValueError("A term needs a name, such as Fall 2026.")
    try:
        s, e, x = _date.fromisoformat(start), _date.fromisoformat(end), _date.fromisoformat(exam_end)
    except (TypeError, ValueError):
        raise ValueError("The term dates are not valid dates.")
    if e < s:
        raise ValueError(f"The last day of classes ({end}) is before the first day ({start}).")
    if x < e:
        raise ValueError(f"The last day of exams ({exam_end}) is before the last day of classes ({end}).")
    if any(t["name"].strip().lower() == name.strip().lower() and t["id"] != ignore_id for t in terms):
        raise ValueError(f"There is already a term called {name.strip()}.")


def _save_terms(data, terms, active):
    data["terms"], data["active_term"] = terms, active
    current = next((t for t in terms if t["id"] == active), None)
    if current:
        data["semester"] = {"start": current["start"], "end": current["end"], "exam_end": current["exam_end"]}     # what older code reads
    _save(data)


def list_terms():
    """All terms, by start date: [{id, name, start, end, exam_end}] (ISO dates)."""
    return sorted(_terms_of(_load())[0], key=lambda t: (t["start"], t["id"]))


def get_active_term():
    """The active term as a dict, or None before any term was saved."""
    terms, active = _terms_of(_load())
    return next((t for t in terms if t["id"] == active), None)


def add_term(name, start, end, exam_end, make_active=False, awake=None):
    """Add a term (dates as ISO text; `awake`: {"wake": "07:00", "bed": "23:00"} to use while it is the active term). Returns its id. The first term is active."""
    data = _load()
    terms, active = _terms_of(data)
    _check_term(name, start, end, exam_end, terms)
    new_id = max([t["id"] for t in terms] + [0]) + 1
    entry = {"id": new_id, "name": name.strip(), "start": start, "end": end, "exam_end": exam_end}
    if awake and awake.get("wake") and awake.get("bed"):
        entry["awake"] = {"wake": awake["wake"], "bed": awake["bed"]}
    terms.append(entry)
    _save_terms(data, terms, new_id if make_active or active is None else active)
    return new_id


def update_term(term_id, name, start, end, exam_end):
    data = _load()
    terms, active = _terms_of(data)
    term = next((t for t in terms if t["id"] == term_id), None)
    if term is None:
        raise ValueError("That term does not exist.")
    _check_term(name, start, end, exam_end, terms, ignore_id=term_id)
    term.update(name=name.strip(), start=start, end=end, exam_end=exam_end)
    _save_terms(data, terms, active)


def set_active_term(term_id):
    data = _load()
    terms, _ = _terms_of(data)
    if not any(t["id"] == term_id for t in terms):
        raise ValueError("That term does not exist.")
    _save_terms(data, terms, term_id)


def delete_term(term_id):
    """Remove a term. The active term can not be removed: make another one active first."""
    data = _load()
    terms, active = _terms_of(data)
    if term_id == active:
        raise ValueError("The active term can not be deleted. Make another term active first.")
    if not any(t["id"] == term_id for t in terms):
        raise ValueError("That term does not exist.")
    _save_terms(data, [t for t in terms if t["id"] != term_id], active)


def semester_set():
    """True once a term was saved (Calendar > Manage Terms or Edit Schedule). A clean install has none, so Home shows no term countdown."""
    return bool(_terms_of(_load())[0])


def get_semester():
    """The active term's dates (ISO): classes start, classes end, end of the exam period (the calendar uses these defaults until a term is saved)."""
    term = get_active_term()
    return {k: (term or DEFAULT_SEMESTER)[k] for k in DEFAULT_SEMESTER}


def set_semester(start, end, exam_end):
    """Change the dates of the active term (the first term is made, named from its first day, when there is none)."""
    term = get_active_term()
    if term is None:
        add_term(guess_term_name(start), start, end, exam_end, make_active=True)
    else:
        update_term(term["id"], term["name"], start, end, exam_end)


# ---------- Blocks of the Calendar panel: which ones are hidden, and the names and colors given to them (a block is "course:7", "task:12" or "activity:3") ----------
def _block_prefs(data):
    prefs = data.get("calendar_blocks")
    return prefs if isinstance(prefs, dict) else {}


def get_hidden_blocks():
    return set(_block_prefs(_load()).get("hidden", []))


def set_block_hidden(ref, hidden=True):
    data = _load()
    prefs = _block_prefs(data)
    hidden_set = set(prefs.get("hidden", []))
    (hidden_set.add if hidden else hidden_set.discard)(ref)
    data["calendar_blocks"] = {**prefs, "hidden": sorted(hidden_set)}
    _save(data)


def get_block_names():
    """{ref: name} the Calendar shows instead of the real name (a course renamed only on the Calendar)."""
    return dict(_block_prefs(_load()).get("names", {}))


def set_block_name(ref, name):
    """Give a block another name on the Calendar; an empty name goes back to the real one."""
    data = _load()
    prefs = _block_prefs(data)
    names = dict(prefs.get("names", {}))
    if (name or "").strip():
        names[ref] = name.strip()
    else:
        names.pop(ref, None)
    data["calendar_blocks"] = {**prefs, "names": names}
    _save(data)


def forget_block(ref):
    """Drop everything saved for a block that was deleted (hidden, name, color, order)."""
    data = _load()
    prefs = _block_prefs(data)
    data["calendar_blocks"] = {"hidden": [r for r in prefs.get("hidden", []) if r != ref], "order": [r for r in prefs.get("order", []) if r != ref],
                               "names": {k: v for k, v in prefs.get("names", {}).items() if k != ref}, "colors": {k: v for k, v in prefs.get("colors", {}).items() if k != ref}}
    _save(data)


def get_block_order():
    """The refs of the Calendar panel's blocks in the order the user dragged them."""
    return list(_block_prefs(_load()).get("order", []))


def set_block_order(refs):
    """Save the order of one group of blocks (the refs in their new order). The other groups keep theirs: only the relative order inside a group matters."""
    data = _load()
    prefs = _block_prefs(data)
    refs = [r for r in dict.fromkeys(refs) if isinstance(r, str) and r]
    keep = [r for r in prefs.get("order", []) if r not in set(refs)]
    data["calendar_blocks"] = {**prefs, "order": keep + refs}
    _save(data)


def get_block_colors():
    return dict(_block_prefs(_load()).get("colors", {}))


def set_block_color(ref, color):
    data = _load()
    prefs = _block_prefs(data)
    colors = dict(prefs.get("colors", {}))
    if color:
        colors[ref] = color
    else:
        colors.pop(ref, None)
    data["calendar_blocks"] = {**prefs, "colors": colors}
    _save(data)


HOUR_PX_DEFAULT, HOUR_PX_RANGE = 56, (32, 140)
PANEL_WIDTH_DEFAULT, PANEL_WIDTH_RANGE = 260, (180, 520)


def get_calendar_hour_px():
    """How tall one hour is in the calendar grid (pixels); 0 or nothing saved = the usual height."""
    try:
        px = int(_load().get("calendar_hour_px") or HOUR_PX_DEFAULT)
    except (TypeError, ValueError):
        px = HOUR_PX_DEFAULT
    return max(HOUR_PX_RANGE[0], min(HOUR_PX_RANGE[1], px))


def set_calendar_hour_px(px):
    data = _load()
    px = int(px or 0)
    if px <= 0:
        data.pop("calendar_hour_px", None)
    else:
        data["calendar_hour_px"] = max(HOUR_PX_RANGE[0], min(HOUR_PX_RANGE[1], px))
    _save(data)


def get_calendar_panel_width():
    try:
        px = int(_load().get("calendar_panel_width") or PANEL_WIDTH_DEFAULT)
    except (TypeError, ValueError):
        px = PANEL_WIDTH_DEFAULT
    return max(PANEL_WIDTH_RANGE[0], min(PANEL_WIDTH_RANGE[1], px))


def set_calendar_panel_width(px):
    """The width of the left panel (pixels); 0 goes back to the usual width."""
    data = _load()
    px = int(px or 0)
    if px <= 0:
        data.pop("calendar_panel_width", None)
    else:
        data["calendar_panel_width"] = max(PANEL_WIDTH_RANGE[0], min(PANEL_WIDTH_RANGE[1], px))
    _save(data)


# ---------- Library: the folders the software reads files from (Update), and the files it has already imported from them ----------
def get_import_folder(course_id=None):
    """The folder to update the Library from: the one set for this course (when a course is given and has its own), else the general one. "" when none is set."""
    folders = _load().get("import_folders") or {}
    return (folders.get(str(course_id)) if course_id else None) or folders.get("all") or ""


def get_own_import_folder(course_id=None):
    """The folder set for exactly this course (or the general one when no course is given); "" when it has none."""
    return (_load().get("import_folders") or {}).get(str(course_id) if course_id else "all") or ""


def set_import_folder(path, course_id=None):
    data = _load()
    folders = dict(data.get("import_folders") or {})
    key = str(course_id) if course_id else "all"
    if (path or "").strip():
        folders[key] = path.strip()
    else:
        folders.pop(key, None)
    data["import_folders"] = folders
    _save(data)


def get_import_sources():
    """{path of a file read from a folder: {"size", "mtime", "book_id"}}: what an Update has imported already."""
    return dict(_load().get("import_sources") or {})


def remember_import_source(key, size, mtime, book_id):
    data = _load()
    sources = dict(data.get("import_sources") or {})
    sources[key] = {"size": size, "mtime": mtime, "book_id": book_id}
    data["import_sources"] = sources
    _save(data)


def get_calendar_panel_open():
    """Is the panel of blocks on the left of the Calendar shown (True) or folded away (False)?"""
    return bool(_load().get("calendar_panel_open", True))


def set_calendar_panel_open(is_open):
    data = _load()
    data["calendar_panel_open"] = bool(is_open)
    _save(data)


def get_outline_state(course_id, part=None):
    """How a course's outline was made: {source: "syllabus" | "titles" | "manual", sig: ...}; {} when it was never set."""
    return _load().get("outlines", {}).get(f"{course_id}:{part}" if part else str(course_id), {})


def set_outline_state(course_id, source, sig="", part=None):
    data = _load()
    data.setdefault("outlines", {})[f"{course_id}:{part}" if part else str(course_id)] = {"source": source, "sig": sig}
    _save(data)


def get_collapsed():
    """Sidebar sections the user folded (remembered between sessions)."""
    return set(_load().get("collapsed_sections", []))


def set_collapsed(sections):
    data = _load()
    data["collapsed_sections"] = sorted(sections)
    _save(data)


def get_pdf_layout():
    """The page layout Save as PDF used last (`library.pdfpages.LAYOUTS`: portrait, landscape, or side = landscape with two pages side by side)."""
    from library import pdfpages
    return pdfpages.layout(_load().get("pdf_layout"))


def set_pdf_layout(key):
    from library import pdfpages
    data = _load()
    data["pdf_layout"] = pdfpages.layout(key)
    _save(data)


def get_import_auto_close():
    """Does the message at the end of an import (Add Files, Update Files) close by itself after 3 seconds? On to start with; the box in the message changes it."""
    v = _load().get("import_auto_close")
    return True if v is None else bool(v)


def set_import_auto_close(on):
    data = _load()
    data["import_auto_close"] = bool(on)
    _save(data)


def get_phone_export_choice():
    """The courses and kinds last ticked in Export for Phone ({"courses": [ids] | None, "kinds": [kinds] | None}; None = the defaults), used by the Wi-Fi / USB sync."""
    v = _load().get("phone_export_choice")
    return {"courses": v.get("courses"), "kinds": v.get("kinds")} if isinstance(v, dict) else {"courses": None, "kinds": None}


def set_phone_export_choice(courses, kinds):
    data = _load()
    data["phone_export_choice"] = {"courses": list(courses) if courses is not None else None, "kinds": list(kinds) if kinds is not None else None}
    _save(data)


def get_phone_refs():
    """What the phone app added and the PC saved: {"p-<uid>": id} (`datafiles.mobile_results`), so the same results file imported twice adds nothing."""
    v = _load().get("phone_refs")
    return dict(v) if isinstance(v, dict) else {}


def set_phone_ref(ref, item_id):
    data = _load()
    refs = data.get("phone_refs") if isinstance(data.get("phone_refs"), dict) else {}
    refs[str(ref)] = item_id
    data["phone_refs"] = refs
    _save(data)


def get_phone_export_dir():
    """The folder Export for Phone saves its zip in (Settings > Backup > Phone); "" until one is chosen (the Desktop is offered). A OneDrive folder lets the phone pick the zip up."""
    v = _load().get("phone_export_dir")
    return v if isinstance(v, str) else ""


def set_phone_export_dir(path):
    data = _load()
    data["phone_export_dir"] = str(path or "")
    _save(data)


def get_homework_removed():
    """{course id: [keys]} of the homework a student deleted from a course page (`crud.homework_key`): `coursedata.ensure_homework` does not bring them back."""
    d = _load().get("homework_removed")
    return d if isinstance(d, dict) else {}


def add_homework_removed(course_id, key):
    data = _load()
    d = data.get("homework_removed") if isinstance(data.get("homework_removed"), dict) else {}
    keys = list(d.get(str(course_id)) or [])
    if key not in keys:
        keys.append(key)
    d[str(course_id)] = keys
    data["homework_removed"] = d
    _save(data)


def get_completion_dismissed():
    """{course id: [reasons]} of the "Mark Completed?" suggestions on Home the student answered with Not Yet ("work": everything done, "term": the term is over); a reason
    answered once is not asked again, the other one still is."""
    d = _load().get("completion_dismissed")
    return d if isinstance(d, dict) else {}


def dismiss_completion(course_id, reason):
    data = _load()
    d = data.get("completion_dismissed") if isinstance(data.get("completion_dismissed"), dict) else {}
    reasons = list(d.get(str(course_id)) or [])
    if reason not in reasons:
        reasons.append(reason)
    d[str(course_id)] = reasons
    data["completion_dismissed"] = d
    _save(data)


def get_lab():
    """Lab page state: window order, open reference file and page per file, open note."""
    return _load().get("lab", {})


def set_lab(lab):
    data = _load()
    data["lab"] = lab
    _save(data)
