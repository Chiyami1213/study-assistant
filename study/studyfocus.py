"""What a study session is for, and how long a study block should be.

Auto-Plan knows how much time a task needs; this module says how to use it:
- `block_minutes`: the length of the blocks a task is cut into, from what kind of work it is, how the quizzes of its course went and how many days are left.
- `session_focus`: what to review in each session of an exam (or a quiz task): the chapters (notes) and homework the exam covers, the weakest first (a failed or untaken chapter quiz, a low
  homework score), the weak ones more than once, and the last session before the exam a review of everything.

PURE: `scope`, `chapter_items`, `homework_items`, `order`, `spread_items`, `session_focus`, `block_minutes`. `course_material` and `focus_map` read the records."""
import math
import re

from library import naming

FAIL, STRONG = 60, 80
MAX_BLOCK = 180
REVIEW_BLOCK, WEAK_REVIEW_BLOCK, SHORT_BLOCK = 90, 75, 60
SHOWN = 3                                        # at most this many things named in one session

_ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10, "xi": 11, "xii": 12, "xiii": 13, "xiv": 14, "xv": 15, "xvi": 16, "xvii": 17, "xviii": 18,
          "xix": 19, "xx": 20}
_NUM = r"(?:\d+(?:\.\d+)?|[ivxIVX]+)"                     # "Ch 1.1" is part 1 of chapter 1
_LIST = rf"{_NUM}(?:\s*(?:-|–|—|to|through|,|and|&)\s*{_NUM})*"
_CHAPTERS = re.compile(rf"\b(?:ch(?:apter)?s?|lec(?:ture)?s?|units?|modules?|weeks?)\.?\s*({_LIST})", re.I)
_HOMEWORK = re.compile(rf"\b(?:hw|homeworks?|problem\s+sets?|ps|assignments?)\s*#?\s*(\d+(?:\s*(?:-|–|—|to|through|,|and|&)\s*\d+)*)", re.I)
_CUMULATIVE = re.compile(r"cumulative|comprehensive|everything|entire|whole|all (?:the )?(?:lectures?|chapters?|material|topics|notes|content)|so far", re.I)


def _number(text):
    text = text.strip().lower()
    if re.fullmatch(r"\d+\.\d+", text):
        return int(text.split(".")[0])
    return int(text) if text.isdigit() else _ROMAN.get(text)


def _numbers(listing):
    """{numbers} of "4, 5 and 6", "IV-VI", "3 to 7"."""
    out = set()
    for piece in re.split(r"\s*(?:,|and|&)\s*", listing):
        ends = [_number(x) for x in re.split(r"\s*(?:-|–|—|to|through)\s*", piece) if x.strip()]
        if not ends or None in ends:
            continue
        out.update(range(min(ends), max(ends) + 1) if len(ends) > 1 and max(ends) - min(ends) <= 60 else ends)
    return out


def scope(covers):
    """What an exam covers, from the event's "Covers" text: (chapter numbers, homework numbers). (None, None) means everything (nothing written, or "cumulative", "everything so far");
    a set is empty when the text names none of that kind ("HW 3, HW 4" -> (set(), {3, 4}))."""
    text = (covers or "").strip()
    if not text or _CUMULATIVE.search(text):
        return None, None
    chapters, homework = set(), set()
    for m in _CHAPTERS.finditer(text):
        chapters |= _numbers(m.group(1))
    for m in _HOMEWORK.finditer(text):
        homework |= _numbers(m.group(1))
    if not chapters and not homework:
        return None, None                                # a text this cannot read: everything
    return chapters, homework


def _part(text):
    m = re.fullmatch(r"\s*(\d+)\.(\d+)\s*", text or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def scope_parts(covers):
    """The chapter parts an exam names, one by one or as a range: {((chapter, part), (chapter, part))} ("Ch 1.1, 1.3" -> {((1, 1), (1, 1)), ((1, 3), (1, 3))}, "Ch 1.2-2.2" ->
    {((1, 2), (2, 2))}). Of a chapter named this way only the parts inside a range are covered, not all of it."""
    text = (covers or "").strip()
    if not text or _CUMULATIVE.search(text):
        return set()
    out = set()
    for m in _CHAPTERS.finditer(text):
        for piece in re.split(r"\s*(?:,|and|&)\s*", m.group(1)):
            ends = [_part(x) for x in re.split(r"\s*(?:-|–|—|to|through)\s*", piece) if x.strip()]
            if ends and all(ends):
                out.add((min(ends), max(ends)))
    return out


def in_scope(lecture, wanted, parts=()):
    """Whether a note (its lecture value) is covered: one of its numbers is wanted (None = everything), and of a chapter named part by part (`scope_parts`) only the parts inside a range."""
    if wanted is None:
        return True
    nums = _lecture_numbers(lecture)
    if not nums & wanted:
        return False
    me = _part(str(lecture or ""))
    if me is None:
        return True
    if any(lo <= me <= hi for lo, hi in parts):
        return True
    return not any(lo[0] <= me[0] <= hi[0] for lo, hi in parts)           # its chapter is named part by part, and not this part


def _lecture_numbers(lecture):
    """{3} for "3", {4, 5} for "4-5", {1} for "1.2" (part 2 of chapter 1: a dot is a part, not a range)."""
    if re.fullmatch(r"\s*\d+\.\d+\s*", str(lecture or "")):
        return {int(str(lecture).split(".")[0])}
    nums = [int(x) for x in re.findall(r"\d+", str(lecture or ""))]
    if not nums:
        return set()
    return set(range(min(nums), max(nums) + 1)) if len(nums) > 1 and max(nums) - min(nums) <= 60 else set(nums)


def _weight(pct, new=2):
    """How often a thing comes back: failed 3 times, passed (or never quizzed) twice, strong once."""
    if pct is None:
        return new
    return 3 if pct < FAIL else 2 if pct < STRONG else 1


def chapter_items(chapters, wanted=None, parts=()):
    """[(label, percent or None, weight)] for the chapters (notes) of a course. `chapters`: [{"lecture": "4-5", "title", "pct": unaided percent of its last quiz or None}];
    `wanted`: the chapter numbers an exam covers (None = all); `parts`: the chapter parts it names one by one (`scope_parts`)."""
    out = []
    for c in chapters:
        if not in_scope(c.get("lecture"), wanted, parts):
            continue
        label = f"{c.get('word') or 'Lec'} {c['lecture']}" if str(c.get("lecture") or "").strip() else (c.get("title") or "Notes")
        out.append((label, c.get("pct"), _weight(c.get("pct"))))
    return out


def homework_items(homework, wanted=None):
    """[(label, percent or None, weight)] for the homework to do again: the ones an exam names (`wanted`: their numbers), or, with no list, only the graded ones below `STRONG` percent.
    `homework`: [{"title": "HW 3", "score", "points"}]."""
    out = []
    for h in homework:
        m = re.search(r"\d+", h.get("title") or "")
        number = int(m.group(0)) if m else None
        pct = round(100 * h["score"] / h["points"]) if h.get("score") is not None and h.get("points") else None
        if wanted is not None:
            if number not in wanted:
                continue
        elif pct is None or pct >= STRONG:
            continue
        out.append((h.get("title") or "Homework", pct, _weight(pct, new=1)))
    return out


def order(items):
    """Weakest first: a failed one, then one never tried, then passed, then strong; inside each, the lower percent first (the order given breaks ties)."""
    def rank(item):
        _label, pct, _w = item
        return (0, pct) if pct is not None and pct < FAIL else (1, 0) if pct is None else (2, pct) if pct < STRONG else (3, pct)
    return sorted(items, key=rank)


def spread_items(items, sessions):
    """Share the things to review over `sessions` sessions: [[item, ...] for each session]. Every thing once, weakest first; then the ones with weight 2 and 3 again (and the weight 3 ones a
    third time); with more sessions than that, the rounds start again. From three sessions on, the last one is left empty for the review of everything (`session_focus` writes it)."""
    if sessions <= 0:
        return []
    if not items:
        return [[] for _ in range(sessions)]
    rounds = [it for level in (1, 2, 3) for it in items if it[2] >= level]
    groups = sessions - 1 if sessions >= 3 else sessions
    while len(rounds) < groups:
        rounds += items
    out = []
    for i in range(groups):
        chunk, seen = [], set()
        for it in rounds[(i * len(rounds)) // groups:((i + 1) * len(rounds)) // groups]:
            if it[0] not in seen:
                seen.add(it[0])
                chunk.append(it)
        out.append(chunk)
    return out + ([[]] if sessions >= 3 else [])


def _name(item):
    label, pct, _w = item
    return f"{label} ({pct} %)" if pct is not None else label


def _listing(items):
    shown = ", ".join(_name(i) for i in items[:SHOWN])
    return shown + (f" +{len(items) - SHOWN} more" if len(items) > SHOWN else "")


def session_focus(category, sessions, chapters, homework):
    """The line of each of a task's `sessions` sessions (in time order): what to do in it. "" for a session with nothing to say.
    An exam: "Review Lec 4 (45 %), HW 3 (70 %)", and the last of three or more "Final Review: ..." (the weakest first). A quiz task: the chapter quizzes still to pass."""
    if sessions <= 0:
        return []
    if category == "Exam":
        items = order(chapters + homework)
        if not items:
            return [""] * sessions
        lines = ["Review " + _listing(group) if group else "" for group in spread_items(items, sessions)]
        if sessions >= 3:
            lines[-1] = "Final Review: " + _listing(items)
        return lines
    if category == "Quiz":
        items = [(a, b, 1) for a, b, _w in order([c for c in chapters if c[1] is None or c[1] < FAIL])]
        if not items:
            return [""] * sessions
        return ["Quiz " + _listing(group or items) for group in spread_items(items, sessions)]
    return [""] * sessions


def block_minutes(category, preferred, average=None, need=0, days=None):
    """The length of the blocks a task is cut into, in minutes.
    - Homework, a project, a lab: the preferred block (long, unbroken work).
    - An exam: reviewing works better in shorter blocks on more days: `REVIEW_BLOCK`, and `WEAK_REVIEW_BLOCK` when the quizzes of the course are failed (more, shorter visits).
    - A quiz, reading and anything else: an hour at most.
    - Never longer than the preferred block, except when the days that are left (`days`) are too few for one block a day: then the block grows to what a day has to hold (up to `MAX_BLOCK`).
    `average`: the unaided quiz average of the course in percent (None = no quiz taken)."""
    preferred = max(30, int(preferred))
    if category == "Exam":
        base = WEAK_REVIEW_BLOCK if average is not None and average < FAIL else REVIEW_BLOCK
    elif category in ("Homework", "Project", "Lab"):
        base = preferred
    else:
        base = SHORT_BLOCK
    base = min(base, preferred)
    if days is not None and need > 0:
        per_day = need / max(1, days)
        if per_day > base:
            base = min(MAX_BLOCK, max(base, int(math.ceil(per_day / 15.0) * 15)))
    return max(30, base)


# ---------------------------------------------------------------- the records
def course_material(course_id, part=None):
    """(chapters, homework) of a course as the pure functions want them: the study guides (html notes, the ones the Quiz page lists) with the unaided percent of their last quiz,
    and the homework with its grade."""
    from core import crud
    stats = crud.quiz_stats(course_id)
    try:                                                                  # the quizzes each guide has (conceptual questions, speed round, guided practice, closed-book round), as the Quiz page lists them
        from study import quizrun
        course = dict(crud.get_course(course_id) or {"id": course_id}, part=part)
        has = {c["book"]["id"]: list(quizrun.chapter_parts(c)) for c in quizrun.course_chapters(course)}
    except Exception:
        has = None
    chapters = []
    for b in crud.list_books():
        if (b["kind"] not in ("Notes", "Lecture Notes") or not str(b.get("pdf_path") or "").lower().endswith((".html", ".htm"))
                or course_id not in b["course_ids"] or not crud.in_part(b["title"], part)):
            continue                                                     # only the study guides (html), the same notes as the Quiz page: a pdf of handwritten notes has no quiz
        s = stats.get(b["id"])
        pct = round(100 * (s["last_correct"] - s["last_assisted"]) / s["last_total"]) if s and s.get("last_total") else None
        item = {"lecture": b.get("lecture") or "", "word": naming.note_word(b), "title": crud.strip_part(b["title"]), "pct": pct}
        if has is not None:
            done = (s or {}).get("parts") or {}
            item["quizzes"] = [(q, round(100 * (done[q]["last_correct"] - done[q]["last_assisted"]) / done[q]["last_total"]) if q in done and done[q].get("last_total") else None)
                               for q in has.get(b["id"], [])]                # [(part, unaided percent of its last attempt or None)]
        chapters.append(item)
    chapters = [c for c in chapters if _lecture_numbers(c["lecture"]) != {0}]               # "Lec 0" is the course overview (the syllabus slides), nothing to review
    if any(_lecture_numbers(c["lecture"]) for c in chapters):
        chapters = [c for c in chapters if _lecture_numbers(c["lecture"])]                 # a notes file with no lecture number (the whole course in one file) is not a chapter
    chapters.sort(key=lambda c: (min(_lecture_numbers(c["lecture"]) or {10 ** 6}), [int(n) for n in re.findall(r"\d+", c["lecture"])], c["title"]))
    homework = [{"title": crud.strip_part(h["title"]), "score": h["score"], "points": h["points"]} for h in crud.list_homework(course_id) if crud.in_part(h["title"], part)]
    return chapters, homework


def focus_map(tasks, sessions, events, local_day):
    """{(task id, start of a session): what to do in it} for the sessions of the open exam and quiz tasks. `sessions`: everything with task_id and start (stored sessions and
    suggestions); `events`: the events of the term (for what an exam covers); `local_day(task)`: the local day of its due moment."""
    from core import crud
    from study import quizeffort
    by_task = {}
    for s in sessions:
        by_task.setdefault(s.task_id, []).append(s)
    out, material = {}, {}
    for t in tasks:
        mine = by_task.get(t.id)
        if not mine or t.course_id is None or t.category not in ("Exam", "Quiz") or t.is_done:
            continue
        part = crud.part_tag(t.title)
        if (t.course_id, part) not in material:
            material[(t.course_id, part)] = course_material(t.course_id, part)
        chapters, homework = material[(t.course_id, part)]
        wanted_ch = wanted_hw = None
        parts = set()
        if t.category == "Exam":
            ev = quizeffort.exam_event(t, events, local_day(t))
            wanted_ch, wanted_hw = scope(ev.get("covers") if ev else None)
            parts = scope_parts(ev.get("covers") if ev else None)
        ch = chapter_items(chapters, wanted_ch, parts) if not (wanted_ch is not None and not wanted_ch) else []      # an exam that names only homework: only that homework
        hw = homework_items(homework, wanted_hw) if not (wanted_hw is not None and not wanted_hw) else []
        mine.sort(key=lambda s: s.start)
        for s, line in zip(mine, session_focus(t.category, len(mine), ch, hw)):
            if line:
                out[(t.id, s.start)] = line
    return out
