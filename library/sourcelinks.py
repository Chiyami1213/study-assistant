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


_RANGE = r"(\d{1,4})(?:\s*(?:[–-]|to)\s*(\d{1,4}))?"
_OTHER_COURSE = re.compile(r"\b[A-Z]{2,5}\s?\d{3,4}\b")


def _page_list(text):
    """The numbers of "2–9, 13", "pp. 2 to 9", "slides 12–17 and 75" in their order: [2, 3, ..., 9, 13]."""
    out = []
    for a, b in re.findall(_RANGE, text or ""):
        a, b = int(a), int(b) if b else int(a)
        if b < a or b - a > 80:
            b = a
        out.extend(range(a, b + 1))
    return list(dict.fromkeys(out))


def _title_and_pages(rest):
    """("vorticity", [2..13]) of "Vorticity slides 2–13"; ("", [2..9]) of "slides pp. 2–9"; ("perfect gases", [1..14]) of "Perfect Gases 1-14"."""
    m = re.search(r"\d", rest or "")
    words, nums = (rest[:m.start()], rest[m.start():]) if m else (rest or "", "")
    title = re.sub(r"\b(?:slides?|notes|pp?\.?|pages?|and|to)\b|[,.:()]", " ", words, flags=re.I)
    return re.sub(r"\s+", " ", title).strip().lower(), _page_list(nums)


def lecture_options(note, src, ctx="", heading=""):
    """What a source line names in the course's own files, the best first: [(book, [pdf pages])]. The line may name several things ("Handwritten notes p. 9 · Lec 7 Vorticity slides 2–13",
    "Lec 9, slides 40–43; Lec 10, slide 59", "Independent Energy Modes 1-5; Translational Properties 1-11"): a lecture ("Lec 14, slides 2-3", "Lec 15 slides pp. 2–9", "Lec 3-1, Perfect Gases 1-14"),
    a deck by its title ("Similarity slides pp. 1–10"), the numbered equations of the lecture notes ("Notes Eqs. (427)-(433)") or handwritten notes ("Handwritten notes p. 4", last: they have no text)."""
    from study import errata
    decks = _pdfs(note, "Lecture Notes")
    hw = _words(f"{heading} {ctx}")
    options, late, lecture = [], [], None
    for piece in [x.strip() for x in re.split(r"\s*[·;]\s*", src or "") if x.strip()]:
        m = re.search(r"\bLec(?:ture)?\s*(\d+(?:\s*[–-]\s*\d+)?)\s*,?\s*(.*)$", piece, re.I)
        if m and _OTHER_COURSE.search(piece[:m.start()]):
            continue                                              # "AAE 301 Lec 1, slides 22–25": the lecture of another course
        if m:
            lecture, rest = re.sub(r"\s*[–-]\s*", "-", m.group(1)), m.group(2).strip()
        elif lecture is not None and re.fullmatch(r"[A-Za-z][^\d;]*?\s+\d[\d\s–,-]*", piece):
            rest = piece                                          # "...; Translational Properties 1-11": another slide set of the same lecture
        else:
            rest = None
        if rest is not None:
            title, pages = _title_and_pages(rest)
            same = [b for b in decks if (b.get("lecture") or "") == lecture]
            deck = next((b for b in same if title and title in b["title"].lower()), None) or (same[0] if same else slides_book(note, lecture.split("-")[0]))
            if deck:
                path = data_path(deck["pdf_path"])
                pages = pages or [1]
                inside = set_pages(path, title, pages[0], pages[-1])
                options.append((len(_words(title) & hw), deck, inside or pages))
            continue
        tag = re.search(r"Eqs?\.?\s*\((\d{1,4})\)(?:\s*[–-]\s*\((\d{1,4})\))?", piece)
        if tag:                                                   # equation numbers of the course lecture notes: the pages that carry the tags
            a, b = int(tag.group(1)), int(tag.group(2) or tag.group(1))
            for book in decks:
                path = data_path(book["pdf_path"])
                tags = errata._equation_tags(str(path), path.stat().st_mtime)
                pages = list(dict.fromkeys(t[0] + 1 for n in range(a, min(b, a + 40) + 1) for t in tags.get(n, [])[:1]))
                if pages:
                    options.append((0, book, pages))
                    break
            continue
        if re.match(r"\s*handwritten\b", piece, re.I):
            book = next((b for b in crud.list_books() if "handwritten" in b["title"].lower() and set(b["course_ids"]) & set(note["course_ids"]) and b["pdf_path"].lower().endswith(".pdf")), None)
            pages = _page_list(piece)
            if book and pages:
                late.append((book, pages))
            continue
        named = re.match(r"\s*([A-Za-z][A-Za-z '&-]*?)\s+(?:slides?|notes)\b(.*)$", piece, re.I)
        if named and not _OTHER_COURSE.search(piece):             # "Similarity slides pp. 1–10": the deck with that word in its title
            want = _words(named.group(1))
            scored = sorted(((len(want & _words(b["title"])), -n, b) for n, b in enumerate(decks)), key=lambda t: t[:2], reverse=True)
            if want and scored and scored[0][0] > 0:
                options.append((0, scored[0][2], _page_list(named.group(2)) or [1]))
    options.sort(key=lambda t: -t[0])                             # of several slide sets, the one whose title fits the heading of the equation
    return [(b, pages) for _n, b, pages in options] + late


def lecture_source(note, src, ctx, heading=""):
    """(book, page) for a source line like 'Lec 14, slides 2-3', 'Lec 3-1, Perfect Gases 1-14' or 'Notes Eqs. (427)-(433)' (see `lecture_options`); None if it names none."""
    options = lecture_options(note, src, ctx, heading)
    if not options:
        return None
    book, pages = options[0]
    return book, best_page(data_path(book["pdf_path"]), pages[0], pages[-1], ctx, pages, heading)


def textbook_source(note, vk, ctx="", heading="", pages_only=False):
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
    if pages_only:
        return book, list(range(first + off, last + off + 1))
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


# ---------------------------------------------------------------- where an equation is on a page
_GREEK = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "θ", "iota": "ι", "kappa": "κ", "lambda": "λ",
          "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "upsilon": "υ", "phi": "φ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω", "Gamma": "Γ", "Delta": "Δ",
          "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω", "partial": "∂", "nabla": "∇", "infty": "∞", "int": "∫", "oint": "∫", "sum": "∑", "prod": "∏",
          "sqrt": "√", "times": "×", "approx": "≈", "equiv": "≡", "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "pm": "±", "hbar": "ℏ", "ell": "ℓ", "triangleq": "≜", "propto": "∝", "neq": "≠", "ne": "≠"}
_SAME = {"ϕ": "φ", "ϵ": "ε", "ϑ": "θ", "µ": "μ", "∆": "Δ", "Ω": "Ω", "−": "-", "–": "-", "⁄": "/", "∙": "·", "⋅": "·", "∗": "*", "𝜕": "∂", "ϱ": "ρ", "∑": "∑", "Σ": "∑", "Π": "∏"}
_HEAVY = set("αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΦΨΩ∂∇∞∫∑∏√×≈≡≤≥±ℏℓ≜∝≠")
_MATHY = re.compile(r"[^A-Za-z]")
_PLACES = {}


def _norm(text):
    import unicodedata
    out = unicodedata.normalize("NFKC", text or "")                # the mathematical italic letters of a PDF are plain letters
    return "".join(_SAME.get(ch, ch) for ch in out)


def _weight(ch):
    return 3.0 if ch in _HEAVY else 0.5 if ch.isdigit() else 1.0


def tex_symbols(tex):
    """The symbols of a TeX equation as a bag: {"ω": 1, "∂": 2, "v": 1, "=": 1, ...}. Letters, digits, Greek and operators; the commands that only place things (\\frac, \\left, \\class{..}) count nothing."""
    t = re.sub(r"\\(?:class|vr|cssId|href|label|tag)\s*\{[^{}]*\}", " ", tex or "")       # \class{v-x}{x}, \vr{eta}{\eta}: the name is not part of the equation
    t = re.sub(r"\\(?:begin|end)\s*\{[^{}]*\}", " ", t)
    t = re.sub(r"\\(?:text|mathrm|operatorname|textbf|mathbf|mathit)\s*\{([^{}]*)\}", r" \1 ", t)
    bag = collections.Counter()
    for name in re.findall(r"\\([A-Za-z]+)", t):
        if name in _GREEK:
            bag[_GREEK[name]] += 1
    t = re.sub(r"\\[A-Za-z]+|\\.", " ", t)
    for ch in _norm(t):
        if ch.isalnum() or ch in "=+-<>" or ch in _HEAVY:
            bag[ch] += 1
    return bag


def _lines(path, page):
    """The lines of text of a PDF page that can hold math: [(rect, bag of symbols, how much of it is math 0..1)], and the page size."""
    import pymupdf
    key = (str(path), path.stat().st_mtime, page)
    if key in _PLACES:
        return _PLACES[key]
    rows, size = {}, (0.0, 0.0)
    try:
        with pymupdf.open(str(path)) as doc:
            if 1 <= page <= doc.page_count:
                pg = doc[page - 1]
                size = (pg.rect.width, pg.rect.height)
                for x0, y0, x1, y1, word, block, line, _n in pg.get_text("words"):
                    rows.setdefault((block, line), []).append((x0, y0, x1, y1, _norm(word)))
    except Exception:
        rows = {}
    out = []
    for words in rows.values():
        bag, math, total = collections.Counter(), 0, 0
        for _x0, _y0, _x1, _y1, w in words:
            mathy = len(w) <= 3 or bool(_MATHY.search(w.strip(".,;:")))                 # a word of plain text ("temperature") carries no symbols of an equation
            total += len(w)
            if mathy:
                math += len(w)
                for ch in w:
                    if ch.isalnum() or ch in "=+-<>" or ch in _HEAVY:
                        bag[ch] += 1
        if bag:
            rect = (min(w[0] for w in words), min(w[1] for w in words), max(w[2] for w in words), max(w[3] for w in words))
            out.append((rect, bag, math / max(1, total)))
    out.sort(key=lambda r: (r[0][1], r[0][0]))
    _PLACES[key] = (out, size)
    return _PLACES[key]


def _score(want, have):
    """How well a bag of symbols of the page fits the equation: (F1 of the weighted overlap, the weight that matched)."""
    hit = sum(min(n, have[ch]) * _weight(ch) for ch, n in want.items() if ch in have)
    need, got = sum(n * _weight(ch) for ch, n in want.items()), sum(n * _weight(ch) for ch, n in have.items())
    if not hit or not need or not got:
        return 0.0, 0.0
    recall, precision = hit / need, hit / got
    return 2 * recall * precision / (recall + precision), hit


def equation_rect(path, page, tex):
    """Where the equation `tex` is on page `page` (1-based) of the PDF: ((x0, y0, x1, y1) in points, (page width, height), score 0..1), or None when the page has no text that fits it (a slide whose
    equations are pictures, a scanned book). The lines of the page are grown into groups (a fraction is several lines of text) and the group whose symbols fit the equation best wins."""
    want = tex_symbols(tex)
    if sum(want.values()) < 3:
        return None
    lines, size = _lines(path, page)
    if not lines or not size[0]:
        return None
    best = None
    for i, (rect, bag, mathy) in enumerate(lines):
        if mathy < 0.5 or not (set(bag) & set(want)):
            continue
        box, have = list(rect), collections.Counter(bag)
        group = _score(want, have)
        grown = True
        while grown:                                              # take in the neighbours (above, below, beside) while the fit gets better
            grown = False
            for j, (r2, b2, m2) in enumerate(lines):
                if m2 < 0.5:
                    continue
                h = max(8.0, box[3] - box[1], r2[3] - r2[1])
                near = r2[1] <= box[3] + 0.6 * h and r2[3] >= box[1] - 0.6 * h and r2[0] <= box[2] + 3 * h and r2[2] >= box[0] - 3 * h
                inside = r2[0] >= box[0] - 0.5 and r2[1] >= box[1] - 0.5 and r2[2] <= box[2] + 0.5 and r2[3] <= box[3] + 0.5
                if not near or (inside and not (b2 - have)):
                    continue
                both = have | b2 if inside else have + b2
                trial = _score(want, both)
                if trial[0] > group[0] + 1e-6 and (max(box[3], r2[3]) - min(box[1], r2[1])) <= 0.45 * size[1]:
                    box = [min(box[0], r2[0]), min(box[1], r2[1]), max(box[2], r2[2]), max(box[3], r2[3])]
                    have, group, grown = both, trial, True
        if best is None or group[0] > best[0][0]:
            best = (group, box)
    if best is None:
        return None
    (f1, hit), box = best
    need = sum(n * _weight(ch) for ch, n in want.items())
    if f1 < (0.5 if need >= 12 else 0.62) or hit < min(4.0, 0.6 * need):          # a short equation fits many places: it must fit well
        return None
    inside, page_greek = collections.Counter(), False
    for r2, b2, _m in lines:
        page_greek = page_greek or any(ch in _HEAVY and ch.isalpha() for ch in b2)
        if r2[0] >= box[0] - 0.5 and r2[1] >= box[1] - 0.5 and r2[2] <= box[2] + 0.5 and r2[3] <= box[3] + 0.5:
            inside |= b2
    heavy = sum(n * 3.0 for ch, n in want.items() if ch in _HEAVY)
    if page_greek and heavy and sum(min(n, inside[ch]) * 3.0 for ch, n in want.items() if ch in _HEAVY) < 0.6 * heavy:
        return None                                               # the page writes Greek as Greek (not in a symbol font the text cannot name), and the equation's own symbols are not at this place
    grown = True
    while grown:                                                  # the whole equation: the math that goes on beside it on the same lines
        grown = False
        for r2, _b2, m2 in lines:
            h = max(8.0, r2[3] - r2[1])
            beside = r2[1] < box[3] - 1 and r2[3] > box[1] + 1 and r2[0] <= box[2] + 1.6 * h and r2[2] >= box[0] - 1.6 * h
            out = r2[0] < box[0] - 0.5 or r2[2] > box[2] + 0.5
            if m2 >= 0.6 and beside and out and (r2[3] - r2[1]) <= 0.2 * size[1] and (max(box[2], r2[2]) - min(box[0], r2[0])) <= 0.9 * size[0]:
                box = [min(box[0], r2[0]), min(box[1], r2[1]), max(box[2], r2[2]), max(box[3], r2[3])]
                grown = True
    pad = 5.0
    return (max(0.0, box[0] - pad), max(0.0, box[1] - pad), min(size[0], box[2] + pad), min(size[1], box[3] + pad)), size, round(f1, 3)


def equation_place(payload):
    """Where a clicked equation is in its source: {"book", "page", "rect" (points of the page, or None when it cannot be found on it), "size"}; None when the Library has no source for it.
    `payload`: the words of the page (note, src, vk, ctx, head) and `tex`, the equation itself. The lecture slides or lecture notes of its source line come first, then the textbook; of the pages
    the line names, the page on which the equation is found wins."""
    note = crud.get_book(int(payload["note"])) if str(payload.get("note", "")).isdigit() else None
    if not note:
        return None
    ctx, head, tex = f"{payload.get('ctx', '')}", payload.get("head", ""), payload.get("tex", "")
    options = lecture_options(note, payload.get("src", ""), ctx, head)
    book = textbook_source(note, payload.get("vk", ""), ctx, head, pages_only=True)
    if book:
        options.append(book)
    best = None
    for n, (b, pages) in enumerate(options):
        path = data_path(b["pdf_path"])
        for pg in pages[:40]:
            found = equation_rect(path, pg, tex) if tex else None
            if found and (best is None or found[2] > best[0] + 0.05):          # an earlier source wins a tie
                best = (found[2], b, pg, found[0], found[1])
    if best:
        return {"book": best[1], "page": best[2], "rect": best[3], "size": best[4]}
    if not options:
        return None
    b, pages = options[0]
    return {"book": b, "page": best_page(data_path(b["pdf_path"]), pages[0], pages[-1], ctx, pages, head), "rect": None, "size": None}

