"""An HTML study guide for a native web view: the same page the classic reader shows (`study/htmlnotes.safe_html`: the app's theme, the link guard, the guide's quiz questions), with the highlights kept inside the
stored page like in the classic reader (`study/hlstore.py`), but reported through Qt WebChannel instead of the hidden box of the web page.
The links between windows (slides of a lecture, the source of an equation) arrive through the bridge (`message`); not native: the errata marks on a PDF."""
import json
import random

from PySide6.QtCore import QObject, Signal, Slot

from study import hlstore, htmlnotes, quizrun

_SEED = random.randint(1, 10 ** 9)           # the order of the quiz questions: the same all session, another next time

_HL = r"""__WEBCHANNEL__<script>
(function () {
  var BOOK = "__BOOK__", RESTORED = __RESTORED__, ITEMS = __ITEMS__, KEYRE = /^sg:.*:highlights$/, ls;
  try { ls = window.localStorage; } catch (e) { return; }
  var setItem = Storage.prototype.setItem, removeItem = Storage.prototype.removeItem, timer = null, pending = null, sent = null, restored = null, bridge = null;
  if (RESTORED && RESTORED.key && typeof RESTORED.value === 'string') { setItem.call(ls, RESTORED.key, RESTORED.value); restored = RESTORED.value; sent = RESTORED.value; }
  try { if (window.qt && qt.webChannelTransport && window.QWebChannel) new QWebChannel(qt.webChannelTransport, function (ch) { bridge = ch.objects.bridge; window.__saSend = function (m) { bridge.act(m); }; }); } catch (e) {}
  var mine = {}, stTimer = null, stSent = null;                      // everything else this page keeps in the browser (ticks, progress), saved inside the stored page too; a light / dark choice is not
  function keep(k) { return !KEYRE.test(k) && k.length < 500; }
  function theme(v) { return v === 'light' || v === 'dark'; }
  for (var k0 in ITEMS) { if (keep(k0) && typeof ITEMS[k0] === 'string') { mine[k0] = ITEMS[k0]; setItem.call(ls, k0, ITEMS[k0]); } }
  stSent = JSON.stringify(mine);
  function sendState() { var s = JSON.stringify(mine); if (s === stSent) return; stSent = s; (function go() { if (bridge) bridge.storage(BOOK, b64(JSON.stringify({items: mine}))); else setTimeout(go, 100); })(); }
  function note(k, v) { k = String(k); if (!keep(k)) return; if (v === null) delete mine[k]; else { v = String(v); if (theme(v)) return; mine[k] = v; } clearTimeout(stTimer); stTimer = setTimeout(sendState, 400); }
  function b64(s) { return btoa(unescape(encodeURIComponent(s))); }
  function send(key, value) {
    if (value === sent) return; sent = value;
    (function go() { if (bridge) bridge.highlight(BOOK, b64(JSON.stringify({key: key, value: value}))); else setTimeout(go, 100); })();
  }
  function flush() { if (pending === null) return; var k = pending; pending = null; clearTimeout(timer); var v = null; try { v = ls.getItem(k); } catch (e) {} send(k, v); }
  function later(k) { pending = k; clearTimeout(timer); timer = setTimeout(flush, 400); }
  Storage.prototype.setItem = function (k, v) { setItem.apply(this, arguments); if (this === ls) { if (KEYRE.test(String(k))) later(String(k)); else note(k, v); } };
  Storage.prototype.removeItem = function (k) { removeItem.apply(this, arguments); if (this === ls) { if (KEYRE.test(String(k))) later(String(k)); else note(k, null); } };
  window.addEventListener('pagehide', function () { flush(); clearTimeout(stTimer); sendState(); });
})();
</script>"""


def _snippet(book, saved, items=None):
    """The bridge script for the page of `book` (with the Qt WebChannel script inside it, and the highlights saved with the page)."""
    from qtui import webchannel
    restored = json.dumps(saved).replace("</", "<\\/") if saved else "null"
    return _HL.replace("__WEBCHANNEL__", webchannel.script_tag()).replace("__BOOK__", str(int(book["id"]))).replace("__RESTORED__", restored).replace("__ITEMS__", json.dumps(items or {}).replace("</", "<" + chr(92) + "/"))


class HighlightBridge(QObject):
    """The page of a guide tells Python what was highlighted; it is kept inside the stored page. A click on a link or a card of a helper or grade page arrives as `message("note:2:s2-1")`
    (the same words the classic page writes into its hidden box: note:<lecture>:<id>, doc:<link text>, mark:p3, mark:c5)."""
    message = Signal(str)

    @Slot(str)
    def act(self, text):
        self.message.emit(text)

    @Slot(str, str)
    def highlight(self, book_id, b64):
        hlstore.handle_message(f"hl:{book_id}:{b64}|0")

    @Slot(str, str)
    def storage(self, book_id, b64):
        """The ticks and progress of a helper, a preparation or a reflection: kept inside the stored page."""
        hlstore.handle_storage_message(f"st:{book_id}:{b64}|0")


def note_html(book, text, section=None, anchor="win"):
    """The page of a note of the Library as the native reader shows it, opened at `section`."""
    clean, saved = hlstore.split(text)
    items = hlstore.storage_items(text)
    own_quiz = 'id="qBox"' in clean                                         # a note with its own quiz script runs it as it is
    questions = None if own_quiz else quizrun.book_questions(book, _SEED)
    page = htmlnotes.safe_html(clean, section, questions=questions, anchor=anchor, slides=book["id"])      # slide numbers and equations lead to their source
    snippet = _snippet(book, saved, items)
    return htmlnotes._early(page, snippet)


def viewer_html(book, text, goto=None, links=True, marks=False, resume=None):
    """The page of any HTML file of the Library for the native viewer: the notes (with the quiz of the course injected when the page has none of its own), a preparation or reflection page, a written
    helper or grade explanation (`marks`: a click on a problem card or a grader comment marks the paper). Links to notes and to other pages of the course arrive through the bridge (`message`)."""
    clean, saved = hlstore.split(text)
    items = hlstore.storage_items(text)
    own_quiz = 'id="qBox"' in clean
    questions = None if own_quiz else quizrun.book_questions(book, _SEED)
    page = htmlnotes.safe_html(clean, goto, questions=questions, links=links, marks=marks, resume=resume)
    snippet = _snippet(book, saved, items)
    return htmlnotes._early(page, snippet)
