"""Personal time (shower, meals), the travel to a class, and the spread of Auto-Plan over the days until a deadline. Pure: no database."""
from datetime import date, time, timedelta

import pytest

from planner import commitments as c
from planner import personal as P
from planner import sessions as S
from planner import tasks as T
from planner import timeutil
from planner.models import AwakeTimes, PlannerConfig, Term

NY = "America/New_York"
TERM = Term(date(2026, 9, 1), date(2026, 12, 8), date(2026, 12, 18), NY)
MON = date(2026, 9, 7)
NOW = timeutil.to_utc(MON, time(9), NY)

THE_USER = (P.Routine("Breakfast", time(8, 30), 60), P.Routine("Lunch", time(13, 30), 60), P.Routine("Dinner", time(20, 0), 90), P.Routine("Shower", time(22, 0), 30))


def at(day, hh=0, mm=0):
    return timeutil.to_utc(day, time(hh, mm), NY)


def local(moment):
    return timeutil.to_local(moment, NY).strftime("%H:%M")


def spans(placed):
    return {r.name: (local(s), local(e)) for r, s, e in placed}


def test_the_routines_stay_where_they_are_wanted_on_a_free_day():
    got = spans(P.place(THE_USER, MON, [], NY))
    assert got == {"Breakfast": ("08:30", "09:30"), "Lunch": ("13:30", "14:30"), "Dinner": ("20:00", "21:30"), "Shower": ("22:00", "22:30")}


def test_a_routine_that_overlaps_a_class_moves_to_the_nearest_gap():
    # a class 13:00-15:00 covers lunch (13:30-14:30): before it lunch would start 12:00 (90 minutes earlier), after it 15:00 (90 minutes later): the earlier one wins a tie
    got = spans(P.place(THE_USER, MON, [(at(MON, 13), at(MON, 15))], NY))
    assert got["Lunch"] == ("12:00", "13:00")
    # a class 13:00-14:00 : lunch only needs to move 30 minutes later
    got = spans(P.place(THE_USER, MON, [(at(MON, 13), at(MON, 14))], NY))
    assert got["Lunch"] == ("14:00", "15:00")
    # a class from 13:50 to 18:00: after it is 4 h away, before it 13:50 - 60 = 12:50 is 40 min away
    got = spans(P.place(THE_USER, MON, [(at(MON, 13, 50), at(MON, 18))], NY))
    assert got["Lunch"] == ("12:50", "13:50")


def test_routines_do_not_overlap_each_other_and_a_routine_with_no_room_is_left_out():
    crowded = [(at(MON, 5), at(MON, 23, 59))]                                   # busy from 05:00 to the end of the day: nothing fits within 3 hours of the wanted times
    assert spans(P.place(THE_USER, MON, crowded, NY)) == {}
    tight = P.place((P.Routine("Dinner", time(20, 0), 90), P.Routine("Shower", time(20, 30), 30)), MON, [], NY)
    by = {r.name: (s, e) for r, s, e in tight}
    assert by["Shower"][0] >= by["Dinner"][1] or by["Shower"][1] <= by["Dinner"][0]


def test_routines_come_from_the_saved_list_and_a_bad_one_is_ignored():
    items = [{"name": "Gym", "start": "07:00", "minutes": 45, "on": True}, {"name": "Off", "start": "10:00", "minutes": 30, "on": False}, {"name": "Bad", "start": "x", "minutes": 30}, {"name": "", "start": "09:00", "minutes": 30}]
    assert P.from_settings(items) == (P.Routine("Gym", time(7, 0), 45),)
    assert [d["name"] for d in P.DEFAULTS] == ["Breakfast", "Lunch", "Dinner", "Shower"] and all(d["minutes"] == 30 for d in P.DEFAULTS)


def test_the_calendar_gets_travel_blocks_around_a_class_and_the_personal_time_around_everything():
    cfg = PlannerConfig(TERM, AwakeTimes.uniform(time(7), time(23)), 30, class_commute=(10, 10), personal=THE_USER)
    series = [c.Series(c.COURSE, 1, "AE 1", (c.Meeting(1, frozenset({0}), time(13), time(14), "Room 1"),))]
    found = c.blocks(cfg, series, [], [], MON, MON)
    kinds = [(b.kind, b.label, local(b.start), local(b.end)) for b in found]
    assert ("commute", "Travel to AE 1", "12:50", "13:00") in kinds and ("commute", "Travel from AE 1", "14:00", "14:10") in kinds
    personal = {k[1]: k[2:] for k in kinds if k[0] == "personal"}
    assert personal["Lunch"] == ("14:10", "15:10")                                      # off the class and its travel, the nearest side (40 minutes later, not 90 earlier)
    assert personal["Breakfast"] == ("08:30", "09:30") and personal["Dinner"] == ("20:00", "21:30") and personal["Shower"] == ("22:00", "22:30")
    none = c.blocks(PlannerConfig(TERM, AwakeTimes.uniform(time(7), time(23)), 30), series, [], [], MON, MON)
    assert [b.kind for b in none] == ["class"]                                          # without the settings nothing is added


def task(id, due, minutes):
    return T.Task(id, f"T{id}", None, "Project", due, minutes, None, "todo", 0)


def test_auto_plan_shares_a_task_over_the_days_until_its_deadline_weekends_included():
    cfg = PlannerConfig(TERM, AwakeTimes.uniform(time(9), time(17)), 30)
    due = at(MON + timedelta(days=13), 17)                                          # the Sunday after next
    pile = S.autoplan(cfg, [task(1, due, 600)], [], [], NOW)                         # as before: the first free days
    assert {timeutil.local_day(ch.start, NY) for ch in pile.add} == {MON, MON + timedelta(days=1)}
    spread = S.autoplan(cfg, [task(1, due, 600)], [], [], NOW, spread=True)
    days = sorted({timeutil.local_day(ch.start, NY) for ch in spread.add})
    assert len(spread.add) == 5 and all(ch.minutes == 120 for ch in spread.add)                      # few long blocks: 10 hours in five blocks of two hours ...
    assert days[0] == MON and days[-1] > MON + timedelta(days=7) and len(days) == 5                    # ... on five days spread toward the deadline
    assert any(d.weekday() >= 5 for d in days) and sum(ch.minutes for ch in spread.add) == 600
    assert all(ch.end <= due for ch in spread.add)
    short = S.autoplan(cfg, [task(1, due, 600)], [], [], NOW, spread=True, block=240)
    assert len(short.add) == 3 and sum(ch.minutes for ch in short.add) == 600                         # a longer preferred block: fewer blocks
    no_weekend = PlannerConfig(TERM, AwakeTimes.uniform(time(9), time(17)), 30, weekends=False)
    r = S.autoplan(no_weekend, [task(1, due, 600)], [], [], NOW, spread=True)
    assert all(timeutil.local_day(ch.start, NY).weekday() < 5 for ch in r.add) and sum(ch.minutes for ch in r.add) == 600


def test_the_settings_for_personal_time_and_class_travel_round_trip(fresh_data):
    from core import settings
    from planner import store
    settings.set_personal_time([])
    assert settings.get_personal_time() == []
    settings.set_class_commute(0, 0)
    assert settings.get_class_commute() == (0, 0)
    settings.set_personal_time([{"name": "Shower", "start": "22:00", "minutes": 30, "on": True}])
    settings.set_class_commute(10, 15)
    cfg = store.load_config()
    assert cfg.class_commute == (10, 15) and cfg.personal == (P.Routine("Shower", time(22, 0), 30),)
    assert settings.get_planner_spread() is False                                     # the tests start with the first-free-days plan
    settings.set_planner_spread(True)
    assert settings.get_planner_spread() is True


def test_a_meal_in_the_middle_of_a_study_session_splits_it_in_two():
    cfg_min = 30
    meal = c.Block(at(MON, 13, 30), at(MON, 14, 30), "personal", "Lunch", True)
    session = S.Session(1, 5, at(MON, 9, 30), at(MON, 17), S.MANUAL)
    other = S.Session(2, 5, at(MON, 10), at(MON, 11), S.MANUAL)                                  # not near a meal
    (found,) = S.split_around([session, other], [meal], cfg_min, NOW)
    assert found[0].id == 1 and found[1] == [(at(MON, 9, 30), at(MON, 13, 30)), (at(MON, 14, 30), at(MON, 17))]
    # a piece shorter than a block is dropped, a session inside a meal goes, a finished one is left alone
    short = S.Session(3, 5, at(MON, 13, 40), at(MON, 15), S.AUTO)                               # 14:30-15:00 is 30 min: kept
    tiny = S.Session(4, 5, at(MON, 13, 40), at(MON, 14, 40), S.AUTO)                            # 14:30-14:40 is too short
    inside = S.Session(5, 5, at(MON, 13, 40), at(MON, 14, 10), S.AUTO)
    done = S.Session(6, 5, at(MON, 8), at(MON, 9), S.AUTO)
    res = {s.id: p for s, p in S.split_around([short, tiny, inside, done], [meal], cfg_min, NOW + timedelta(hours=1))}
    assert res == {3: [(at(MON, 14, 30), at(MON, 15))], 4: [], 5: []}
    # a session over a meal is no placement problem any more
    cfg = PlannerConfig(TERM, AwakeTimes.uniform(time(7), time(23)), 30)
    assert not [p for p in S.placement_problems(cfg, at(MON, 13), at(MON, 15), [meal], []) if p.kind == "busy"]


def test_the_stored_sessions_are_split_around_the_personal_time(fresh_data):
    from core import crud, settings
    from planner import service, session_store as ss, store, task_store as ts
    store.set_timezone(NY)
    store.set_term_dates(date(2026, 9, 1), date(2026, 12, 8), date(2026, 12, 18))
    store.set_awake(AwakeTimes.uniform(time(7), time(23)))
    store.set_min_block(30)
    settings.set_personal_time([{"name": "Lunch", "start": "13:30", "minutes": 60, "on": True}])
    cid = crud.add_course("AE 1", "A", "Fall 2026", 0, "Active")
    task_id = ts.add_task("Final Exam", cid, "Exam", at(MON + timedelta(days=2), 17), 600)
    sid = ss.add_session(task_id, at(MON, 9, 30), at(MON, 17), source=S.MANUAL, force=True, now=NOW)
    assert service.split_around_personal(NOW) == 1
    got = sorted((timeutil.to_local(s.start, NY).strftime("%H:%M"), timeutil.to_local(s.end, NY).strftime("%H:%M"), s.source) for s in ss.list_sessions())
    assert got == [("09:30", "13:30", "manual"), ("14:30", "17:00", "manual")]
    assert service.split_around_personal(NOW) == 0                                                # a second time nothing is left to split


def test_homework_starts_as_early_as_possible_in_long_blocks_while_other_work_is_spread():
    cfg = PlannerConfig(TERM, AwakeTimes.uniform(time(9), time(17)), 30)
    due = at(MON + timedelta(days=13), 17)
    hw = T.Task(1, "HW 5", None, "Homework", due, 300, None, "todo", 0)
    exam = T.Task(2, "Midterm", None, "Exam", due, 600, None, "todo", 0)
    r = S.autoplan(cfg, [hw, exam], [], [], NOW, spread=True)
    mine = [ch for ch in r.add if ch.task_id == 1]
    assert [m.minutes for m in mine] == [150, 150] and timeutil.local_day(mine[0].start, NY) == MON and timeutil.to_local(mine[0].start, NY).hour == 9        # the first morning; a session is never longer than 3 hours: two with a break
    other = [ch for ch in r.add if ch.task_id == 2]
    assert len(other) == 5 and len({timeutil.local_day(ch.start, NY) for ch in other}) == 5                                    # the exam is spread
    # a free morning of two hours is long enough for a block: the work starts there, the rest follows in one block the next day
    wall = [c.Block(at(MON, 11), at(MON, 17), "class", "Class", True)]
    r2 = S.autoplan(cfg, [hw], wall, [], NOW, spread=True)
    assert [(timeutil.local_day(ch.start, NY), ch.minutes) for ch in r2.add] == [(MON, 120), (MON + timedelta(days=1), 180)]
    # a gap shorter than a block is not used while a day with a whole block comes soon after
    wall = [c.Block(at(MON, 10), at(MON, 17), "class", "Class", True)]
    r3 = S.autoplan(cfg, [hw], wall, [], NOW, spread=True)
    assert [(timeutil.local_day(ch.start, NY), ch.minutes) for ch in r3.add] == [(MON + timedelta(days=1), 150), (MON + timedelta(days=1), 150)]
