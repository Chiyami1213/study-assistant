"""What the planner's windows do, without any widget (moved out of `views/planner_ui.py`, which imports it under the same names): the blocks of the left panel (rename, color, hide, delete),
weekly times of courses and activities, events, a class or an activity changed for one day or every week, and what a drag of such a tile means. Shared by the classic page and the native Calendar."""
from datetime import date, datetime, time, timedelta, timezone

from core import crud
from core import settings
from planner import commit_store, service, session_store, store, task_store, timeutil
from planner.models import AwakeTimes, PlannerError
from planner import plan_grid

OWNER_WORD = {"course": "class", "activity": "activity"}


def _now():
    return datetime.now(timezone.utc)


def _courses():
    return {c["id"]: c for c in crud.list_courses(section=None)}


def _course_name(courses, course_id):
    c = courses.get(course_id)
    return (crud.show_code(c["code"]) or c["name"]) if c else ""


def _fmt_due(due, tz):
    if due is None:
        return "No due date"
    local = timeutil.to_local(due, tz)
    return f"{local:%b} {local.day}, {settings.fmt_clock(local.hour, local.minute)}"


def _cushion_text(minutes):
    return ("+" if minutes > 0 else "") + plan_grid.fmt_minutes(minutes)


def term_courses(courses, term_name):
    """The courses of the active term: active courses whose semester is the term's name. When none matches (the names differ), every active course."""
    active = {cid: c for cid, c in courses.items() if crud.course_status(c) == "Active"}
    named = {cid: c for cid, c in active.items() if term_name and (c.get("semester") or "").strip().lower() == term_name.strip().lower()}
    return named or active


def in_saved_order(items, ref_of, order):
    """The items sorted by the order the user dragged them into; those never dragged keep their own order, after the dragged ones."""
    rank = {r: i for i, r in enumerate(order)}
    return sorted(items, key=lambda x: rank.get(ref_of(x), len(rank)))


def _ref(ref):
    kind, _, raw = ref.partition(":")
    if kind not in ("course", "task", "activity") or not raw.isdigit():
        raise ValueError(ref)
    return kind, int(raw)


def block_name(ref):
    """(the real name, the name shown) of a block."""
    kind, ident = _ref(ref)
    if kind == "course":
        c = _courses().get(ident)
        real = (crud.show_code(c["code"]) or c["name"]) if c else "Course"
    elif kind == "task":
        real = task_store.get_task(ident).title
    else:
        real = next((a["name"] for a in commit_store.list_activities() if a["id"] == ident), "Activity")
    return real, settings.get_block_names().get(ref) or real


def rename_block(ref, name):
    """Rename a block. A task or an activity is renamed for real; a course only on the Calendar (an empty name gives it back its own). Returns None or the reason."""
    kind, ident = _ref(ref)
    name = " ".join((name or "").replace("|", " ").split())
    try:
        if kind == "course":
            settings.set_block_name(ref, name)
        elif not name:
            return "A name can not be empty."
        elif kind == "task":
            task_store.update_task(ident, title=name)
        else:
            a = next(x for x in commit_store.list_activities() if x["id"] == ident)
            commit_store.update_activity(ident, name, a["color"], a["location"] or "", bool(a["busy"]), bool(a["in_breaks"]))
    except (PlannerError, StopIteration) as e:
        return str(e) if isinstance(e, PlannerError) else "That activity no longer exists."
    return None


def recolor_block(ref, color):
    """Change the color of a block (None goes back to the usual one). A course keeps it everywhere in the app, an activity too; a task only on the Calendar."""
    kind, ident = _ref(ref)
    if kind == "course":
        crud.set_course_color(ident, color)
    elif kind == "task":
        settings.set_block_color(ref, color)
    else:
        a = next((x for x in commit_store.list_activities() if x["id"] == ident), None)
        if a:
            commit_store.update_activity(ident, a["name"], color, a["location"] or "", bool(a["busy"]), bool(a["in_breaks"]))


def delete_counts(ref):
    """What deleting a block takes with it, as short phrases for the confirmation."""
    kind, ident = _ref(ref)
    if kind == "task":
        t = task_store.get_task(ident)
        n = len(session_store.list_sessions(task_id=ident))
        return [f"the task and its {n} planned study session{'s' if n != 1 else ''}", f"the {plan_grid.fmt_minutes(t.logged_minutes)} logged on it"] if t.logged_minutes else \
               [f"the task and its {n} planned study session{'s' if n != 1 else ''}"]
    if kind == "activity":
        return ["the activity with all its weekly times"]
    n_tasks = len(task_store.list_tasks(course_id=ident))
    with commit_store._conn() as conn:
        meetings = conn.execute("SELECT COUNT(*) n FROM class_meetings WHERE course_id=?", (ident,)).fetchone()["n"]
    return [f"the course with its {meetings} weekly time{'s' if meetings != 1 else ''}", "its syllabus, notes, homework, exams, quizzes and study log (the files you imported stay in the Library data folder)",
            f"{n_tasks} task{'s' if n_tasks != 1 else ''} stay, but are no longer linked to a course"]


def delete_block(ref):
    """Delete a task, an activity or a course. A course is deleted only after the database is copied to Backups\\Before Delete <time>. Returns None or the reason it failed."""
    kind, ident = _ref(ref)
    try:
        if kind == "task":
            task_store.delete_task(ident)
        elif kind == "activity":
            commit_store.delete_activity(ident)
        else:
            import sqlite3
            from datetime import datetime as _dt
            from core import database
            target = database.backups_dir() / f"Before Delete {_dt.now():%Y-%m-%d %H-%M-%S}"
            target.mkdir(parents=True, exist_ok=True)
            src = sqlite3.connect(database.DB_PATH)
            dst = sqlite3.connect(target / "study.db")
            with dst:
                src.backup(dst)
            src.close()
            dst.close()
            crud.delete_course(ident)
    except Exception as e:                                             # say what went wrong instead of a crash
        return str(e)
    settings.forget_block(ref)
    return None


def hide_block(ref, hidden=True):
    _ref(ref)
    settings.set_block_hidden(ref, hidden)


def save_meeting(owner, owner_id, days, start, end, location="", end_date=None):
    """Add a weekly time to a course or an activity. Returns None, or the reason it was refused."""
    try:
        if owner == "course":
            commit_store.add_course_meeting(owner_id, set(days), start, end, location, end_date)
        else:
            commit_store.add_activity_meeting(owner_id, set(days), start, end, location, end_date)
    except PlannerError as e:
        return str(e)
    return None


def _drop_duration(task_id):
    """How long a study session dropped for a task is: what is left to plan for it, at least the minimum block, at most two hours, in 15 minute steps."""
    config = store.load_config()
    t = task_store.get_task(task_id)
    planned = sum(s.minutes for s in session_store.list_sessions(task_id=task_id) if s.end > _now())
    need = max(0, t.remaining_minutes - planned)
    minutes = min(max(need, config.min_block_minutes), 120)
    return int(-(-minutes // 15) * 15)


def _local(tz, day, minutes):
    """The UTC moment of `minutes` after local midnight of `day` (1440 is the next midnight)."""
    if minutes >= 24 * 60:
        return timeutil.to_utc(day + timedelta(days=1), time(0, 0), tz)
    return timeutil.to_utc(day, time(minutes // 60, minutes % 60), tz)


def event_times(when, all_day, start, end, tz):
    """The UTC start and end of an event on the local day `when`: the whole day, or from `start` to `end` (an hour when the end is empty or not after the start)."""
    if all_day or start is None:
        return timeutil.day_bounds_utc(when, tz)
    s = timeutil.to_utc(when, start, tz)
    e = timeutil.to_utc(when, end, tz) if end and end > start else s + timedelta(hours=1)
    return s, e


def save_event(event_id, title, when, all_day, start, end, where, before, after, busy, course_id):
    """Change an event (any event, also the older dated ones). Returns None or the reason it was refused."""
    s, e = event_times(when, all_day, start, end, store.get_term().zone)
    try:
        commit_store.update_event(event_id, title.strip(), s, e, all_day, where.strip(), 0 if all_day else int(before), 0 if all_day else int(after),
                                  busy and not all_day, course_id or None)
    except PlannerError as err:
        return str(err)
    return None


def skip_this(owner, meeting_id, day):
    """This occurrence does not happen. Returns None or the reason it was refused."""
    try:
        commit_store.skip_occurrence(owner, meeting_id, day)
    except PlannerError as e:
        return str(e)
    return None


def move_this(owner, meeting_id, day, start, end, location=None):
    """This occurrence happens at another time (and place); the rest of the series does not change."""
    try:
        commit_store.override_occurrence(owner, meeting_id, day, start, end, location or None)
    except PlannerError as e:
        return str(e)
    return None


def restore_this(owner, meeting_id, day):
    commit_store.restore_occurrence(owner, meeting_id, day)


def save_series(owner, meeting_id, days, start, end, location="", end_date=None):
    """Change every occurrence of the weekly meeting (the days, the time, the place, the last day)."""
    try:
        commit_store.update_meeting(owner, meeting_id, set(days), start, end, location, end_date)
    except PlannerError as e:
        return str(e)
    return None


def remove_series(owner, meeting_id):
    """Remove the weekly meeting with all its exceptions."""
    commit_store.delete_meeting(owner, meeting_id)


def save_activity(activity_id, name, color, location, busy, in_breaks):
    try:
        commit_store.update_activity(activity_id, name, color, location, busy, in_breaks)
    except PlannerError as e:
        return str(e)
    return None


def occurrence_plan(action, ref, target_day, minutes):
    """A class or an activity dragged on the grid: moved up or down, or its top or bottom edge dragged. Returns what was asked as a dict (owner, meeting id, day, the new start and end), or the
    text of why it can not be done. A repeating class stays on its day: to put it on another day, change the weekly time."""
    try:
        _, owner, mid, day_text = ref.split(":")
        mid, day = int(mid), date.fromisoformat(day_text)
        meeting = commit_store.get_meeting(owner, mid)
    except (ValueError, PlannerError):
        return "That could not be changed."
    exc = commit_store.exception_on(owner, mid, day)
    cur_start = exc.start if exc and exc.kind == "override" else timeutil.parse_hhmm(meeting["start_time"])
    cur_end = exc.end if exc and exc.kind == "override" else timeutil.parse_hhmm(meeting["end_time"])
    clock = lambda m: time(min(m, 24 * 60 - 1) // 60, min(m, 24 * 60 - 1) % 60)
    minutes_of = lambda t: t.hour * 60 + t.minute
    if action == "move":
        if target_day != day:
            return "A class repeats every week. To put it on another day, change its weekly time (click it, then Every Week)."
        length = minutes_of(cur_end) - minutes_of(cur_start)
        start, end = clock(minutes), clock(minutes + length)
    elif action == "resizetop":
        start, end = clock(minutes), cur_end
    else:
        start, end = cur_start, clock(minutes)
    if minutes_of(end) <= minutes_of(start):
        return "The end has to be after the start."
    if (start, end) == (cur_start, cur_end):
        return ""
    return {"owner": owner, "meeting": mid, "day": day, "start": start, "end": end, "weekdays": len([d for d in meeting["days"].split(",") if d != ""])}


def _find_event(event_id):
    with commit_store._conn() as conn:
        row = conn.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if row is None:
        raise PlannerError("That event no longer exists.")
    return commit_store._event_from_row(row, store.get_term())


def switch_term(term_id):
    """Make a term the active one (the Calendar, the planner and the left bars follow it). Returns the day to show: today, or the first day of the term when today is outside it."""
    settings.set_active_term(term_id)
    term = settings.get_active_term()
    if term.get("awake"):                                                      # the wake-up and bedtime chosen for this term
        try:
            store.set_awake(AwakeTimes.uniform(timeutil.parse_hhmm(term["awake"]["wake"]), timeutil.parse_hhmm(term["awake"]["bed"])))
        except (PlannerError, ValueError):
            pass
    today = date.today()
    first, last = date.fromisoformat(term["start"]), date.fromisoformat(term["exam_end"])
    return today if first <= today <= last else first

