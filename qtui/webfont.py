"""Quicksand for the pages of the app that are drawn by the web view (the helper panels and the quiz): a web page cannot use the fonts Qt loaded, so the font file goes into the page as a data address once
(one variable font file for every weight, SIL Open Font License)."""
import base64
from pathlib import Path

_css = []


def css():
    """The @font-face rule of Quicksand (empty when the file is missing: the page then falls back to the next font of its list)."""
    if not _css:
        try:
            data = base64.b64encode((Path(__file__).parent / "fonts" / "QuicksandVF.ttf").read_bytes()).decode("ascii")
            _css.append("@font-face { font-family: 'Quicksand'; font-weight: 300 700; src: url(data:font/ttf;base64," + data + ") format('truetype'); }")
        except OSError:
            _css.append("")
    return _css[0]
