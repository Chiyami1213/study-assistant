"""How much more or less study time Auto-Plan gives a course, from how its quizzes went.

The unaided average of the chapters taken (the last total of each chapter, the numbers the Quiz page shows) sets a factor for the time still needed by every task of that course:
below 40 % x1.5, below 60 % (failed) x1.25, 60 to 79 % x1.0, 80 % and up (strong) x0.9. A course with no quiz taken yet has no factor (x1.0). PURE: `factor`, `adjust`; `course_factors` reads the records."""
import math
import re

FAIL_BAD, FAIL, STRONG = 40, 60, 80
ROUND_TO = 5                                    # minutes
PARTIAL_EXAM = 0.5                              # an exam that covers only part of the course needs about half of the time of one that covers everything so far
_CUMULATIVE = re.compile(r"cumulative|comprehensive|everything|entire|whole|all (?:the )?(?:lectures?|chapters?|material|topics|notes|content)|so far", re.I)


def factor(avg_pct):
    """The factor for an unaided average in percent (None = nothing taken)."""
    if avg_pct is None:
        return 1.0
    if avg_pct < FAIL_BAD:
        return 1.5
    if avg_pct < FAIL:
        return 1.25
    if avg_pct >= STRONG:
        return 0.9
    return 1.0


def exam_factor(covers):
    """The factor of an exam from what it covers (the event's "Covers" text): nothing written, or a cumulative scope ("everything so far", "all chapters"), is the full time; a listed part
    ("HW 3, HW 4", "Chapters IV, V, VI") is `PARTIAL_EXAM`."""
    text = (covers or "").strip()
    if not text or _CUMULATIVE.search(text):
        return 1.0
    return PARTIAL_EXAM


def adjust(minutes, f):
    """`minutes` times the factor, rounded up to 5 minutes (never below a quarter of an hour for work that has any)."""
    if minutes <= 0 or f == 1.0:
        return max(0, minutes)
    return max(ROUND_TO, int(math.ceil(minutes * f / ROUND_TO) * ROUND_TO))


def average_unaided(stats):
    """The unaided average in percent of {book id: stats} as `crud.quiz_stats` gives it; None when no quiz was taken."""
    rows = [s for s in stats.values() if s.get("last_total")]
    if not rows:
        return None
    return round(sum(100 * (s["last_correct"] - s["last_assisted"]) / s["last_total"] for s in rows) / len(rows))


def task_factors(tasks, events, quiz_factors, local_day, scope_factor=None):
    """{task id: factor} for the open tasks: the quiz factor of the course times, for an exam, the factor of what it covers. PURE.
    `events`: dicts with course_id, title, date (ISO) and covers; `quiz_factors`: {course id: (factor, average)}; `local_day(task)`: the local day of the task's due moment (or None);
    `scope_factor(event)`: the factor of the quizzes of what an exam covers (`examprep.plan_factor`), or None: when it has one it takes the place of the course's factor."""
    out = {}
    for t in tasks:
        f = quiz_factors.get(t.course_id, (1.0, None))[0] if t.course_id is not None else 1.0
        if t.category == "Exam":
            ev = exam_event(t, events, local_day(t))
            if ev is not None:
                own = scope_factor(ev) if scope_factor else None
                if own is not None:
                    f = own
                f *= exam_factor(ev.get("covers"))
        if f != 1.0:
            out[t.id] = f
    return out


def exam_event(task, events, day):
    """The event of the task's exam: the same course, the title the same (a part tag in brackets is ignored), else the only exam-like event of that day."""
    same = [e for e in events if e["course_id"] == task.course_id and day is not None and e["date"] == day.isoformat()]
    name = re.sub(r"\s*\([^)]*\)\s*$", "", task.title).strip().lower()
    for e in same:
        if re.sub(r"\s*\([^)]*\)\s*$", "", e["title"]).strip().lower() == name:
            return e
    like = [e for e in same if re.search(r"midterm|final|exam|quiz", e["title"], re.I)]
    return like[0] if len(like) == 1 else None


def course_factors():
    """{course id: (factor, unaided average)} for the courses whose quizzes change the plan (a factor other than 1)."""
    from core import crud
    out = {}
    for c in crud.list_courses(section=None):
        avg = average_unaided(crud.quiz_stats(c["id"]))
        f = factor(avg)
        if f != 1.0:
            out[c["id"]] = (f, avg)
    return out
