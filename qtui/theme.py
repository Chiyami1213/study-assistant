"""Colors and the Qt style sheet of the native interface. PURE (no Qt import): the same palettes as the web interface (`core.settings.theme_colors`), so the Light / Dark choice and the color theme of Settings look the same in both."""
from core import settings

SIDEBAR = {"bg": "#1b1c20", "hover": "#23252c", "text": "#d5d7dd", "muted": "#7d8190", "line": "#3a3d46", "border": "#2a2c33"}     # the menu stays dark in every theme
RAIL_W, MENU_W = 76, 270


def resolve_mode(appearance, system_dark):
    """'dark' or 'light': the choice of Settings, or the device's setting for 'device'."""
    if appearance in ("light", "dark"):
        return appearance
    return "dark" if system_dark else "light"


def colors(appearance=None, theme=None, system_dark=True):
    """The palette of a mode and a color theme as a dict: bg, bg2, input, border, text, hover, active, card, accent, primary, mode."""
    mode = resolve_mode(appearance or settings.get_appearance(), system_dark)
    c = settings.theme_colors(theme or settings.get_color_theme(), mode)
    c["mode"] = mode
    c["font"] = settings.font_family()                                   # the font style chosen in Settings
    return c


NEUTRAL = "#6b7280"


def status(name, c=None):
    """The color of a meaning in the chosen theme: good (done, strong, ready, plenty of cushion), mid (passed, passing, open), warn (a tight cushion), bad (failed, late, needs work), none (grey).
    A color blind theme gives its own, so no two of them are colors that type of color blindness cannot tell apart."""
    c = c or colors()
    return NEUTRAL if name == "none" else c.get(name, NEUTRAL)


def cushion(level, c=None):
    """The color of a cushion level of the planner (green, yellow, red) in the chosen theme."""
    from planner import freetime
    return status({freetime.GREEN: "good", freetime.YELLOW: "warn", freetime.RED: "bad"}.get(level, "none"), c)


def scale(c=None):
    """The five colors of a progress bar, from under 25 % to 100 % (`homedata.progress_color`)."""
    return (c or colors()).get("scale", "").split(",")


def text_on(hex_color):
    """Black or white: whichever reads better on a filled pill of `hex_color`."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lum = lambda x: x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return "#000000" if 0.2126 * lum(r) + 0.7152 * lum(g) + 0.0722 * lum(b) > 0.4 else "#ffffff"


def _rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def _light(h):
    lin = lambda x: (x / 255) / 12.92 if x / 255 <= 0.04045 else ((x / 255 + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(x) for x in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def track(c):
    """The empty part of a progress bar: the theme's line color, faded toward the page when the line is bright (the high contrast and color blind themes), so an empty bar never looks full."""
    border, bg = c.get("border", "#444444"), c.get("bg", "#000000")
    if not (border.startswith("#") and bg.startswith("#") and len(border) == 7 and len(bg) == 7):
        return border
    dark_page = _light(bg) < 0.2
    if (dark_page and _light(border) < 0.08) or (not dark_page and _light(border) > 0.35):      # the soft lines of the usual themes stay as they are
        return border
    mix = [round(0.3 * a + 0.7 * b) for a, b in zip(_rgb(border), _rgb(bg))]
    return "#" + "".join(f"{x:02x}" for x in mix)


def arrow_rules(c, arrows):
    """Flat arrows for spin boxes, date and time boxes and drop-downs (no raised buttons): `arrows` = {'up': path, 'down': path} of the arrow pictures (`qtui/arrows.py`)."""
    if not arrows:
        return ""
    up, down = arrows["up"], arrows["down"]
    boxes = ("QSpinBox", "QDoubleSpinBox", "QTimeEdit", "QDateEdit")
    both = ", ".join(f"{b}::{part}" for b in boxes for part in ("up-button", "down-button"))
    hover = ", ".join(f"{b}::{part}:hover" for b in boxes for part in ("up-button", "down-button"))
    ups = ", ".join(f"{b}::up-button" for b in boxes)
    downs = ", ".join(f"{b}::down-button" for b in boxes)
    up_arrows = ", ".join(f"{b}::up-arrow" for b in boxes)
    down_arrows = ", ".join(f"{b}::down-arrow" for b in boxes)
    return f"""
{", ".join(boxes)} {{ padding-right: 26px; }}
{both} {{ subcontrol-origin: padding; width: 22px; border: none; background: transparent; }}
{ups} {{ subcontrol-position: top right; }}
{downs} {{ subcontrol-position: bottom right; }}
{hover} {{ background: {c['hover']}; border-radius: 5px; }}
{up_arrows} {{ image: url({up}); width: 14px; height: 14px; }}
{down_arrows} {{ image: url({down}); width: 14px; height: 14px; }}
QDateEdit::drop-down, QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right; width: 24px; border: none; background: transparent; }}
QDateEdit::down-arrow, QComboBox::down-arrow {{ image: url({down}); width: 14px; height: 14px; }}
"""


def stylesheet(c, arrows=None):
    """The Qt style sheet for a palette (`arrows`: the paths of the flat arrow pictures, see `arrow_rules`)."""
    return arrow_rules(c, arrows) + f"""
* {{ font-family: "{c.get('font', 'Quicksand')}", "Quicksand", "Source Sans Pro", "Segoe UI", "Helvetica Neue", Arial, sans-serif; font-size: 15px; }}
QWidget {{ color: {c['text']}; }}
QMainWindow, QWidget#content, QWidget#page, QScrollArea, QScrollArea > QWidget > QWidget {{ background: {c['bg']}; border: none; }}
QLabel {{ background: transparent; }}
QLabel#h1, QLabel#h2 {{ qproperty-indent: 0; }}
QLabel#h1 {{ font-size: 42px; font-weight: 700; padding-bottom: 6px; }}
QLabel#h2 {{ font-size: 28px; font-weight: 700; padding-top: 12px; }}
QLabel#caption {{ color: {c['text']}; font-size: 13px; opacity: 0.8; }}
QLabel#muted {{ color: {c['text']}; font-size: 13px; }}
QPushButton {{ background: {c['input']}; border: 1px solid {c['input']}; border-radius: 8px; padding: 7px 16px; font-weight: 600; }}
QPushButton:hover {{ border-color: {c['accent']}; color: {c['accent']}; }}
QPushButton:checked {{ border: 1px solid {c['primary']}; color: {c['primary']}; }}
QPushButton#primary {{ background: {c['primary']}; border-color: {c['primary']}; color: {c.get('on-primary', '#ffffff')}; }}
QPushButton#primary:hover {{ color: {c.get('on-primary', '#ffffff')}; border-color: #ffffff; }}
QPushButton:disabled {{ color: rgba(128,128,128,0.7); }}
QPushButton#primary:disabled {{ background: {c['border']}; border-color: {c['border']}; }}
QSpinBox, QDoubleSpinBox, QLineEdit, QComboBox {{ background: {c['input']}; border: 1px solid {c['border']}; border-radius: 8px; padding: 7px 10px; min-height: 22px; }}
QSpinBox:disabled {{ color: {c['border']}; }}
QFrame#card {{ background: {c['card']}; border: 1px solid {c['border']}; border-radius: 10px; }}
QFrame#subcard {{ background: {c['bg2']}; border: 1px solid {c['border']}; border-radius: 8px; }}
QTableWidget {{ background: {c['card']}; alternate-background-color: {c['card']}; border: 1px solid {c['border']}; border-radius: 10px; padding: 4px; gridline-color: {c['border']}; }}
QTableWidget QHeaderView::section:last, QTableWidget QHeaderView::section:only-one {{ border-right: none; }}
QTableWidget QHeaderView::section, QTableWidget QTableCornerButton::section {{ background: {c['card']}; border: none; border-bottom: 1px solid {c['border']}; border-right: 1px solid {c['border']}; padding: 4px 8px; font-weight: 600; }}
QTableWidget QHeaderView {{ background: {c['card']}; border: none; }}
QTableWidget::item {{ padding: 2px 8px; }}
QTabWidget::pane {{ border: none; border-top: 1px solid {c['border']}; top: -1px; }}
QTabBar {{ background: transparent; border: none; qproperty-drawBase: 0; }}
QTabBar::tab {{ background: transparent; border: none; border-bottom: 2px solid transparent; padding: 9px 14px; margin-right: 4px; font-weight: 600; }}
QTabBar::tab:hover {{ color: {c['accent']}; }}
QTabBar::tab:selected {{ color: {c['primary']}; border-bottom: 2px solid {c['primary']}; }}
QListWidget {{ background: transparent; border: none; outline: none; }}
QListWidget::item {{ padding: 10px 12px; border-radius: 8px; margin: 2px 0; border: 1px solid transparent; }}
QListWidget::item:hover {{ background: {c['hover']}; }}
QListWidget::item:selected {{ background: {c['active']}; border: 1px solid {c['accent']}; color: {c['text']}; }}
QListWidget#checklist {{ background: {c['input']}; border: 1px solid {c['border']}; border-radius: 8px; padding: 4px; }}
QListWidget#checklist::item {{ padding: 4px 6px; margin: 0; border: none; border-radius: 6px; }}
QListWidget#checklist::item:selected {{ background: {c['hover']}; border: none; }}
QListWidget#checklist::indicator {{ width: 15px; height: 15px; border: 1.5px solid {c['text']}; border-radius: 4px; background: transparent; }}
QListWidget#checklist::indicator:checked {{ background: {c['accent']}; border-color: {c['accent']}; }}
QFrame#plain {{ background: transparent; border: none; }}
QFrame#listrow {{ background: transparent; border: 1px solid {c['border']}; border-radius: 10px; }}
QFrame#box {{ background: transparent; border: 1px solid {c['border']}; border-radius: 10px; }}
QFrame#statchip {{ background: transparent; border: 1px solid {c['border']}; border-radius: 10px; }}
QFrame#rowline {{ background: {c['border']}; border: none; min-height: 1px; max-height: 1px; }}
QProgressBar {{ background: {track(c)}; border: none; border-radius: 4px; max-height: 8px; min-height: 8px; }}
QProgressBar::chunk {{ background: {c['accent']}; border-radius: 4px; }}
QPushButton#seg {{ background: transparent; border: 1px solid {c['border']}; border-radius: 0; padding: 7px 14px; font-weight: 600; }}
QPushButton#seg[pos="first"] {{ border-top-left-radius: 8px; border-bottom-left-radius: 8px; }}
QPushButton#seg[pos="last"] {{ border-top-right-radius: 8px; border-bottom-right-radius: 8px; }}
QPushButton#seg:checked {{ background: {c['active']}; border: 1px solid {c['border']}; color: {c['text']}; }}
QPushButton#pill {{ background: transparent; border: 1px solid {c['border']}; border-radius: 11px; padding: 1px 9px; font-size: 12px; font-weight: 600; }}
QPushButton#circle {{ background: transparent; border: 1px solid {c['border']}; border-radius: 18px; padding: 0; }}
QPushButton#circle:hover {{ border-color: {c['accent']}; }}
QFrame#card[chosen="true"] {{ border: 2px solid {c['primary']}; }}
QToolTip {{ background: {c['bg2']}; color: {c['text']}; border: 1px solid {c['border']}; padding: 4px 8px; }}
QScrollBar:vertical {{ background: {c['bg']}; width: 18px; margin: 2px 4px 2px 6px; border: none; }}
QScrollBar:horizontal {{ background: {c['bg']}; height: 18px; margin: 6px 2px 4px 2px; border: none; }}
QScrollBar::handle:vertical {{ background: {c['border']}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:horizontal {{ background: {c['border']}; border-radius: 4px; min-width: 30px; }}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{ background: {c['accent']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; background: none; border: none; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
QAbstractScrollArea::corner {{ background: {c['bg']}; border: none; }}
QFrame#optcard {{ background: {c['bg']}; border: 1px solid {c['border']}; border-radius: 10px; }}
QFrame#optcard:hover {{ border-color: {c['accent']}; }}
QFrame#optcard[chosen="true"] {{ background: {c['active']}; border: 1px solid {c['accent']}; }}
QFrame#themestrip {{ background: transparent; border: 1px solid {c['border']}; border-radius: 11px; }}
QFrame#themestrip[chosen="true"] {{ border: 2px solid {c['accent']}; }}
QPushButton#tab {{ background: transparent; border: none; border-bottom: 2px solid transparent; border-radius: 0; padding: 8px 4px; margin-right: 12px; font-weight: 600; }}
QPushButton#tab:hover {{ color: {c['accent']}; }}
QPushButton#tab[on="true"] {{ border-bottom: 2px solid {c['primary']}; }}
QFrame#tabline {{ background: {c['border']}; max-height: 1px; min-height: 1px; border: none; }}
QFrame#sidebar {{ background: {SIDEBAR['bg']}; border-right: 1px solid {SIDEBAR['border']}; }}
QFrame#sidebar QWidget {{ color: {SIDEBAR['text']}; }}
QFrame#sidebar QScrollArea, QFrame#sidebar QScrollArea > QWidget > QWidget {{ background: {SIDEBAR['bg']}; border: none; }}
QPushButton#nav {{ background: transparent; border: 1px solid transparent; border-radius: 10px; text-align: left; padding: 11px 0 11px 0; font-size: 15px; }}
QPushButton#nav:hover {{ background: {SIDEBAR['hover']}; }}
QPushButton#nav[current="true"] {{ border: 1px solid rgba(255,255,255,0.9); }}
QFrame#sidebar[rail="true"] QWidget {{ color: transparent; }}
QPushButton#navsec {{ background: transparent; border: none; text-align: left; color: {SIDEBAR['muted']}; padding: 8px 0 4px 0; font-size: 13px; }}
QPushButton#navsec:hover {{ color: {SIDEBAR['text']}; }}
QPushButton#sidebtn {{ background: transparent; border: 1px solid transparent; border-radius: 10px; text-align: left; }}
QPushButton#sidebtn:hover {{ background: {c['hover']}; }}
QPushButton#sidebtn[chosen="true"] {{ background: {c['input']}; }}
QPushButton#linkbtn {{ background: transparent; border: none; color: {c['accent']}; font-weight: 700; padding: 4px 2px; }}
QPushButton#linkbtn:hover {{ color: {c['text']}; }}
QPushButton#groupchip {{ background: {c['input']}; border: none; border-radius: 10px; padding: 9px 18px; font-size: 16px; font-weight: 700; }}
QPushButton#groupchip:hover {{ background: {c['hover']}; color: {c['text']}; }}
QFrame#trow {{ background: transparent; border: none; border-bottom: 1px solid {c['border']}; }}
QFrame#thead {{ background: transparent; border: none; border-bottom: 1px solid {c['border']}; }}
QFrame#thead QLabel {{ background: transparent; }}
QPushButton#navarrow {{ background: transparent; border: none; padding: 0; border-radius: 6px; }}
QPushButton#navarrow:hover {{ background: {SIDEBAR['hover']}; }}
QPushButton#navsub {{ background: transparent; border: 1px solid transparent; border-radius: 10px; text-align: left; padding: 9px 0; font-size: 14px; }}
QPushButton#navsub:hover {{ background: {SIDEBAR['hover']}; }}
QPushButton#navsub[current="true"] {{ border: 1px solid rgba(255,255,255,0.9); }}
"""
