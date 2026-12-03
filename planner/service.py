"""The planner as the app uses it: reads the saved setup, commitments, tasks and sessions, and returns the cushion report. The logic itself is in
planner.freetime and planner.sessions (pure). Every change to the sessions returns the new cushion report, so a screen always shows the right numbers."""
from datetime import datetime, timezone

from core import settings
from study import quizeffort

from .models import PlannerError
from . import commit_store, freetime, session_store, sessions as S, store, task_store, timeutil, track_store


def _now(now):
    return now or datetime.now(timezone.utc)


def cushion_report(now=None, planned=None):
    """The CushionReport for `now` (a UTC datetime; the clock when omitted): free time from today to the last deadline of the unfinished tasks (study
    sessions already planned are taken out of it and count as work for their task), the cushion of each task, and the timeline."""
    now = _now(now)
    config = store.load_config()
    tasks = task_store.list_tasks(include_done=False)
    dated = [t for t in tasks if t.due is not None]
    if not dated:
        return freetime.CushionReport((), (), False)
    tz = config.term.zone
    first = timeutil.local_day(now, tz)
    last = max(first, S.planning_last_day(config, dated, now))
    blocks = commit_store.commitments(first, last)
    return freetime.report(config, tasks, blocks, session_store.list_sessions() if planned is None else planned, now)


def free_time(first, last, now=None, planned=None, personal=False):
    """The free study intervals (UTC pairs) of the local days first..last from the saved setup (planned sessions are taken out)."""
    config = store.load_config()
    return freetime.free_intervals(config, commit_store.commitments(first, last), session_store.list_sessions() if planned is None else planned, first, last, now, personal)


def _effort(tasks, config, now):
    """{task id: factor} of the time Auto-Plan plans for each open task compared to its estimate: the quiz results of the course and how much of the course an exam covers (study/quizeffort.py)."""
    from core import crud
    term = config.term
    events = crud.list_events(term.start.isoformat(), term.exams_end.isoformat())
    tz = config.term.zone
    from study import examprep
    return quizeffort.task_factors([t for t in tasks if not t.is_done], events, quizeffort.course_factors(), lambda t: timeutil.local_day(t.due, tz) if t.due else None,
                                   lambda ev: examprep.plan_factor(examprep.exam_status(ev)))           # an exam with its scope set: the quizzes of what it covers


def _blocks(tasks, config, now):
    """The length of the study blocks of each open task: {task id: minutes} when the app chooses it (the kind of work, the quiz results of the course, the days that are left), else the
    preferred block for all."""
    preferred = settings.get_planner_block()
    if not settings.get_planner_auto_block():
        return preferred
    from core import crud
    from study import studyfocus
    tz = config.term.zone
    today = timeutil.local_day(now, tz)
    averages, out = {}, {}
    for t in tasks:
        if t.is_done:
            continue
        if t.course_id is not None and t.course_id not in averages:
            averages[t.course_id] = quizeffort.average_unaided(crud.quiz_stats(t.course_id))
        days = max(1, (timeutil.local_day(t.due, tz) - today).days) if t.due is not None and t.due > now else None
        out[t.id] = studyfocus.block_minutes(t.category, preferred, averages.get(t.course_id), t.remaining_minutes, days)
    return out


_FOCUS = {"key": None, "at": 0.0, "value": {}}


def session_focus(sessions, now=None):
    """{(task id, start): what to do in that session} for the sessions (stored ones and suggestions) of the open exam and quiz tasks: the chapters and homework to review, weakest first
    (study/studyfocus.py)."""
    import time
    key = tuple(sorted((s.task_id, s.start) for s in sessions))
    if _FOCUS["key"] == key and time.monotonic() - _FOCUS["at"] < 30:                   # the calendar draws again and again: the same sessions get the same lines for half a minute
        return _FOCUS["value"]
    from core import crud
    from study import studyfocus
    config = store.load_config()
    term, tz = config.term, config.term.zone
    tasks = task_store.list_tasks(include_done=False)
    events = crud.list_events(term.start.isoformat(), term.exams_end.isoformat())
    value = studyfocus.focus_map(tasks, list(sessions), events, lambda t: timeutil.local_day(t.due, tz) if t.due else None)
    _FOCUS.update(key=key, at=time.monotonic(), value=value)
    return value


def suggest_plan(now=None, include_undated=False, earliest=None):
    """What Auto-Plan suggests: the study sessions that the unfinished tasks still need, placed around everything on the calendar (nothing on the calendar is changed or replaced, and nothing is
    saved: the student accepts the sessions they want with `accept_sessions`). Returns the PlanResult (its `add` are the suggested sessions)."""
    now = _now(now)
    session_store.clear_finished(now)                                        # a homework or exam finished early: its sessions that have not started are freed
    split_around_personal(now)
    config = store.load_config()
    tasks = task_store.list_tasks(include_done=False)
    tz = config.term.zone
    first = timeutil.local_day(max(now, earliest) if earliest else now, tz)
    open_tasks = [t for t in tasks if t.due is not None or include_undated]
    last = S.planning_last_day(config, open_tasks, now)
    blocks = commit_store.commitments(first, max(first, last))
    effort = _effort(tasks, config, now) if settings.get_planner_quiz_effort() else None
    return S.autoplan(config, tasks, blocks, session_store.list_sessions(), now, include_undated, earliest, effort, settings.get_planner_spread(), _blocks(tasks, config, now), keep_existing=True)


def current_suggestions(chunks, now=None):
    """The suggested sessions (`Chunk`s) that still make sense, in order: not over yet, the task still open, and nothing on the calendar now in their way (a class, an event, a session, a day that
    is off). The student is never rushed: a suggestion stays until it is ticked, thrown away or its time has passed, and one that no longer fits is dropped quietly."""
    now = _now(now)
    chunks = [c for c in chunks if c.end > now]
    if not chunks:
        return []
    config = store.load_config()
    tz = config.term.zone
    first = timeutil.local_day(min(c.start for c in chunks), tz)
    last = timeutil.local_day(max(c.end for c in chunks), tz)
    blocks = commit_store.commitments(first, last)
    taken = list(session_store.list_sessions())
    out = []
    for c in sorted(chunks, key=lambda c: (c.start, c.task_id)):
        try:
            task = task_store.get_task(c.task_id)
        except PlannerError:                                                 # the task was deleted
            continue
        if task.is_done:
            continue
        if any(p.kind in ("session", "busy", "term", "break", "weekend", "time") for p in S.placement_problems(config, c.start, c.end, blocks, taken, task.personal)):
            continue
        out.append(c)
        taken.append(c)                                                      # two suggestions must not overlap each other either
    return out


def accept_sessions(chunks, now=None):
    """Put the accepted suggested sessions (`Chunk`s of a PlanResult) on the calendar. Returns the new CushionReport."""
    now = _now(now)
    session_store.apply_plan(S.PlanResult(tuple(chunks), (), (), ()), now)
    return cushion_report(now)


def auto_plan(now=None, include_undated=False, earliest=None):
    """Plan study sessions for the unfinished tasks (see planner.sessions.autoplan) and save the plan. Returns (PlanResult, CushionReport)."""
    now = _now(now)
    session_store.clear_finished(now)                                        # a homework or exam finished early: its sessions that have not started are freed
    split_around_personal(now)
    config = store.load_config()
    tasks = task_store.list_tasks(include_done=False)
    tz = config.term.zone
    first = timeutil.local_day(max(now, earliest) if earliest else now, tz)
    open_tasks = [t for t in tasks if t.due is not None or include_undated]
    last = S.planning_last_day(config, open_tasks, now)
    blocks = commit_store.commitments(first, max(first, last))
    effort = _effort(tasks, config, now) if settings.get_planner_quiz_effort() else None
    result = S.autoplan(config, tasks, blocks, session_store.list_sessions(), now, include_undated, earliest, effort, settings.get_planner_spread(), _blocks(tasks, config, now))
    session_store.apply_plan(result, now)
    return result, cushion_report(now)


def add_session(task_id, start, end, force=False, now=None):
    """A manual session. Returns (session id, new CushionReport)."""
    sid = session_store.add_session(task_id, start, end, S.MANUAL, force, now)
    return sid, cushion_report(now)


def update_session(session_id, start, end, force=False, now=None):
    session_store.update_session(session_id, start, end, force)
    return cushion_report(now)


def move_session(session_id, new_start, force=False, now=None):
    session_store.move_session(session_id, new_start, force)
    return cushion_report(now)


def resize_session(session_id, minutes=None, new_end=None, force=False, now=None):
    session_store.resize_session(session_id, minutes, new_end, force)
    return cushion_report(now)


def delete_session(session_id, now=None):
    session_store.delete_session(session_id)
    return cushion_report(now)


def clear_auto_plan(now=None):
    """Remove the sessions of the last Auto-Plan that have not started (the student's own sessions stay). Returns (how many, new CushionReport)."""
    removed = session_store.clear_auto(_now(now))
    return removed, cushion_report(now)


def split_around_personal(now=None):
    """A meal or a shower in the middle of a study session splits the session in two (the Calendar calls this when it draws, and Auto-Plan before it plans). Returns how many were split."""
    now = _now(now)
    config = store.load_config()
    if not config.personal:
        return 0
    open_sessions = [s for s in session_store.list_sessions() if s.end > now]
    if not open_sessions:
        return 0
    tz = config.term.zone
    first = timeutil.local_day(min(s.start for s in open_sessions), tz)
    last = timeutil.local_day(max(s.end for s in open_sessions), tz)
    personal = [b for b in commit_store.commitments(first, last) if b.kind == "personal"]
    changes = S.split_around(open_sessions, personal, config.min_block_minutes, now)
    return session_store.apply_split(changes, now) if changes else 0


def unplan_task(task_id, now=None, include_past=False):
    """Remove a task's sessions that have not started. Returns (how many, new CushionReport)."""
    removed = session_store.unplan_task(task_id, _now(now), include_past)
    return removed, cushion_report(now)


# ---------- tracking: the study timer and the time logs (each returns the new cushion, because logged time is work done) ----------
def start_timer(task_id, session_id=None, now=None):
    track_store.start_timer(task_id, session_id, now)


def stop_timer(now=None):
    """Stop the timer and log the time. Returns (StopResult, CushionReport)."""
    result = track_store.stop_timer(now)
    return result, cushion_report(now)


def cancel_timer():
    track_store.cancel_timer()


def log_time(task_id, minutes, session_id=None, now=None):
    """Log time by hand. Returns (log id, CushionReport)."""
    log_id = track_store.log_time(task_id, minutes, session_id, None, now)
    return log_id, cushion_report(now)


def delete_log(log_id, now=None):
    track_store.delete_log(log_id)
    return cushion_report(now)
