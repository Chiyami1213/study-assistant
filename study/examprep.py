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


def scope_text(homework=(), guides=(), slides=(), extra="", everything=False):
    """The Covers text of what was ticked: homework titles, study guide labels ("Ch 1.1", "Lec 5"), lecture slide numbers and a line of the student's own. `everything`: the exam covers the
    whole course so far (cumulative)."""
    pieces = []
    if everything:
        pieces.append("Everything so far")
    if homework:
        pieces.append(_join(homework))
    if guides:
        pieces.append(_join(guides))
    if slides:
        pieces.append("Lecture Slides " + _join(str(n) for n in sorted(slides)))
    if (extra or "").strip():
        pieces.append(extra.strip())
    return "; ".join(pieces)


def _left_over(text):
    """The words of a Covers text that are not homework, chapters or slides (what the student wrote of their own)."""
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


def status(covers, chapters):
    """The review status of an exam: None when its scope is not set, else {"items": [(label, pct or None)], "taken", "total", "average" (unaided percent of the quizzes taken, or None),
    "ready" (percent: every covered chapter counts, one not quizzed as 0), "level"}. `chapters`: [{"lecture", "word", "title", "pct"}] as `studyfocus.course_material` gives them."""
    covered = _covered(covers, chapters)
    if covered is None:
        return None
    items = [(label(c), c.get("pct")) for c in covered]
    taken = [p for _l, p in items if p is not None]
    total = len(items)
    average = round(sum(taken) / len(taken)) if taken else None
    ready = round(sum(min(100, p) for p in taken) / total) if total else None
    if not taken:
        level = LEVELS[0]
    else:
        level = LEVELS[3] if ready >= READY else LEVELS[2] if ready >= PASSING else LEVELS[1]
    return {"items": items, "taken": len(taken), "total": total, "average": average, "ready": ready, "level": level}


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
    return chapters, [h["title"] for h in homework], sorted(slides)


def exam_status(event, chapters=None):
    """The review status of an exam event (`status`), reading its course's notes and quizzes when `chapters` is not given."""
    from core import crud
    if not (event.get("covers") or "").strip() or event.get("course_id") is None:
        return None
    if chapters is None:
        chapters, _hw = F.course_material(event["course_id"], crud.part_tag(event["title"]))
    return status(event["covers"], chapters)
