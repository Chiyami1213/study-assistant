"""What the Home page shows, without Qt: the week of the term, the unfinished homework, exams, labs and projects soonest first, what was completed lately, and marking work done or not done
(the Task List follows). The native page (`qtui/pages/home_page.py`) uses it."""
import re
from datetime import date, timedelta

from core import crud
from core import settings

def _plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def _term_stats(today):
    """[(big text, small text)] for the term: current week number (holidays count), days until the last day of lectures and days until winter break.

    Winter break starts the day after the last day of finals (the end of the exam period)."""
    sem = settings.get_semester()
    start, exam_end = date.fromisoformat(sem["start"]), date.fromisoformat(sem["exam_end"])
    last_lecture = date.fromisoformat(sem["end"])                    # the last day of classes (the exam period follows)
    break_start = exam_end + timedelta(days=1)
    day = lambda d: f"{d.strftime('%a, %b')} {d.day}"
    if today < start:
        return [(_plural((start - today).days, "Day"), f"Until Classes Start · {day(start)}")]
    if today >= break_start:
        return [("Winter Break", f"Started {day(break_start)}")]
    week = (today - start).days // 7 + 1           # week 1 is the week classes start; holiday weeks are counted
    total = (exam_end - start).days // 7 + 1
    out = [(f"Week {week}", f"Of {total}")]
    if today < last_lecture:
        out.append((_plural((last_lecture - today).days, "Day"), f"Until Last Day of Lectures · {day(last_lecture)}"))
    elif today == last_lecture:
        out.append(("Today", f"Last Day of Lectures · {day(last_lecture)}"))
    return out + [(_plural((break_start - today).days, "Day"), f"Until Winter Break · {day(break_start)}")]


EXAM_RE = re.compile(r"midterm|final|exam", re.I)


SHOWN = 8


TASK_KINDS = ("Lab", "Project")                  # work that is not homework or an exam but is due: a lab report, a project (the planner's tasks of these categories)


def _tasks(by_id, done):
    """[(day, time, title, kind, course, id)] of the Lab and Project tasks of the active courses that are done (or not): the due day and time in the term's zone."""
    from planner import store, task_store
    zone = store.get_term().zone
    out = []
    for t in task_store.list_tasks():
        if t.category in TASK_KINDS and t.course_id in by_id and t.is_done == done and t.due:
            local = t.due.astimezone(zone)
            out.append((local.date().isoformat(), local.strftime("%H:%M"), t.title, t.category, by_id[t.course_id], t.id))
    return out


def _when(day, time):
    d = date.fromisoformat(day)
    return f"{d.strftime('%a, %b')} {d.day}" + (f" · {settings.clock_text(time)}" if time else "")


def _countdown(day, today):
    n = (date.fromisoformat(day) - today).days
    if n < 0:
        return "Overdue", "late"
    if n == 0:
        return "Today", "late"
    if n == 1:
        return "Tomorrow", "open"
    return f"In {n} Days", "open"


def _complete(kind, item_id):
    from planner import linkdone, task_store
    if kind in TASK_KINDS:
        task_store.set_done(item_id, True)
        return
    if kind == "Homework":
        crud.set_homework_status(item_id, "verified")
    else:
        crud.set_event_done(item_id, True)
    linkdone.from_home(kind, item_id, True)                  # the same piece of work in the Task List is done too


def _undo(kind, item_id):
    from planner import linkdone, task_store
    if kind in TASK_KINDS:
        task_store.set_done(item_id, False)
        return
    if kind == "Homework":
        crud.set_homework_status(item_id, "todo")
    else:
        crud.set_event_done(item_id, False)
    linkdone.from_home(kind, item_id, False)


def upcoming_items(courses, homework, today=None):
    """[(day, time, title, kind, course, covers, id)] of the unfinished homework (overdue ones first), the coming midterms and finals, and the open labs and projects of the active courses, soonest first."""
    today = today or date.today()
    by_id = {c["id"]: c for c in courses}
    items = [(h["due_date"], h.get("due_time") or "", h["title"], "Homework", by_id[cid], None, h["id"])
             for cid, rows in homework.items() for h in rows if h["status"] != "verified" and h["due_date"]]
    items += [(e["date"], e.get("time") or "", e["title"], "Exam", by_id[e["course_id"]], e.get("covers"), e["id"])
              for e in crud.list_events(today.isoformat(), "2100-12-31")
              if e["course_id"] in by_id and EXAM_RE.search(e["title"]) and not e.get("done")]
    items += [(day, time, title, kind, c, None, tid) for day, time, title, kind, c, tid in _tasks(by_id, False)]
    items.sort(key=lambda x: (x[0], x[1]))
    return items


FINAL_RE = re.compile(r"final", re.I)


def is_final(title):
    return bool(FINAL_RE.search(title)) and not re.search(r"midterm", title, re.I)


def exam_countdowns(courses, today=None):
    """[{id, day, time, title, course, color, kind, days, big, small, when}] of the exams that count down on Home, earliest first: one tile for each exam of the active courses. A midterm (or any exam that
    is not a final) shows from `midterm_days` before its day (Home Settings, the gear of Home; 14 by default); the finals show from `final_days` before the FIRST final (21), all of them together. A finished exam has
    no tile and neither has one that has passed. `big` is the countdown ("12 Days", "Tomorrow", "Today"), `color` the course's color."""
    today = today or date.today()
    lead = settings.get_home()
    by_id = {c["id"]: c for c in courses}
    exams = [e for e in crud.list_events(today.isoformat(), "2100-12-31") if e["course_id"] in by_id and EXAM_RE.search(e["title"])]
    finals = [e for e in exams if is_final(e["title"])]
    final_open = bool(finals) and lead["final_days"] > 0 and today >= date.fromisoformat(min(e["date"] for e in finals)) - timedelta(days=lead["final_days"])
    out = []
    for e in sorted(exams, key=lambda e: (e["date"], e.get("time") or "", e["id"])):
        if e.get("done"):
            continue
        n = (date.fromisoformat(e["date"]) - today).days
        final = is_final(e["title"])
        if final and not final_open or not final and (lead["midterm_days"] <= 0 or n > lead["midterm_days"]):
            continue
        c = by_id[e["course_id"]]
        out.append({"id": e["id"], "day": e["date"], "time": e.get("time") or "", "title": e["title"], "course": c, "color": crud.course_color(c), "kind": "Final" if final else "Midterm",
                    "days": n, "big": "Today" if n == 0 else "Tomorrow" if n == 1 else f"{n} Days", "small": f"{c['code']} · {e['title']}", "when": _when(e["date"], e.get("time") or "")})
    return out


PROGRESS_COLORS = (("#e5484d", 25), ("#f08a24", 50), ("#e9b824", 75), ("#9bc53d", 100))     # red, orange, yellow, yellow-green; 100 % is green
DONE_COLOR = "#2e9e5b"


def progress_color(pct, scale=None):
    """The color of a progress bar on Home: red under 25 %, orange under 50 %, yellow under 75 %, yellow-green up to 99 % and green at 100 %; `scale` (five colors, from the color theme) replaces
    them in a color blind theme."""
    pct = max(0, min(100, pct or 0))
    colors = list(scale) if scale and len(scale) == 5 else [c for c, _b in PROGRESS_COLORS] + [DONE_COLOR]
    if pct >= 100:
        return colors[4]
    return colors[next(i for i, (_c, below) in enumerate(PROGRESS_COLORS) if pct < below)]


def prep_line(status):
    """(right-hand text, percent for the bar, level) of an exam's preparation on Home from `examprep.status` (None when its scope is not set). The bar is the share of the quizzes done
    (13 of 13 = 100%); the score of the quizzes taken is the average in the text."""
    if status is None:
        return "Scope not set", 0, "Not Started"
    if not status["total"]:
        return "No study guide in its scope", 0, "Not Started"
    score = f" · {status['average']}% average" if status["average"] is not None else ""
    return f"{status['level']} · {status['taken']}/{status['total']} quizzes done{score}", status["done"], status["level"]


def exam_preparation(exams):
    """[(countdown item, review status or None)] of the exams of the Exam Countdown (`exam_countdowns`): how far the review of each has come (`study/examprep.py`)."""
    from study import examprep
    out = []
    for f in exams:
        event = next((e for e in crud.list_events(f["day"], f["day"]) if e["id"] == f["id"]), None)
        out.append((f, examprep.exam_status(event) if event else None))
    return out


def completed_items(courses, homework, today=None):
    """[(day, title, kind, course, id)] recently completed (due in the last week or still to come), the earliest first."""
    today = today or date.today()
    since = (today - timedelta(days=7)).isoformat()
    by_id = {c["id"]: c for c in courses}
    rows = [(h["due_date"], h["title"], "Homework", by_id[cid], h["id"]) for cid, hs in homework.items() for h in hs
            if h["status"] == "verified" and h["due_date"] and h["due_date"] >= since]
    rows += [(e["date"], e["title"], "Exam", by_id[e["course_id"]], e["id"]) for e in crud.list_events(since, "2100-12-31")
             if e["course_id"] in by_id and EXAM_RE.search(e["title"]) and e.get("done")]
    rows += [(day, title, kind, c, tid) for day, _time, title, kind, c, tid in _tasks(by_id, True) if day >= since]
    return sorted(rows, key=lambda r: (r[0], r[1]))


def grade_meaning(letter):
    """The meaning color of a letter grade on Home: A good (green), B warn (yellow), C and below bad (red)."""
    text = (letter or "").strip().upper()
    first = "" if text.startswith("BELOW") else text[:1]                      # "Below C" (under the syllabus scale) is not a B
    return "good" if first == "A" else "warn" if first == "B" else "bad"


def course_grades(courses):
    """[(course, percent, letter, meaning, share graded)] for Course Status on Home: the grade so far of each course whose syllabus gives the grading and that has a grade (the same
    `syllabus.standing` and `syllabus.letter` as the course's Overview); the others are left out."""
    from library import coursedata as cd, syllabus
    out = []
    for c in courses:
        data = cd._syllabus_data(c)
        if not data:
            continue
        est = syllabus.standing(data, cd._homework_items(c), cd._exam_items(c))
        if not est:
            continue
        letter = syllabus.letter(est[0], data)[0]
        out.append((c, est[0], letter, grade_meaning(letter), est[1]))
    return out


def progress(courses, homework):
    """[(course, homework done, homework total)] for the Progress list."""
    return [(c, sum(x["status"] == "verified" for x in homework[c["id"]]), len(homework[c["id"]])) for c in courses]


def completion_suggestions(courses, today=None):
    """[(course, reason, sentence)] for the "Mark Completed?" cards on Home: each active course that looks finished (`coursedata.completion_reason`: the term is over, or every
    homework, exam and task is done), unless the student said Not Yet to that reason."""
    from library import coursedata as cd
    from core import settings
    dismissed = settings.get_completion_dismissed()
    out = []
    for c in courses:
        reason = cd.completion_reason(c, today)
        if not reason or reason in (dismissed.get(str(c["id"])) or []):
            continue
        if reason == "term":
            text = f"The {c.get('semester') or 'term'} term is over."
        else:
            text = "Every homework and exam of this course is graded and every task is done."
        out.append((c, reason, text))
    return out
