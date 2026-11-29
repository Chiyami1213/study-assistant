"""Where a click in a note leads: a slide number ("Slide 16", "slides 57-74") or an equation of a note goes to its source, a page of the course's lecture slides, lecture notes or textbook.
PURE (no Qt): the Note Reader asks `slide_target` / `equation_target` for a (book, page) and shows it."""
import collections
import re

from core import crud
from core.database import data_path


def lecture_numbers(text):
    """Lecture numbers a Library lecture field covers: '5' -> {5}, '4-5' -> {4, 5}, '8-10' -> {8, 9, 10}."""
    nums = [int(n) for n in re.findall(r"\d+", text or "")]
    return set(range(nums[0], nums[-1] + 1)) if len(nums) > 1 and nums[0] <= nums[-1] else set(nums)


def _pdfs(note, kind):
    return [b for b in crud.list_books() if b["kind"] == kind and set(b["course_ids"]) & set(note["course_ids"]) and b["pdf_path"].lower().endswith(".pdf")]


def slides_book(note, lecture):
    """The lecture slides (Library type Lecture Notes) of the course of `note` that hold lecture `lecture` (the note's own lecture if empty)."""
    want = int(lecture) if str(lecture).isdigit() else None
    if want is None:
        mine = sorted(lecture_numbers(note.get("lecture")))
        want = mine[0] if mine else None
    decks = _pdfs(note, "Lecture Notes")
    key = lambda b: ([int(n) for n in re.findall(r"\d+", b.get("lecture") or "")], b["title"].lower())
    decks.sort(key=key)
    firsts = [(key(b)[0] or [None])[0] for b in decks]
    if want is not None:
        if len(set(firsts)) < len(firsts):                     # "1-1", "1-2", "2-1" ...: chapter and lecture of the chapter, not a range
            decks = [b for b, f in zip(decks, firsts) if f == want]
        else:
            decks = [b for b in decks if want in lecture_numbers(b.get("lecture"))]
    return decks[0] if decks else None


def _words(text):
    return {w for w in re.findall(r"[a-z]{4,}", (text or "").lower())}


def best_page(path, first, last, context, candidates=None, heading=""):
    """The page (1-based) among `candidates` (default first..last) whose text shares most words with the text around the equation, the words of the
    heading counting three times; the first candidate when none does."""
    import pymupdf
    pages = list(candidates) if candidates else list(range(first, last + 1))
    want, head = _words(context), _words(heading)
    if not pages or (not want and not head) or len(pages) == 1:
        return pages[0] if pages else first
    best, score = pages[0], 0
    with pymupdf.open(str(path)) as doc:
        for pg in pages:
            if pg > doc.page_count:
                break
            words = _words(doc[pg - 1].get_text())
            hit = len(want & words) + 3 * len(head & words)
            if hit > score:
                best, score = pg, hit
    return best


_SETS = {}


def slide_sets(path):
    """The slide sets inside one lecture PDF, from the page headers ('3 Diatomic Properties-5 School of ...': the slide set's title and the number of its
    first slide on that page): [{'title', 'pages': [(pdf page, slide number), ...]}]. Empty when the pdf has no such headers."""
    import pymupdf
    key = (str(path), path.stat().st_mtime)
    if key in _SETS:
        return _SETS[key]
    sets = []
    try:
        with pymupdf.open(str(path)) as doc:
            for i in range(min(doc.page_count, 600)):
                head = " ".join(doc[i].get_text()[:400].split())
                m = re.match(r"\d+\s+(.+?)-(\d+)\s+School of", head)
                if not m:
                    continue
                title, n = m.group(1).strip(), int(m.group(2))
                if not sets or sets[-1]["title"] != title:
                    sets.append({"title": title, "pages": []})
                sets[-1]["pages"].append((i + 1, n))
    except Exception:
        sets = []
    _SETS[key] = sets
    return sets


def set_pages(path, title, first, last):
    """PDF pages of the slide set whose title shares a word with `title` ('Diatomic Molecules' ~ 'Diatomic Properties') that carry slides first..last
    (a page holds two slides: n and n+1); None when the pdf has no slide sets or none matches."""
    want = _words(title)
    sets = slide_sets(path)
    if not want or not sets:
        return None
    scored = sorted(((len(want & _words(s["title"])), -i, s) for i, s in enumerate(sets)), reverse=True)
    if not scored or scored[0][0] == 0:
        return None
    pages = scored[0][2]["pages"]
    inside = [pg for pg, n in pages if n <= last and n + 1 >= first]
    return inside or [pages[0][0]]


def printed_offset(path):
    """PDF page number minus the page number printed on the page (the front matter of a textbook shifts them)."""
    import pymupdf
    votes = collections.Counter()
    with pymupdf.open(str(path)) as doc:
        for i in range(min(doc.page_count, 120)):
            lines = [l.strip() for l in doc[i].get_text().split("\n") if l.strip()]
            for l in lines[:2] + lines[-2:]:
                if l.isdigit() and 1 <= int(l) <= 1500 and i + 1 - int(l) >= 0:
                    votes[i + 1 - int(l)] += 1
    return votes.most_common(1)[0][0] if votes else 0


def lecture_source(note, src, ctx, heading=""):
    """(book, page) for a source line like 'Lec 14, slides 2-3', 'Lec 3-1, Perfect Gases 1-14' or 'Notes Eqs. (427)-(433)'; None if it names none."""
    from study import errata
    m = re.match(r"\s*Lec(?:ture)?\s*(\d+(?:-\d+)?)\s*,?\s*(.*)$", src or "", re.I)
    if m:
        lecture, rest = m.group(1), m.group(2).strip()
        one = r"(?:(?P<title>[A-Za-z][^\d;]*?)\s+)?(?:slides?\s+)?(?P<a>\d+)(?:\s*[–-]\s*(?P<b>\d+))?"
        pages = None
        parts = [s.strip() for s in rest.split(";") if s.strip()] or [rest]       # "Independent Energy Modes 1-5; Translational Properties 1-11": several slide sets
        if len(parts) > 1:                                                         # the part whose title shares the most words with the equation's heading
            hw = _words(f"{heading} {ctx}")
            parts.sort(key=lambda s: -len(_words(re.sub(r"[\d–-]+\s*$", "", s)) & hw))
        for part in parts:
            pages = re.fullmatch(one, part, re.I)
            if pages:
                break
        first = int(pages.group("a")) if pages else 1
        last = int(pages.group("b") or first) if pages else first
        title = (pages.group("title") or "").strip().lower() if pages else ""
        same = [b for b in _pdfs(note, "Lecture Notes") if (b.get("lecture") or "") == lecture]
        deck = next((b for b in same if title and title in b["title"].lower()), None) or (same[0] if same else slides_book(note, lecture))
        if deck:
            path = data_path(deck["pdf_path"])
            return deck, best_page(path, first, last, ctx, set_pages(path, title, first, last), heading)
    m = re.search(r"Eqs?\.?\s*\((\d{1,4})\)", src or "")
    if m:                                                     # equation numbers of the course lecture notes: the page that carries the tag
        for b in _pdfs(note, "Lecture Notes"):
            path = data_path(b["pdf_path"])
            tags = errata._equation_tags(str(path), path.stat().st_mtime).get(int(m.group(1)))
            if tags:
                return b, tags[0][0] + 1
    return None


def textbook_source(note, vk, ctx="", heading=""):
    """(book, page) for a line like 'V&K III §8, pp. 77-82': the page of the course's textbook (printed numbers made PDF numbers); of the range,
    the page that fits the text around the equation."""
    m = re.search(r"\bpp?\.\s*(\d{1,4})(?:\s*[–-]\s*(\d{1,4}))?", vk or "")
    books = _pdfs(note, "Textbook")
    if not books or not m:
        return None
    key = re.match(r"\s*([A-Za-z&]+)", vk or "")
    word = key.group(1).lower() if key else ""
    book = (next((b for b in books if len(word) > 3 and (word in (b.get("author") or "").lower() or word in b["title"].lower())), None)
            or next((b for b in books if word[:1] and (b.get("author") or b["title"]).lower().startswith(word[:1])), books[0]))
    path = data_path(book["pdf_path"])
    off = printed_offset(path)
    first, last = int(m.group(1)), int(m.group(2) or m.group(1))
    if last < first or last - first > 60:
        last = first
    return book, best_page(path, first + off, last + off, ctx, None, heading)


def slide_target(message):
    """(book, page) for "slide:<note id>:<lecture>:<page>" (what a slide number of a note sends), None when the slides are not in the Library."""
    _, _, rest = message.partition(":")
    note_id, _, tail = rest.partition(":")
    lecture, _, page = tail.partition(":")
    if not (note_id.isdigit() and page.isdigit()):
        return None
    note = crud.get_book(int(note_id))
    deck = slides_book(note, lecture) if note else None
    return (deck, int(page)) if deck else None


def equation_target(payload):
    """(book, page) of the source of a clicked equation (`payload`: the words of the page: note, src, vk, ctx, head, shift): its lecture slides or lecture notes, or (Shift, or when no lecture source is named)
    the textbook; None when the Library has none."""
    note = crud.get_book(int(payload["note"])) if str(payload.get("note", "")).isdigit() else None
    if not note:
        return None
    ctx = f"{payload.get('ctx', '')}"
    lecture = lecture_source(note, payload.get("src", ""), ctx, payload.get("head", ""))
    textbook = textbook_source(note, payload.get("vk", ""), ctx, payload.get("head", ""))
    return (textbook or lecture) if payload.get("shift") else (lecture or textbook)
