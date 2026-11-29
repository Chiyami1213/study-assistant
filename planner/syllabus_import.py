"""Import From Syllabus without any widget (moved out of `views/tasklist_view.py`, which imports it under the same names): the homework and exams a course page already has, what the syllabus file in the
Library says, the rows the student checks, and saving them as tasks, events on the Calendar and class times."""
import html
import re
from datetime import date, datetime, time, timedelta
from functools import lru_cache
from pathlib import Path

from core import crud, settings
from core.database import data_path
from planner import commit_store, syllabus_read, task_store, tasks as T, timeutil
from planner.actions import term_courses
from planner.models import PlannerError


def file_text(path):
    """The text of a syllabus file in the Library (PDF, HTML or plain text); "" when it can not be read. A file is read again only when it changed."""
    p = Path(path)
    try:
        return _file_text(str(p), p.stat().st_mtime_ns)
    except OSError:
        return ""


@lru_cache(maxsize=64)
def _file_text(path, mtime):
    p = Path(path)
    try:
        if p.suffix.lower() == ".pdf":
            import pymupdf
            return "\n".join(page.get_text() for page in pymupdf.open(str(p)))
        raw = p.read_text(encoding="utf-8", errors="ignore")
        if p.suffix.lower() in (".html", ".htm"):
            raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
            raw = re.sub(r"(?i)</?(p|div|tr|li|br|h\d|section|table)[^>]*>", "\n", raw)
            raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
        return raw
    except Exception:
        return ""


DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def parse_days(text):
    """Day numbers (Monday = 0) from text such as "Mon, Wed" or "Tuesday Thursday"."""
    return sorted({DAY_NAMES.index(w[:3].capitalize()) for w in re.findall(r"[A-Za-z]+", text or "") if w[:3].capitalize() in DAY_NAMES})


EXAM_WORDS = re.compile(r"midterm|final|exam|test", re.I)


def course_work(course_id, today=None):
    """The homework and the exams that are already in a course page (Homework with a due date, and the exam events), as rows for the import. A graded homework, or an exam
    that has passed, is a finished task. An exam is already on the Calendar, so it is not put there again."""
    today = (today or date.today()).isoformat()
    course = next((c for c in crud.list_courses(section=None) if c["id"] == course_id), None)
    code = (crud.show_code(course["code"]) or course["name"]) if course else ""
    rows = []
    for h in crud.list_homework(course_id):
        if not h["due_date"]:
            continue
        done = h.get("score") is not None or h["status"] == "verified"
        rows.append({"Add": True, "Title": h["title"].strip(), "Category": "Homework", "Due Date": date.fromisoformat(h["due_date"]), "Due Time": time.fromisoformat(h["due_time"] or "23:59"),
                     "Estimate (Minutes)": None, "On Calendar": False, "Done": done})
    events = crud._all("SELECT * FROM events WHERE course_id=? ORDER BY date, id", (course_id,))
    for e in events:
        if not EXAM_WORDS.search(e["title"]):
            continue
        title = e["title"].strip()
        if code and title.lower().startswith(code.lower()):
            title = title[len(code):].strip(" -:") or title
        rows.append({"Add": True, "Title": title, "Category": "Exam", "Due Date": date.fromisoformat(e["date"]), "Due Time": time.fromisoformat(e.get("time") or "09:00"),
                     "Estimate (Minutes)": None, "On Calendar": False, "Done": e.get("score") is not None or e["date"] < today})
    return rows


def syllabus_files(course_id):
    return [b for b in crud.list_books() if course_id in b["course_ids"] and b["kind"] == "Syllabus"]


def syllabus_items(course_id, text=None):
    """What the course's syllabus file in the Library says (or the given text): ([ImportItem], [MeetingGuess])."""
    if text is None:
        text = "\n".join(file_text(data_path(b["pdf_path"])) for b in syllabus_files(course_id))
    if not text.strip():
        return [], []
    bounds = settings.get_semester()
    first, last = date.fromisoformat(bounds["start"]), date.fromisoformat(bounds["exam_end"])
    return syllabus_read.find_items(text, first, last), syllabus_read.find_meetings(text)


def _norm(title):
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def import_rows(course_id, items, own=()):
    """The rows of the table the student checks: the work in the course page (`own`), then what the syllabus adds to it, with Already Added marked (a task of that course with
    the same title). A syllabus item that is the same work as one in the course page (same title, or same kind of work on the same day) is not listed twice."""
    have = {_norm(t.title) for t in task_store.list_tasks(course_id=course_id)}
    rows = [dict(r) for r in own]
    seen_title = {_norm(r["Title"]) for r in rows}
    seen_day = {(r["Category"], r["Due Date"]) for r in rows}
    for x in items:
        if _norm(x.title) in seen_title or (x.category, x.due) in seen_day:
            continue
        rows.append({"Add": True, "Title": x.title, "Category": x.category, "Due Date": x.due, "Due Time": time.fromisoformat(x.due_time),
                     "Estimate (Minutes)": None, "On Calendar": x.category == "Exam", "Done": False})
    for r in rows:
        dup = _norm(r["Title"]) in have
        r["Add"] = r["Add"] and not dup
        r["Status"] = "Already Added" if dup else "Done" if r.get("Done") else "New"
    rows.sort(key=lambda r: (r["Due Date"], r["Title"]))
    return rows


def apply_import(course_id, rows, meetings, tz, course_page=False):
    """Save the checked rows: a task each (finished when the row says so), and an event on the Calendar when asked, and the checked class times.
    `course_page`: homework and exams are also written onto the course page (its Homework and Exams tabs), unless the page has them already.
    Returns (tasks added, events added, class times added, problems)."""
    course = next((c for c in crud.list_courses(section=None) if c["id"] == course_id), None)
    code = (crud.show_code(course["code"]) or course["name"]) if course else ""
    tasks_n = events_n = meetings_n = 0
    problems = []
    for r in rows:
        title, day = (r.get("Title") or "").strip(), r.get("Due Date")
        if not r.get("Add") or not title or not day:
            continue
        category = r.get("Category") if r.get("Category") in T.CATEGORIES else "Other"
        at = r.get("Due Time") or time(23, 59)
        estimate = r.get("Estimate (Minutes)")
        try:
            due = timeutil.to_utc(day, at, tz)
            new_id = task_store.add_task(title, course_id, category, due, int(estimate) if estimate and estimate == estimate else None, None, source="syllabus")
            if r.get("Done"):
                task_store.set_done(new_id, True)
            tasks_n += 1
            if course_page and category == "Homework" and _norm(title) not in {_norm(h["title"]) for h in crud.list_homework(course_id)}:
                crud.add_homework(course_id, title, day.isoformat(), "", "", due_time=at.strftime("%H:%M"))
            if course_page and category == "Exam":
                r = dict(r, **{"On Calendar": True})                            # an exam on the course page is an event: the Calendar shows it too
            if r.get("On Calendar") and _norm(f"{code} {title}") not in {_norm(e["title"]) for e in crud.list_events(day.isoformat(), day.isoformat())}:
                exam = category == "Exam"
                commit_store.add_event(f"{code} {title}".strip(), due, due + timedelta(minutes=120 if exam else 30), False, "", 0, 0, exam, course_id)
                events_n += 1
        except (PlannerError, ValueError, TypeError) as e:
            problems.append(f"{title}: {e}")
    for m in meetings:
        days = parse_days(m.get("Days"))
        if not m.get("Add") or not days or not m.get("Start") or not m.get("End"):
            continue
        try:
            commit_store.add_course_meeting(course_id, set(days), m["Start"], m["End"], (m.get("Location") or "").strip())
            meetings_n += 1
        except (PlannerError, ValueError, TypeError) as e:
            problems.append(f"Class time {m.get('Days')}: {e}")
    return tasks_n, events_n, meetings_n, problems


def course_plan(course_id):
    """(rows, class time guesses) for one course: its own homework and exams, plus what its syllabus file adds."""
    items, guesses = syllabus_items(course_id)
    return import_rows(course_id, items, course_work(course_id)), (guesses if not crud.list_meetings(course_id) else [])


def auto_import(course_ids, tz, course_page=True):
    """Read each course (its page and its syllabus file) and add every new task, without asking. Class times are added only for a course that has none.
    Returns [(course id, tasks added, events added, class times added, problems)]."""
    out = []
    for cid in course_ids:
        rows, guesses = course_plan(cid)
        meetings = [{"Add": True, "Days": ", ".join(DAY_NAMES[d] for d in g.days), "Start": time.fromisoformat(g.start), "End": time.fromisoformat(g.end), "Location": g.location} for g in guesses]
        out.append((cid, *apply_import(cid, rows, meetings, tz, course_page)))
    return out


def _term_course_ids():
    all_courses = {c["id"]: c for c in crud.list_courses(section=None) if crud.course_status(c) != "Completed"}
    term = settings.get_active_term()
    in_term = term_courses(all_courses, term["name"] if term else None)
    return all_courses, list(in_term)
