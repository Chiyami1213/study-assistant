"""Personal time: the things of every day that are not school (a shower, breakfast, lunch, dinner ...). Pure: no database, no UI.

A Routine is a name, the time of day the student likes to do it, and how long it takes. On each day it becomes a busy block on the calendar, so Auto-Plan and the free time leave it alone.
When a routine would overlap a class, an activity, an event or the travel to one, it is moved the shortest distance to the nearest gap that is long enough (before or after, whichever is closer),
and it is left out of that day when there is no such gap within `MAX_SHIFT_MINUTES` of the wanted time."""
from dataclasses import dataclass
from datetime import time, timedelta

from . import timeutil

MAX_SHIFT_MINUTES = 180

# what a new student starts with: each takes 30 minutes
DEFAULTS = (
    {"name": "Breakfast", "start": "08:00", "minutes": 30, "on": True},
    {"name": "Lunch", "start": "12:30", "minutes": 30, "on": True},
    {"name": "Dinner", "start": "18:30", "minutes": 30, "on": True},
    {"name": "Shower", "start": "21:30", "minutes": 30, "on": True},
)


@dataclass(frozen=True)
class Routine:
    name: str
    start: time
    minutes: int

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("A personal time needs a name.")
        if not 5 <= self.minutes <= 600:
            raise ValueError(f"{self.name}: the length must be between 5 minutes and 10 hours.")


def from_settings(items):
    """The Routines of the saved list (the ones that are on and valid)."""
    out = []
    for it in items or ():
        if not it.get("on", True):
            continue
        try:
            out.append(Routine(str(it["name"]).strip(), timeutil.parse_hhmm(it["start"]), int(it["minutes"])))
        except (KeyError, ValueError, TypeError):
            continue
    return tuple(out)


def _merge(intervals):
    out = []
    for s, e in sorted(intervals):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def place(routines, day, busy, tz):
    """[(routine, start, end)] (UTC) for one local day. `busy`: (start, end) UTC intervals that a routine must not overlap (classes, activities, events, travel). Routines are placed
    in the order of their wanted time; a placed routine is an obstacle for the next one."""
    day_lo, day_hi = timeutil.day_bounds_utc(day, tz)
    taken = _merge([(max(s, day_lo), min(e, day_hi)) for s, e in busy if e > day_lo and s < day_hi])
    placed = []
    for r in sorted(routines, key=lambda r: (r.start, r.name)):
        length = timedelta(minutes=r.minutes)
        want = timeutil.to_utc(day, r.start, tz)
        gaps, cursor = [], day_lo
        for s, e in taken:
            if s > cursor:
                gaps.append((cursor, s))
            cursor = max(cursor, e)
        if cursor < day_hi:
            gaps.append((cursor, day_hi))
        best = None
        for g_lo, g_hi in gaps:
            if g_hi - g_lo < length:
                continue
            start = min(max(want, g_lo), g_hi - length)                        # the point of the gap closest to the wanted time
            cost = abs(start - want)
            if best is None or cost < best[0]:
                best = (cost, start)
        if best is None or best[0] > timedelta(minutes=MAX_SHIFT_MINUTES):
            continue
        start = best[1]
        placed.append((r, start, start + length))
        taken = _merge(taken + [(start, start + length)])
    return placed
