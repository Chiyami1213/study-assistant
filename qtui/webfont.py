"""The chosen font for the pages of the app that the web view draws (the helper panels and the quiz): a web page cannot use the fonts Qt loaded, so the font file goes into the page as a data address
(all SIL Open Font License; Quicksand is one variable font file for every weight)."""
import base64
from pathlib import Path

from core import settings

FILES = {"quicksand": [("QuicksandVF.ttf", "300 700", "truetype")],
         "source": [("SourceSansPro-Regular.otf", "300 500", "opentype"), ("SourceSansPro-Bold.otf", "600 800", "opentype")],
         "atkinson": [("AtkinsonHyperlegible-Regular.ttf", "300 500", "truetype"), ("AtkinsonHyperlegible-Bold.ttf", "600 800", "truetype")]}
_cache = {}


def css():
    """The @font-face rules of the chosen font style (empty when a file is missing: the page then falls back to the next font of its list)."""
    key = settings.get_font()
    if key not in _cache:
        rules = ""
        family = settings.font_family()
        for name, weight, kind in FILES[key]:
            try:
                data = base64.b64encode((Path(__file__).parent / "fonts" / name).read_bytes()).decode("ascii")
            except OSError:
                continue
            rules += "@font-face { font-family: '" + family + "'; font-weight: " + weight + "; src: url(data:font/" + ("ttf" if kind == "truetype" else "otf") + ";base64," + data + ") format('" + kind + "'); }\n"
        _cache[key] = rules
    return _cache[key]
