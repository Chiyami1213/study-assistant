"""The script of Qt WebChannel as text inside a page. A page given to a web view with `setHtml(html, https://localhost/)` is not allowed to load `qrc:///qtwebchannel/qwebchannel.js` (the browser blocks a local
resource for a web address), so `QWebChannel` was missing and a click in the page never reached Python; the pages carry the script itself."""
from PySide6.QtCore import QFile, QIODevice

_cache = []


def script_tag():
    """`<script>...</script>` with qwebchannel.js; the usual `src` tag if the resource cannot be read."""
    if not _cache:
        f = QFile(":/qtwebchannel/qwebchannel.js")
        text = ""
        if f.open(QIODevice.ReadOnly):
            text = bytes(f.readAll()).decode("utf-8", "replace")
            f.close()
        _cache.append(text)
    text = _cache[0]
    if not text:
        return '<script src="qrc:///qtwebchannel/qwebchannel.js"></script>'
    return "<script>" + text.replace("</script", "<\/script") + "</script>"
