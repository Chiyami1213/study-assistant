"""Study sessions of the study planner: the blocks of time set aside for a task, placed by the auto-planner or by hand. Pure: no database, no UI.

- Session: a task, a start and an end (UTC) and where it came from ("auto" or "manual").
- placement_problems(): what is wrong with putting a session somewhere (outside the term or in a break, over another session, outside the awake hours,
  over a class or event, shorter than the minimum block). Some problems are hard (never allowed), some soft (allowed when the user insists).
- autoplan(): fills the free time earliest-deadline-first, from the start-ahead date, in pieces no shorter than the minimum block, splitting a task across
  sessions when it has to. The same input always gives the same plan."""
from dataclasses import dataclass
from datetime import datetime, timedelta

from study import quizeffort

from . import freetime, timeutil
from .models import PlannerError

AUTO, MANUAL = "auto", "manual"


@dataclass(frozen=True)
class Session:
    id: int
    task_id: int
    start: datetime
    end: datetime
    source: str = MANUAL

    def __post_init__(self):
        if self.start.tzinfo is None or self.end.tzinfo is None:
            raise PlannerError("A session's times have to be UTC moments.")
        if self.end <= self.start:
            raise PlannerError("A study session has to end after it starts.")
        if self.source not in (AUTO, MANUAL):
            raise PlannerError("A session is placed automatically or by hand.")

    @property
    def minutes(self):
        return int((self.end - self.start).total_seconds() // 60)

    def overlaps(self, start, end):
        return self.start < end and start < self.end


@dataclass(frozen=True)
class Problem:
    kind: str                # "term", "break", "session", "awake", "busy", "short"
    message: str
    hard: bool               # a hard problem can not be overridden


def placement_problems(config, start, end, blocks, other_sessions, personal=False):
    """Everything that is wrong with a session from start to end (UTC): a list of Problems, hard ones first; empty when it fits.
    `blocks`: the commitments around it; `other_sessions`: the sessions it must not overlap (leave the session being moved out of it)."""
    tz = config.term.zone
    out = []
    if end <= start:
        return [Problem("time", "A study session has to end after it starts.", True)]
    day = timeutil.local_day(start, tz)
    end_day = timeutil.local_day(end - timedelta(seconds=1), tz)
    if not personal and not config.term.in_term(day):
        out.append(Problem("term", "That day is outside the term (only personal tasks can be planned there).", True))
    elif not personal and config.term.break_on(day) and not config.breaks:
        out.append(Problem("break", f"That day is in {config.term.break_on(day).name}: schoolwork is not planned in a break (a personal task can be).", True))
    if not personal and not config.weekends and day.weekday() >= 5 and config.term.in_term(day):
        out.append(Problem("weekend", "That day is a weekend: schoolwork is not planned on weekends (a personal task can be; Study Planner settings can allow it).", True))
    for s in other_sessions:
        if s.overlaps(start, end):
            out.append(Problem("session", "It overlaps another study session.", True))
            break
    window = config.awake_window(day) if personal else (config.awake_interval(day) if config.planning_day(day) else None)
    if window is not None and (day != end_day or start < window[0] or end > window[1]):
        out.append(Problem("awake", "Part of it is outside your awake hours.", False))
    for b in blocks:
        if b.busy and b.kind != "personal" and b.start < end and start < b.end:               # a meal or a shower splits a session in two (split_around), it is not a problem
            out.append(Problem("busy", f"It overlaps {b.label}.", False))
    if int((end - start).total_seconds() // 60) < config.min_block_minutes:
        out.append(Problem("short", f"It is shorter than the minimum block of {config.min_block_minutes} minutes.", False))
    out.sort(key=lambda p: not p.hard)
    return out


# ---------------------------------------------------------------- the auto-planner
@dataclass(frozen=True)
class Chunk:
    task_id: int
    start: datetime
    end: datetime

    @property
    def minutes(self):
        return int((self.end - self.start).total_seconds() // 60)

    def overlaps(self, start, end):
        return self.start < end and start < self.end


@dataclass(frozen=True)
class PlanResult:
    add: tuple                   # Chunks to create, in time order
    remove: tuple                # ids of the automatic sessions that are replaced
    unplaced: tuple              # (task id, minutes that did not fit), by task id
    late: tuple                  # ids of overdue tasks (placed as soon as there is room)
    extra: tuple = ()            # (task id, minutes more or less than the estimate) where quiz results changed the time planned

    def unplaced_of(self, task_id):
        return dict(self.unplaced).get(task_id, 0)

    @property
    def complete(self):
        return not self.unplaced


def split_around(sessions, personal_blocks, min_block, now):
    """A meal or a shower in the middle of a study session splits it in two. For the sessions that have not ended and overlap personal time: [(session, [(start, end) pieces])], the pieces being
    what is left of the session outside the personal time (a piece shorter than the minimum block is dropped; no piece left means the session goes). Sessions that touch none are not listed."""
    out = []
    minimum = timedelta(minutes=min_block)
    for s in sessions:
        if s.end <= now:
            continue
        hits = sorted((b.start, b.end) for b in personal_blocks if b.start < s.end and s.start < b.end)
        if not hits:
            continue
        pieces, cursor = [], s.start
        for hs, he in hits:
            if hs > cursor:
                pieces.append((cursor, min(hs, s.end)))
            cursor = max(cursor, he)
        if cursor < s.end:
            pieces.append((cursor, s.end))
        out.append((s, [(a, b) for a, b in pieces if b - a >= minimum]))
    return out


def _place(candidates, remaining, minimum):
    """Fit `remaining` minutes into the free pieces (earliest first). Every session is at least `minimum` minutes, except for a task that needs less than that in
    all. A piece that is too short for the rest is used whole when the rest is still at least the minimum, else only as much as leaves a minimum-sized rest;
    when the task cannot be split into two sessions of at least the minimum, the piece is skipped. Returns (chunks as (start, minutes), minutes left)."""
    chunks = []
    for s, e in candidates:
        if remaining <= 0:
            break
        piece = int((e - s).total_seconds() // 60)
        if remaining < minimum:
            take = remaining
        elif piece >= remaining:
            take = remaining
        elif remaining - piece >= minimum:
            take = piece
        elif remaining >= 2 * minimum:
            take = remaining - minimum
        else:
            continue
        chunks.append((s, take))
        remaining -= take
    return chunks, remaining


MAX_SESSION = 180                 # minutes: one study session is never longer (a longer stretch is cut in equal parts with a short break between them)
BREAK_MINUTES = 15


def _split_long(chunks, candidates, cap=MAX_SESSION):
    """Cut a chunk longer than `cap` (`MAX_SESSION`, or the preferred block when that is longer) into equal parts of at most that, with `BREAK_MINUTES` between them when the free piece it lies in is long enough (else side by side).
    `chunks`: [(start, minutes)]; `candidates`: the free pieces. Returns the same kind of list."""
    out = []
    for s, m in chunks:
        if m <= cap:
            out.append((s, m))
            continue
        n = -(-m // cap)
        part = -(-(m // n) // 5) * 5
        sizes = [part] * (n - 1) + [m - part * (n - 1)]
        if sizes[-1] <= 0:
            sizes = [m // n] * (n - 1) + [m - (m // n) * (n - 1)]
        span = timedelta(minutes=m + BREAK_MINUTES * (n - 1))
        gap = timedelta(minutes=BREAK_MINUTES) if any(a <= s and s + span <= b for a, b in candidates) else timedelta(0)
        cursor = s
        for size in sizes:
            out.append((cursor, size))
            cursor += timedelta(minutes=size) + gap
    return out


def _fits(chunks, pool):
    """Do the chunks [(start, minutes)] lie in the free pieces `pool` without overlapping each other?"""
    spans = sorted((s, s + timedelta(minutes=m)) for s, m in chunks)
    if any(b[0] < a[1] for a, b in zip(spans, spans[1:])):
        return False
    return all(any(lo <= a and b <= hi for lo, hi in pool) for a, b in spans)


EARLY = ("Homework",)                    # work that is started as early as there is room, in long blocks, and not spread toward the deadline


def _place_early(candidates, need, minimum, block):
    """Start as early as possible, with few blocks: the earliest free pieces that are long enough for a whole block (`block` minutes, or all that is needed when that is less), then, for what is
    left, any free piece. Returns (chunks as (start, minutes), minutes left)."""
    want = min(need, max(block, minimum))
    big = [(s, e) for s, e in candidates if e - s >= timedelta(minutes=want)]
    chunks, left = _place(big, need, minimum)
    if left > 0:
        used = [(s, s + timedelta(minutes=m)) for s, m in chunks]
        rest = [(s, e) for s, e in freetime.subtract(candidates, used) if e - s >= timedelta(minutes=minimum)]
        more, left = _place(rest, left, minimum)
        chunks += more
    chunks.sort()
    return chunks, left


def _place_spread(candidates, need, minimum, tz, block=120, load=None):
    """Share `need` minutes over the days of the free pieces in as few, as long blocks as possible: about `block` minutes each (the time is cut into equal blocks of that size or a little more), on days
    spread evenly from the first free day toward the deadline, and each block in one piece of free time when one is long enough. What does not fit in that way is placed earliest-first in the
    time that is left. Returns (chunks as (start, minutes), minutes left).
    `load` ({local day: minutes already planned that day}; the caller adds what is placed): each block goes to the day of its share of the window that has the least planned already, so that the days are loaded
    evenly (not every task piling its first block on the first free day)."""
    load = {} if load is None else load
    days = {}
    for s, e in candidates:
        days.setdefault(timeutil.local_day(s, tz), []).append((s, e))
    ordered = sorted(days)
    if len(ordered) < 2 or need < 2 * max(minimum, 1):
        return _place(candidates, need, minimum)
    blocks = max(1, -(-need // max(block, minimum)))                    # how many blocks
    blocks = min(blocks, len(ordered))
    size = max(minimum, -(-need // blocks // 5) * 5)                    # the length of each (the last one takes what is left)
    chunks, remaining = [], need
    n = len(ordered)
    for k in range(blocks):
        if remaining <= 0:
            break
        want = remaining if k == blocks - 1 else min(size, remaining)
        share = ordered[(k * n) // blocks:max((k * n) // blocks + 1, ((k + 1) * n) // blocks)]       # the days of this block's part of the window

        def holds(day):
            return any(e - s >= timedelta(minutes=want) for s, e in days[day])
        day = min(share, key=lambda d: (not holds(d), load.get(d, 0), d))                              # a day that can hold the block, the least loaded, the earliest
        whole = [(s, e) for s, e in days[day] if e - s >= timedelta(minutes=want)]
        if whole:                                                       # one piece of free time that holds the whole block
            chunks.append((whole[0][0], want))
            remaining -= want
            load[day] = load.get(day, 0) + want
            days[day] = [(a, b) for a, b in freetime.subtract(days[day], [(whole[0][0], whole[0][0] + timedelta(minutes=want))]) if b - a >= timedelta(minutes=minimum)]
            continue
        got, left = _place(days[day], want, minimum)
        chunks.extend(got)
        remaining -= want - left
        load[day] = load.get(day, 0) + want - left
        used = [(a, a + timedelta(minutes=m)) for a, m in got]
        days[day] = [(a, b) for a, b in freetime.subtract(days[day], used) if b - a >= timedelta(minutes=minimum)]
    if remaining > 0:
        used = [(s, s + timedelta(minutes=m)) for s, m in chunks]
        rest = [(s, e) for s, e in freetime.subtract(candidates, used) if e - s >= timedelta(minutes=minimum)]
        more, remaining = _place(rest, remaining, minimum)
        chunks.extend(more)
    chunks.sort()
    return chunks, remaining


def planning_last_day(config, work, now):
    """The last local day the planner has to look at for these tasks: the latest school deadline (inside the term), the latest personal deadline (any day), or the end of
    the term when a task is overdue or has no due date."""
    tz = config.term.zone
    first = timeutil.local_day(now, tz)
    term_end = config.term.exams_end
    school = [timeutil.local_day(t.due, tz) for t in work if t.due is not None and not t.is_overdue(now) and not t.personal]
    personal = [timeutil.local_day(t.due, tz) for t in work if t.due is not None and not t.is_overdue(now) and t.personal]
    base = term_end if any(t.due is None or t.is_overdue(now) for t in work) else (min(max(school), term_end) if school else first)
    return max(first, base, max(personal) if personal else first)


def autoplan(config, tasks, blocks, sessions, now, include_undated=False, earliest=None, effort=None, spread=False, block=120, keep_existing=False):
    """Plan study sessions for the unfinished tasks with a due date (earliest deadline first, ties by id).
    - The automatic sessions that have not started are replaced; manual sessions, and any session already begun, stay and count as planned time.
    - A task is planned from its start-ahead date (or now) to its deadline; an overdue task is placed as soon as there is room (reported in `late`).
    - What a task still needs is its remaining time minus what its kept sessions already cover before its deadline.
    - With include_undated, tasks without a due date are planned after all the others, anywhere before the term ends.
    - With `spread`, the time of a task with a deadline is shared over the days from its start to its deadline (weekends too when they are on), not piled into the first free days, in as few blocks as
      possible: about `block` minutes each (a long block, so that the topic is not switched all the time). Homework (`EARLY`) is not spread: it starts as early as there is room.
    - `block` may be {task id: minutes} (study/studyfocus.block_minutes: an exam is reviewed in shorter blocks than homework is worked on); a task not in it gets 120.
    - `effort` ({task id: factor}; see study/quizeffort.py): the time still needed by that task is multiplied by it (the quiz results of its course, and an exam that covers only part of the course, say it needs more or less time).
    - With `keep_existing` nothing is replaced: every session on the calendar stays and counts as planned time, and the result only adds (a suggestion that the student accepts).
    - With `earliest` (a later moment than now: the week on show in the Calendar), nothing is planned or replaced before it, and a task due before it is left as it is."""
    tz = config.term.zone
    minimum = config.min_block_minutes
    start = max(now, earliest) if earliest else now
    work = [t for t in tasks if not t.is_done and (t.due is not None or include_undated)]
    if start > now:                                                    # the week on show: a task due before it is left as it is, the others are planned again from the start of that week
        work = [t for t in work if t.due is None or t.is_overdue(now) or t.due > start]
        replace = {t.id for t in work}
        remove = tuple(sorted(s.id for s in sessions if s.source == AUTO and s.start >= start and s.task_id in replace))          # what lies before the week on show stays
    else:
        remove = tuple(sorted(s.id for s in sessions if s.source == AUTO and s.start >= now))
    if keep_existing:
        remove = ()
    kept = [s for s in sessions if s.id not in set(remove)]
    work.sort(key=lambda t: (t.due is None, t.due or now, t.id))
    if not work:
        return PlanResult((), remove, (), ())
    first = timeutil.local_day(start, tz)
    term_end = config.term.exams_end
    last = planning_last_day(config, work, now)
    pool = freetime.free_intervals(config, blocks, kept, first, max(first, last), start, personal=True)             # every day; school tasks are cut to the term below
    school_days = freetime.merge(freetime.awake_intervals(config, first, max(first, last), personal=False))
    horizon = timeutil.day_bounds_utc(term_end, tz)[1]
    add, unplaced, late, extra = [], [], [], []
    load = {}                                                              # minutes of study planned on each local day so far (the sessions that stay, then each task as it is placed)
    for k in kept:
        if k.end > start:
            load[timeutil.local_day(k.start, tz)] = load.get(timeutil.local_day(k.start, tz), 0) + int((k.end - k.start).total_seconds() // 60)
    for t in work:
        overdue = t.is_overdue(now)
        lo = freetime._release(t, now, tz)
        hi = horizon if (t.due is None or overdue) else t.due
        if overdue:
            late.append(t.id)
        wanted = t.remaining_minutes
        if effort and effort.get(t.id, 1.0) != 1.0 and wanted:
            wanted = quizeffort.adjust(wanted, effort[t.id])
            if wanted != t.remaining_minutes:
                extra.append((t.id, wanted - t.remaining_minutes))
        need = max(0, wanted - freetime.planned_minutes(kept, t.id, lo, hi))
        if need == 0:
            continue
        usable = pool if t.personal else [(s, e) for s, e in freetime.intersect(pool, school_days)]
        candidates = [(max(s, lo, start), min(e, hi)) for s, e in usable]
        candidates = [(s, e) for s, e in candidates if e - s >= timedelta(minutes=minimum)]
        size = block.get(t.id, 120) if isinstance(block, dict) else block
        if spread and t.due is not None and not overdue and t.category in EARLY:
            chunks, left = _place_early(candidates, need, minimum, size)             # homework: begin as early as possible
        elif spread and t.due is not None and not overdue:
            chunks, left = _place_spread(candidates, need, minimum, tz, size, dict(load))
        else:
            chunks, left = _place(candidates, need, minimum)
        if spread:
            cut = _split_long(chunks, candidates, max(MAX_SESSION, size))
            if _fits(cut, pool):                                           # the breaks made between the parts must not run into another block of the same task
                chunks = cut
        placed = [(s, s + timedelta(minutes=m)) for s, m in chunks]
        for a, b in placed:
            load[timeutil.local_day(a, tz)] = load.get(timeutil.local_day(a, tz), 0) + int((b - a).total_seconds() // 60)
        add.extend(Chunk(t.id, s, e) for s, e in placed)
        if placed:
            pool = [(s, e) for s, e in freetime.subtract(pool, placed) if e - s >= timedelta(minutes=minimum)]
        if left > 0:
            unplaced.append((t.id, left))
    add.sort(key=lambda c: (c.start, c.task_id))
    return PlanResult(tuple(add), remove, tuple(sorted(unplaced)), tuple(sorted(late)), tuple(sorted(extra)))
