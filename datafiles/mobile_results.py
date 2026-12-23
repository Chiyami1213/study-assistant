"""Import Phone Results: what the student did in the phone app (`mobile/`) comes back as one small JSON file (Sync > Send Results to PC on the phone): the quizzes finished there and the
work ticked done on Home. PURE (no Qt): Settings > Backup asks for the file and calls `merge`.

Tasks and terms the student added, changed or deleted on the phone (Schedule > Tasks, Settings > Terms) come as `changes` and are applied as the Task List and Manage Terms
would; something added on the phone is remembered by its phone id (`settings.get_phone_refs`), so it is added once.

Quiz attempts and ticks only ADD: a quiz attempt becomes a row of `quiz_attempts` like one taken on the PC (the same scores, so Home, the exam review and Auto-Plan count it), and a ticked item is marked done
as Home's check does. The same file can be imported twice: an attempt already in the database (same note, quiz, time and score) is skipped, and marking done twice changes nothing. An attempt
whose note is no longer in the Library is skipped and counted."""
import json
from pathlib import Path

from core import crud
from core.database import get_conn

FORMAT = "study-assistant-phone-results"
PARTS = crud.QUIZ_PARTS
DONE_KINDS = ("Homework", "Exam", "Task")


def read(path):
    """The results file as a dict; RuntimeError with a sentence for the student when it is not one."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise RuntimeError(f"That file cannot be read: {e}") from None
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise RuntimeError("That file is not a results file from the phone app (Sync > Send Results to PC).")
    return data


def _exists(course_id, book_id, part, taken_at, correct, total):
    with get_conn() as conn:
        return conn.execute("SELECT 1 FROM quiz_attempts WHERE course_id=? AND book_id=? AND part=? AND taken_at=? AND correct=? AND total=?",
                            (course_id, book_id, part, taken_at, correct, total)).fetchone() is not None


def _taken_at(text):
    """The phone's moment (ISO, UTC) as the database writes CURRENT_TIMESTAMP: 'YYYY-MM-DD HH:MM:SS' in UTC."""
    t = str(text or "").replace("T", " ").replace("Z", "")
    return t[:19]


def merge(data):
    """Adds the phone's results to the database. Returns {added, skipped_same, skipped_missing, done}."""
    out = {"added": 0, "skipped_same": 0, "skipped_missing": 0, "done": 0, "tasks": 0, "terms": 0, "refused": []}
    books = {b["id"] for b in crud.list_books()}
    courses = {c["id"] for c in crud.list_courses(section=None)}
    for a in data.get("attempts") or []:
        try:
            course_id, book_id = int(a["course_id"]), int(a["book_id"])
            correct, total = int(a["correct"]), int(a["total"])
        except (KeyError, TypeError, ValueError):
            out["skipped_missing"] += 1
            continue
        part = a.get("part") if a.get("part") in PARTS else "concept"
        taken = _taken_at(a.get("taken_at"))
        if book_id not in books or course_id not in courses or total <= 0:
            out["skipped_missing"] += 1
            continue
        if taken and _exists(course_id, book_id, part, taken, correct, total):
            out["skipped_same"] += 1
            continue
        answers = a.get("answers")
        new_id = crud.add_quiz_attempt(course_id, book_id, correct, total, json.dumps(answers) if answers is not None else None,
                                       int(a.get("assisted") or 0), int(a.get("notes_used") or 0), int(a.get("hints_used") or 0), part=part)
        if taken:
            with get_conn() as conn:
                conn.execute("UPDATE quiz_attempts SET taken_at=? WHERE id=?", (taken, new_id))
                conn.commit()
        out["added"] += 1
    for c in data.get("changes") or []:
        try:
            if _apply_change(c):
                out["tasks" if c.get("kind") == "task" else "terms"] += 1
        except Exception as e:                       # a change the PC refuses (a task with no title, terms that overlap) is reported, the rest still go in
            out["refused"].append(f"{(c.get('fields') or {}).get('title') or (c.get('fields') or {}).get('name') or c.get('kind')}: {e}")
    from library import homedata
    for d in data.get("done") or []:
        kind = d.get("kind")
        try:
            item_id = _ref(d["id"]) if kind == "Task" else int(d["id"])          # a task added on the phone: its PC id (its change above saved it)
        except (KeyError, TypeError, ValueError):
            continue
        if item_id is None:
            continue
        if kind == "Task":
            from planner import task_store
            try:
                task_store.set_done(item_id, True)
                out["done"] += 1
            except Exception:
                pass
        elif kind in ("Homework", "Exam") or kind in homedata.TASK_KINDS:
            try:
                homedata._complete(kind, item_id)
                out["done"] += 1
            except Exception:
                pass
    return out


def _ref(ref):
    """The PC id of a change's target: a PC id as it is, a phone id through the remembered ones (None if the PC never saved it)."""
    from core import settings
    if isinstance(ref, str) and ref.startswith("p-"):
        return settings.get_phone_refs().get(ref)
    return int(ref)


def _due(text):
    from planner import timeutil
    return timeutil.parse_utc(text) if text else None


def _task_fields(f):
    keys = {"title": "title", "course_id": "course_id", "category": "category", "estimate": "estimate", "personal": "personal"}
    out = {k2: f[k] for k, k2 in keys.items() if k in f}
    if "due" in f:
        out["due"] = _due(f["due"])
    if out.get("personal"):
        out["course_id"] = None
    return out


def _apply_change(c):
    """One change from the phone; True when it changed something."""
    from core import settings
    from planner import task_store
    kind, op, ref, f = c.get("kind"), c.get("op"), c.get("ref"), c.get("fields") or {}
    if kind == "task":
        if op == "add":
            if ref in settings.get_phone_refs():
                return False
            fields = _task_fields(f)
            new_id = task_store.add_task(fields.pop("title", ""), source=f"phone:{ref}", **fields)
            settings.set_phone_ref(ref, new_id)
            return True
        target = _ref(ref)
        if target is None:
            return False
        if op == "edit":
            fields, cur = _task_fields(f), task_store.get_task(target)
            now = {"title": cur.title, "course_id": cur.course_id, "category": cur.category, "estimate": cur.estimate_minutes, "personal": cur.personal, "due": cur.due}
            if all(now[k] == v for k, v in fields.items()):
                return False                              # already so (the same file imported again)
            task_store.update_task(target, **fields)
            return True
        if op == "delete":
            try:
                task_store.get_task(target)
            except Exception:
                return False                              # deleted already
            task_store.delete_task(target)
            return True
    elif kind == "term":
        if op == "add":
            if ref in settings.get_phone_refs():
                return False
            new_id = settings.add_term(f["name"], f["start"], f["end"], f.get("exam_end") or f["end"], make_active=bool(f.get("active")))
            settings.set_phone_ref(ref, new_id)
            return True
        target = _ref(ref)
        if target is None:
            return False
        if op == "edit":
            t = next((t for t in settings.list_terms() if t["id"] == target), None)
            if not t:
                return False
            new = {k: f.get(k, t[k]) for k in ("name", "start", "end", "exam_end")}
            if new == {k: t[k] for k in new}:
                return False
            settings.update_term(target, new["name"], new["start"], new["end"], new["exam_end"])
            return True
        if op == "active":
            if (settings.get_active_term() or {}).get("id") == target:
                return False
            settings.set_active_term(target)
            return True
    return False


def summary(result):
    """One sentence for the student about a merge."""
    parts = [f"{result['added']} quiz attempt{'' if result['added'] == 1 else 's'} added"]
    if result["skipped_same"]:
        parts.append(f"{result['skipped_same']} already here")
    if result["skipped_missing"]:
        parts.append(f"{result['skipped_missing']} skipped (their notes are no longer in the Library)")
    if result["done"]:
        parts.append(f"{result['done']} item{'' if result['done'] == 1 else 's'} marked done")
    if result.get("tasks"):
        parts.append(f"{result['tasks']} task change{'' if result['tasks'] == 1 else 's'}")
    if result.get("terms"):
        parts.append(f"{result['terms']} term change{'' if result['terms'] == 1 else 's'}")
    text = ", ".join(parts) + "."
    if result.get("refused"):
        text += " Not taken: " + "; ".join(result["refused"]) + "."
    return text
