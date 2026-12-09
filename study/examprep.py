"""What an exam covers and how far its review has come.

The scope of an exam is the "Covers" text of its event (`crud.set_event_covers`); the Edit Exam window writes it from what the student ticks: homework, study guides (chapters or
lectures) and lecture slides, plus a line of their own ("HW 3, HW 4; Ch 1.1, Ch 1.2; Lecture Slides 5, 6; the material after Quiz I"). `study/studyfocus.py` reads the same text.
The review status counts the chapter quizzes of the study guides in that scope: how many were taken and how they went (the unaided score of the last attempt, as the Quiz page shows it).
Auto-Plan uses it (`plan_factor`): the study time of the exam follows the quizzes of what it covers instead of the course as a whole.

PURE: `scope_text`, `picked`, `status`, `plan_factor`. `material` and `exam_status` read the records."""
import re

from study import quizeffort
from study import studyfocus as F

READY, PASSING = 80, 60
LEVELS = ("Not Started", "Needs Work", "Passing", "Ready")
_SLIDES = re.compile(r"\blecture\s+slides?\s+((?:\d+)(?:\s*(?:-|–|,|and|&)\s*\d+)*)", re.I)


def _join(labels):
    return ", ".join(labels)


def _runs(picked, ordered):
    """The picked items in the order of `ordered`, cut into runs of neighbours (items next to each other in `ordered`)."""
    where = {x: i for i, x in enumerate(ordered)}
    runs = []
    for x in sorted((x for x in picked if x in where), key=where.get):
        if runs and where[x] == where[runs[-1][-1]] + 1:
            runs[-1].append(x)
        else:
            runs.append([x])
    return runs + [[x] for x in picked if x not in where]


def _numbers_text(nums):
    """"1-4, 6, 8-9" of a set of numbers."""
    runs = _runs(sorted(nums), list(range(min(nums), max(nums) + 1))) if nums else []
    return ", ".join(f"{r[0]}-{r[-1]}" if len(r) > 1 else f"{r[0]}" for r in runs)


def _hw_text(homework, ordered):
    """"HW 3-4, HW 6" of homework titles: neighbours with numbers in a row become a range."""
    out = []
    for run in _runs(list(homework), list(ordered) or list(homework)):
        parts = [re.fullmatch(r"(.*?)(\d+)", t) for t in run]
        if len(run) > 1 and all(parts) and len({p.group(1) for p in parts}) == 1 and [int(p.group(2)) for p in parts] == list(range(int(parts[0].group(2)), int(parts[0].group(2)) + len(run))):
            out.append(f"{parts[0].group(1)}{parts[0].group(2)}-{parts[-1].group(2)}")
        else:
            out.extend(run)
    return ", ".join(out)


def _guide_text(guides, chapters):
    """"Ch 1.1-4.3, Ch 6.1" of study guide labels: the guides next to each other in the course's order become a range from the first to the last."""
    lec = {}
    for c in chapters:
        lec.setdefault(label(c), str(c.get("lecture") or ""))
    out = []
    dotted = lambda l: bool(re.fullmatch(r"\s*\d+\.\d+\s*", lec.get(l, "")))
    runs = []
    for run in _runs(list(guides), list(lec)):                       # a range joins only parts with parts or whole chapters with whole chapters ("Ch 3-4.1" would read as all of Ch 4)
        for l in run:
            if runs and runs[-1] and runs[-1][-1] in run and dotted(runs[-1][-1]) == dotted(l):
                runs[-1].append(l)
            else:
                runs.append([l])
    for run in runs:
        first, last = lec.get(run[0], ""), lec.get(run[-1], "")
        a, b = re.findall(r"\d+(?:\.\d+)?", first), re.findall(r"\d+(?:\.\d+)?", last)
        word = run[0].split(" ")[0]
        if len(run) > 1 and a and b and all(r.split(" ")[0] == word for r in run):
            out.append(f"{word} {a[0]}-{b[-1]}")
        else:
            out.extend(run)
    return ", ".join(out)


def guide_ranges(guides, chapters):
    """The same short form for any list of notes (the equation sheet's notes on the Exams tab): "Ch 1.1-2.2, Ch 3.1" instead of every note."""
    return _guide_text(guides, chapters)


def scope_text(homework=(), guides=(), slides=(), extra="", everything=False, all_homework=(), chapters=()):
    """The Covers text of what was ticked: homework titles, study guide labels ("Ch 1.1", "Lec 5"), lecture slide numbers and a line of the student's own. `everything`: the exam covers the
    whole course so far (cumulative). Neighbours are written as a range ("HW 3-4", "Ch 1.1-4.3, Ch 6.1"): `all_homework` and `chapters` give the course's order."""
    pieces = []
    if everything:
        pieces.append("Everything so far")
    if homework:
        pieces.append(_hw_text(homework, all_homework))
    if guides:
        pieces.append(_guide_text(guides, chapters) if chapters else _join(guides))
    if slides:
        pieces.append("Lecture Slides " + _numbers_text(set(slides)))
    if (extra or "").strip():
        pieces.append(extra.strip())
    return "; ".join(pieces)


def _left_over(text):
    """The words of a Covers text that are not homework, chapters or slides (what the student wrote of their own)."""
    text = re.sub(F._HOMEWORK.pattern + r"\s*\([^)]*\)", " ", text, flags=re.I)        # "HW 6 (problems 1 and 2)": the bracket belongs to the homework
    for rx in (_SLIDES, F._CHAPTERS, F._HOMEWORK, F._CUMULATIVE):
        text = rx.sub(" ", text)
    pieces = []
    for seg in re.split(r"\s*;\s*", text):
        seg = re.sub(r"\s+", " ", seg)
        seg = re.sub(r"^(?:[\s,&]|and\b)+|(?:[\s,&]|\band)+$", "", seg, flags=re.I).strip()
        seg = re.sub(r"(?:\s*,\s*)+", ", ", seg)
        if re.search(r"[A-Za-z]{3}", seg):
            pieces.append(seg)
    return "; ".join(pieces)


def picked(covers, homework, chapters, slides=()):
    """What a Covers text ticks: (homework titles, chapter labels, slide numbers, everything, the rest of the text).
    `homework`: titles; `chapters`: [{"lecture", "word"}] (labelled "Ch 1.1", "Lec 5"); `slides`: the lecture numbers that have slides."""
    text = covers or ""
    everything = bool(text.strip()) and bool(F._CUMULATIVE.search(text))
    wanted, hw = F.scope(text if not everything else F._CUMULATIVE.sub(" ", text))
    parts = F.scope_parts(F._CUMULATIVE.sub(" ", text))
    slide_nums = set()
    for m in _SLIDES.finditer(text):
        slide_nums |= F._numbers(m.group(1))
    if slide_nums:                                                  # "Lecture Slides 5" is not chapter 5 (scope reads "lecture" too): count only the chapters named apart from it
        wanted, hw = F.scope(_SLIDES.sub(" ", F._CUMULATIVE.sub(" ", text)))
    hw_titles = []
    for t in homework:
        m = re.search(r"\d+", t or "")
        if hw and m and int(m.group(0)) in hw:
            hw_titles.append(t)
    labels = [label(c) for c in chapters if wanted and F.in_scope(c.get("lecture"), wanted, parts)]
    return hw_titles, labels, sorted(n for n in slides if n in slide_nums), everything, _left_over(text)


def in_exam(covers, lecture):
    """Whether a note (its lecture value, "3.1", "4-5") is in an exam's scope; None when the exam's scope is not set or names no chapter."""
    text = covers or ""
    if not text.strip():
        return None
    if F._CUMULATIVE.search(text):
        return True
    clean = _SLIDES.sub(" ", text)
    wanted, _hw = F.scope(clean)
    if not wanted:
        return None
    return F.in_scope(lecture, wanted, F.scope_parts(clean))


def label(chapter):
    return f"{chapter.get('word') or 'Lec'} {chapter['lecture']}" if str(chapter.get("lecture") or "").strip() else (chapter.get("title") or "Notes")


def _covered(covers, chapters):
    """The chapters (notes) a Covers text covers; None when nothing is set."""
    text = covers or ""
    if not text.strip():
        return None
    if F._CUMULATIVE.search(text):
        return list(chapters)
    clean = _SLIDES.sub(" ", text)
    wanted, _hw = F.scope(clean)
    if wanted is None:                                              # a text that names no chapter (and is not cumulative)
        return []
    parts = F.scope_parts(clean)
    return [c for c in chapters if F.in_scope(c.get("lecture"), wanted, parts)]


def status(covers, chapters, counted=None):
    """The review status of an exam: None when its scope is not set, else {"items": [(label, pct or None)], "taken", "total", "average" (unaided percent of the quizzes taken, or None),
    "ready" (percent: every covered study guide counts, one not quizzed as 0), "done" (percent of the covered study guides quizzed: the progress bars), "level"}. `chapters`: [{"lecture", "word", "title", "pct", "quizzes"}] as `studyfocus.course_material` gives them;
    with `quizzes` ([(part, percent or None)]) a guide with no quiz is left out and a guide counts as quizzed when any one of its quizzes was taken (its `pct`: the last attempts of the parts taken)."""
    covered = _covered(covers, chapters)
    if covered is None:
        return None
    if any("quizzes" in c for c in covered):                              # one quiz a study guide: done once ANY of its quizzes of the counted types (Settings > Quizzes, `counted`) is taken;
        counted = set(counted or ("concept", "speed"))                    # a guide with none of those types is left out. Its percent: the last attempts of the counted types taken.
        items = []
        for c in covered:
            mine = [(q, p) for q, p in c.get("quizzes") or () if q in counted]
            if mine:
                done = [p for _q, p in mine if p is not None]
                items.append((label(c), round(sum(done) / len(done)) if done else None))
    else:
        items = [(label(c), c.get("pct")) for c in covered]
    taken = [p for _l, p in items if p is not None]
    total = len(items)
    average = round(sum(taken) / len(taken)) if taken else None
    ready = round(sum(min(100, p) for p in taken) / total) if total else None
    if not taken:
        level = LEVELS[0]
    else:
        level = LEVELS[3] if ready >= READY else LEVELS[2] if ready >= PASSING else LEVELS[1]
    done = round(100 * len(taken) / total) if total else 0                # the progress of the review: the share of the study guides whose quiz is done
    return {"items": items, "taken": len(taken), "total": total, "average": average, "ready": ready, "done": done, "level": level}


def weakest(st, n=3):
    """The labels to review first: a chapter not quizzed yet or the lowest scores."""
    rank = sorted(st["items"], key=lambda it: (-1 if it[1] is None else it[1]))
    return [f"{l} ({'not taken' if p is None else f'{p}%'})" for l, p in rank[:n] if p is None or p < READY]


def plan_factor(st):
    """The study-time factor of an exam from its review status: each quizzed chapter by its own score (`quizeffort.factor`), one not quizzed yet at the usual time (x1). None when there is
    nothing to go by (no scope, no chapter in it, or no quiz taken)."""
    if not st or not st["total"] or not st["taken"]:
        return None
    return round(sum(quizeffort.factor(p) if p is not None else 1.0 for _l, p in st["items"]) / st["total"], 3)


# ---------------------------------------------------------------- filled from an Exam Preparation page
_COVER_HEAD = re.compile(r"cover|scope|chapter map|topic map|\bmap\b", re.I)
_SKIP_ROW = re.compile(r"(?:\b(?:low|skip|skipped)\s*$)|not on (?:the )?exam|not examined\s*$|not tested\s*$", re.I)
_REF_CH = re.compile(r"\b(?:ch(?:apter)?s?)\.?\s*(\d+(?:\.\d+)?)(?:\s*[-–]\s*(\d+(?:\.\d+)?))?", re.I)
_REF_LEC = re.compile(r"\blec(?:ture)?s?\.?\s*(\d+)(?:\s*[-–]\s*(\d+))?", re.I)
_REF_HW = re.compile(r"\b(?:hw|homework)\s*#?\s*(\d+)", re.I)


def _plain(fragment):
    import html as H
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", fragment, flags=re.S | re.I)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def coverage_rows(page):
    """The rows of the coverage table of an Exam Preparation page (the <section> whose id or heading says Coverage, Coverage Map, Chapter Map ...): [row text]. [] when the page has none."""
    for m in re.finditer(r"<section\b([^>]*)>(.*?)</section>", page, re.S | re.I):
        attrs, body = m.group(1), m.group(2)
        sid = re.search(r'id="([^"]*)"', attrs)
        head = re.search(r"<h2[^>]*>(.*?)</h2>", body, re.S | re.I)
        if not _COVER_HEAD.search((sid.group(1) if sid else "") + " " + (_plain(head.group(1)) if head else "")):
            continue
        rows = re.findall(r"<tr\b.*?</tr>", body, re.S | re.I) or re.findall(r"<li\b.*?</li>", body, re.S | re.I)
        out = [_plain(r) for r in rows]
        if out:
            return out
    return []


def from_rows(rows, homework, chapters):
    """(homework titles, chapter labels, everything) the coverage rows name: every row that is not marked Low, Skip or "not on the exam" counts with the chapters ("Ch 4", "CH 4.1",
    "Chapters 7-8"), lectures ("Lec 4-5") and homework ("HW4 P1") it names. `homework`: titles; `chapters`: [{"lecture", "word"}]."""
    nums, parts, hws = set(), set(), set()
    for row in rows:
        if _SKIP_ROW.search(row):
            continue
        for rx in (_REF_CH, _REF_LEC):
            for a, b in rx.findall(row):
                if "." in a and not b:
                    parts.add(f"{int(a.split('.')[0])}.{int(a.split('.')[1])}")
                    nums.add(int(a.split(".")[0]))
                    continue
                lo, hi = int(float(a)), int(float(b)) if b else int(float(a))
                if 0 <= hi - lo <= 60:
                    nums.update(range(lo, hi + 1))
        hws.update(int(n) for n in _REF_HW.findall(row))
    whole = {p.split(".")[0] for p in parts}
    named = {str(n) for n in nums} - whole                      # a chapter named whole ("Ch 4") covers all its parts; one named part by part only those
    covered = []
    for c in chapters:
        lec = str(c.get("lecture") or "")
        m = re.fullmatch(r"\s*(\d+)\.(\d+)\s*", lec)
        if m:
            ok = f"{int(m.group(1))}.{int(m.group(2))}" in parts or m.group(1) in named
        else:
            ok = bool(F._lecture_numbers(lec) & nums)
        if ok and label(c) not in covered:
            covered.append(label(c))
    hw_titles = []
    for t in homework:
        m = re.search(r"\d+", t or "")
        if m and int(m.group(0)) in hws:
            hw_titles.append(t)
    every = bool(chapters) and len(covered) == len({label(c) for c in chapters})
    return hw_titles, covered, every


def from_preparation(page, homework, chapters, extra=""):
    """The Covers text of an exam read from its Exam Preparation page (`coverage_rows` + `from_rows`), keeping `extra` (the words of the old text that name no chapter or homework);
    None when the page has no coverage table the app can read."""
    rows = coverage_rows(page)
    if not rows:
        return None
    hw, ch, every = from_rows(rows, homework, chapters)
    if not hw and not ch:
        return None
    return scope_text(hw, [] if every else ch, (), extra, everything=every, all_homework=homework, chapters=chapters)


def preparation_page(event):
    """The html of the Exam Preparation page of an exam event (same course, the exam's name), or None."""
    from core.database import data_path
    from library import coursedata
    book = coursedata._exam_book(event["course_id"], event["title"], "Exam Preparation", None)
    if not book or not str(book["pdf_path"]).lower().endswith((".html", ".htm")):
        return None
    try:
        return data_path(book["pdf_path"]).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


# ---------------------------------------------------------------- the records
def material(course_id, part=None):
    """(chapters, homework titles, lecture slide numbers) of a course for the Edit Exam window."""
    from core import crud
    from library import naming
    chapters, homework = F.course_material(course_id, part)
    slides = set()
    if any(c.get("word") == "Ch" for c in chapters):                # guides by chapter: the lectures are a list of their own (guides by lecture already are the lectures)
        for b in crud.list_books():
            if b["kind"] in ("Lecture", "Lecture Notes", "Lecture Slides") and course_id in b["course_ids"] and crud.in_part(b["title"], part) and naming.note_word(b) != "Ch":
                slides |= F._lecture_numbers(b.get("lecture"))
    slides.discard(0)                                               # "Lec 0" is the course overview
    return chapters, [h["title"] for h in homework], sorted(slides)


def exam_status(event, chapters=None):
    """The review status of an exam event (`status`), reading its course's notes and quizzes when `chapters` is not given."""
    from core import crud
    if not (event.get("covers") or "").strip() or event.get("course_id") is None:
        return None
    if chapters is None:
        chapters, _hw = F.course_material(event["course_id"], crud.part_tag(event["title"]))
    from core import settings
    return status(event["covers"], chapters, settings.get_quiz()["review_parts"])
