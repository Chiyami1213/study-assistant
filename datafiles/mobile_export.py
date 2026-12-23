"""Export for Phone: one zip the phone app (`mobile/`) reads, with what it shows offline: the courses, their homework, exams and grades, the HTML study guides (ready to show, with their
highlights), the PDFs, the questions of every quiz, the past quiz scores, the schedule of the term and the tasks. PURE (no Qt): Settings > Backup only asks where and what, then calls `export`.

The phone never runs Python: everything it needs is worked out here, with the same modules the desktop pages use. A section that cannot be read (a damaged syllabus, a planner that is not set up)
is left empty and never stops the export. The zip holds `manifest.json` and `files/<book id>.<ext>`; PDFs are stored without compression (they are compressed already)."""
import json
import re
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from core import crud, settings
from core.database import data_path

FORMAT = "study-assistant-phone"
FORMAT_VERSION = 1
HTML_KINDS_SKIPPED = ()                         # every HTML page of the Library can be read on the phone
DEFAULT_SKIP_KINDS = ("Textbook",)              # large books stay on the PC unless the student ticks them
SCHEDULE_BACK, SCHEDULE_AHEAD = 14, 120         # days of the schedule before and after today (at least)
TERM_LOOKBACK = 365                              # a term that ended within this many days is still on the phone from its first day

_MATHJAX = re.compile(r"<script[^>]+src=[\"']https://cdn\.jsdelivr\.net/npm/mathjax@3[^\"']*/tex-(?:svg|chtml|mml-svg|mml-chtml)\.js[\"'][^>]*>\s*</script>", re.I)
_VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1">'
PHONE_CSS = """<style id="sa-phone">
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
.ff-tools{display:none!important}
img,video{max-width:100%;height:auto}
mjx-container[display="true"]{overflow-x:auto;overflow-y:hidden;max-width:100%;padding:2px 0}
</style>"""                                                         # the guides lay themselves out for a phone (their table of contents becomes a Contents button): only small fixes, never their layout


# ---------------------------------------------------------------- small helpers
def _safe(fn, default):
    """fn() or `default` when it fails: one damaged part never stops the export."""
    try:
        return fn()
    except Exception:
        return default


def _iso(moment):
    """A datetime as ISO text in UTC (the phone shows it in the term's zone), a date as YYYY-MM-DD, None as None."""
    if moment is None:
        return None
    if isinstance(moment, datetime):
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        return moment.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    if isinstance(moment, date):
        return moment.isoformat()
    return str(moment)


def _row(r, drop=()):
    return {k: v for k, v in dict(r).items() if k not in drop}


def file_name(book):
    """The name of a book's file inside the zip: files/<id>.<ext>."""
    ext = Path(book["pdf_path"]).suffix.lower() or ".bin"
    return f"files/{book['id']}{ext}"


def is_html(book):
    return book["pdf_path"].lower().endswith((".html", ".htm"))


# ---------------------------------------------------------------- what goes in
def chosen_books(courses=None, kinds=None, books=None):
    """The Library files the export holds: a course among `courses` (None = every course) and a kind among `kinds` (None = every kind but the large ones in DEFAULT_SKIP_KINDS)."""
    books = crud.list_books() if books is None else books
    out = []
    for b in books:
        if kinds is None and b["kind"] in DEFAULT_SKIP_KINDS:
            continue
        if kinds is not None and b["kind"] not in kinds:
            continue
        if courses is not None and not set(b.get("course_ids") or []) & set(courses):
            continue
        if not data_path(b["pdf_path"]).exists():
            continue
        out.append(b)
    return out


def estimate(courses=None, kinds=None):
    """{files, bytes} of what an export with this choice would hold (before the zip)."""
    books = chosen_books(courses, kinds)
    return {"files": len(books), "bytes": sum(data_path(b["pdf_path"]).stat().st_size for b in books)}


# ---------------------------------------------------------------- the pages, ready for the phone
def phone_page(book, text):
    """An HTML page of the Library as the phone shows it: the highlights and ticks kept inside the stored page set again before the page's own scripts run, the course's quiz questions put in
    when the page has no quiz of its own (as on the desktop), a viewport and a phone stylesheet, and MathJax pointed at the copy inside the app (`__SA_MATHJAX__`, filled in by the app) so it works offline.
    The light / dark mode is left to the app (`__SA_MODE__`)."""
    from study import hlstore, htmlnotes, quizrun
    clean, saved = hlstore.split(text)
    items = hlstore.storage_items(text)
    questions = None
    if 'id="qBox"' not in clean and book["kind"] in ("Notes", "Lecture Notes"):
        questions = _safe(lambda: quizrun.book_questions(book, 1), None)
    page = htmlnotes.safe_html(clean, questions=questions, slides=book["id"], links=True)
    page = re.sub(r'var MODE = "(light|dark|device)", root', 'var MODE = "__SA_MODE__", root', page, count=1)
    page = _MATHJAX.sub('<script id="MathJax-script" async src="__SA_MATHJAX__"></script>', page)
    restore = {}
    if saved:
        restore[saved["key"]] = saved["value"]
    for k, v in (items or {}).items():
        if isinstance(k, str) and isinstance(v, str):
            restore[k] = v
    early = _VIEWPORT + PHONE_CSS + ("<script>(function(){var I=" + json.dumps(restore).replace("</", "<\\/")
                                     + ";try{for(var k in I){if(localStorage.getItem(k)===null)localStorage.setItem(k,I[k]);}}catch(e){}})();</script>")
    return htmlnotes._early(page, early)


def _slides_of(note):
    """{lecture: deck id} of the lecture slides a slide number of the note opens ("" = the note's own lecture)."""
    from library import sourcelinks
    out = {}
    deck = _safe(lambda: sourcelinks.slides_book(note, ""), None)
    if deck:
        out[""] = deck["id"]
    for n in sorted(_safe(lambda: sourcelinks.lecture_numbers(note.get("lecture")), set()) or ()):
        d = _safe(lambda: sourcelinks.slides_book(note, str(n)), None)
        if d:
            out[str(n)] = d["id"]
    return out


def book_entry(book, text=None):
    from library import naming
    from study import outline
    entry = {"id": book["id"], "title": book["title"], "kind": book["kind"], "course_ids": list(book.get("course_ids") or []), "lecture": book.get("lecture") or "",
             "label": naming.note_label(book) if book["kind"] in ("Notes", "Lecture Notes") else "", "name": naming.note_name(book) if book["kind"] in ("Notes", "Lecture Notes") else book["title"],
             "pages": book.get("total_pages"), "added": book.get("added_at"), "file": file_name(book), "html": is_html(book)}
    if text is not None:
        entry["parts"] = _safe(lambda: outline.parts(text), [{"key": "notes", "label": "Notes", "section": None}])
        if book["kind"] == "Notes":
            entry["slides"] = _slides_of(book)
    return entry


# ---------------------------------------------------------------- courses
def _course_entry(c, today):
    from library import coursedata as cd, homedata, syllabus
    from study import examprep
    entry = {"id": c["id"], "code": crud.show_code(c.get("code")) or "", "name": c["name"], "label": crud.label(c), "color": crud.course_color(c), "icon": c.get("icon") or "",
             "status": crud.course_status(c), "category": c.get("category") or "", "semester": c.get("semester") or "", "school": c.get("school") or ""}
    data = _safe(lambda: cd._syllabus_data(c), None)
    homework = _safe(lambda: cd._homework_items(c), [])
    exams = _safe(lambda: cd._exam_items(c), [])
    entry["homework"] = [_row(h, ("problem_md", "solution_md")) for h in homework]
    chapters = _safe(lambda: examprep.material(c["id"])[0], None)
    out = []
    for e in exams:
        row = _row(e)
        st = _safe(lambda: examprep.exam_status(e, chapters), None) if e.get("covers") else None
        if st:
            row["review"] = {"done": st["done"], "average": st["average"], "ready": st["ready"], "taken": st["taken"], "total": st["total"], "level": _jsonable(st["level"]),
                             "items": [[label, pct] for label, pct in st["items"]], "weakest": _safe(lambda: examprep.weakest(st), [])}
        out.append(row)
    entry["exams"] = out
    grade = None
    if data:
        est = _safe(lambda: syllabus.standing(data, homework, exams), None)
        if est:
            letter = _safe(lambda: syllabus.letter(est[0], data)[0], "")
            grade = {"percent": est[0], "letter": letter, "meaning": homedata.grade_meaning(letter), "graded": est[1]}
            scale = {r["grade"]: r["min"] for r in data.get("scale") or [] if r.get("min") is not None} or dict(syllabus.DEFAULT_SCALE)
            needed = []
            for target, low in _safe(lambda: syllabus.goal_grades(scale), []):        # what the work still to come must average for an A, a B, a C (the Overview's table)
                got = _safe(lambda: syllabus.needed(data, homework, exams, low / 100), None)
                if got:
                    needed.append({"grade": target, "min": low, "every": got[0], "exams": got[1], "hw_avg": got[2]})
            grade["needed"] = needed
        entry["weights"] = [{"label": r.get("item") or r.get("kind") or "", "percent": r.get("percent"), "score": _safe(lambda: syllabus.score(r.get("kind"), homework, exams), None)}
                            for r in (data.get("rows") or [])]
    entry["grade"] = grade
    entry["coming_up"] = _safe(lambda: [_jsonable(x) for x in cd.coming_up(c, today)], [])
    entry["outline"] = _safe(lambda: [{"level": o["level"], "marker": o["marker"], "title": o["title"], "book_id": o.get("book_id"), "page": o.get("page")} for o in crud.list_outline(c["id"])], [])
    return entry


def _jsonable(x):
    """A value made of dicts, lists, dates and plain values as JSON-ready data (a course dict inside is cut to its id)."""
    if isinstance(x, dict):
        if "code" in x and "name" in x and "id" in x and "semester" in x:
            return {"course_id": x["id"]}
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (date, datetime)):
        return _iso(x)
    if isinstance(x, (str, int, float, bool)) or x is None:
        return x
    return str(x)


# ---------------------------------------------------------------- quizzes
def _quiz_entry(chapter):
    from study import quizrun
    parts = {}
    if chapter.get("questions"):
        parts["concept"] = chapter["questions"]
    if chapter.get("speed"):
        parts["speed"] = {"questions": chapter["speed"]["questions"], "n": chapter["speed"]["n"], "limit": _safe(lambda: quizrun.speed_limit(chapter), chapter["speed"].get("limit"))}
    if chapter.get("guided"):
        parts["guided"] = chapter["guided"]
    if chapter.get("closed"):
        parts["closed"] = chapter["closed"]
    clean = lambda q: {k: v for k, v in q.items() if not k.startswith("_")}
    for key in ("concept", "closed"):
        if key in parts:
            parts[key] = [clean(q) for q in parts[key]]
    if "speed" in parts:
        parts["speed"]["questions"] = [clean(q) for q in parts["speed"]["questions"]]
    return {"book_id": chapter["book"]["id"], "name": chapter["name"], "lecture": chapter["book"].get("lecture") or "", "parts": parts}


def quizzes_of(course, books):
    from study import quizrun
    return [_jsonable(_quiz_entry(ch)) for ch in _safe(lambda: quizrun.course_chapters(course, books), [])]


# ---------------------------------------------------------------- schedule and tasks
def schedule_start(today):
    """First day of the phone's schedule: the first day of the active term, and of any term that is on now or ended
    within TERM_LOOKBACK days, so the whole term is there; never later than SCHEDULE_BACK days before today."""
    first = today - timedelta(days=SCHEDULE_BACK)
    terms = _safe(settings.list_terms, []) + [_safe(lambda: dict(settings.get_semester()), {})]
    for t in terms:
        try:
            start = date.fromisoformat(t["start"])
            end = date.fromisoformat(t.get("exam_end") or t.get("end") or t["start"])
        except (KeyError, TypeError, ValueError):
            continue
        if start <= today and end >= today - timedelta(days=TERM_LOOKBACK):
            first = min(first, start)
    return first


def schedule(first, last):
    """{zone, blocks, sessions, allday} of the local days first..last: classes, activities and events (UTC moments), the study sessions, and the all-day rows (deadlines, holidays)."""
    from planner import commit_store, gridview, session_store, store as planner_store, task_store
    zone = _safe(lambda: planner_store.get_term().zone.key, "UTC")
    courses = {c["id"]: c for c in crud.list_courses(section=None)}
    color = lambda cid: crud.course_color(courses[cid]) if cid in courses else "#6b7280"
    blocks = []
    names = {t["name"].strip().lower() for t in _safe(settings.list_terms, []) if t["start"] <= last.isoformat() and (t.get("exam_end") or t["end"]) >= first.isoformat()}
    keep = {cid for cid, c in courses.items() if (c.get("semester") or "").strip().lower() in names}          # a course finished this term still shows its classes
    for b in _safe(lambda: commit_store.commitments(first, last, keep), []):
        blocks.append({"start": _iso(b.start), "end": _iso(b.end), "kind": b.kind, "label": b.label, "owner_id": b.owner_id, "ref_id": b.ref_id, "busy": b.busy,
                       "color": b.color or (color(b.owner_id) if b.kind == "class" else ""), "location": b.location or "", "all_day": b.all_day})
    tasks = {t.id: t for t in _safe(lambda: task_store.list_tasks(), [])}
    sessions = []
    for s in _safe(lambda: session_store.list_sessions(first, last), []):
        t = tasks.get(s.task_id)
        sessions.append({"id": s.id, "task_id": s.task_id, "start": _iso(s.start), "end": _iso(s.end), "source": s.source, "label": t.title if t else "Study",
                         "course_id": t.course_id if t else None, "color": color(t.course_id) if t and t.course_id else "#9b6bdf"})
    allday = {d.isoformat(): [[label, col] for label, col in rows] for d, rows in _safe(lambda: gridview._day_items(first, last), {}).items()}
    for d, rows in _safe(lambda: gridview._notices(first, last), {}).items():
        allday.setdefault(d.isoformat(), [])[:0] = [[label, col] for label, col in rows]
    return {"zone": zone, "first": first.isoformat(), "last": last.isoformat(), "blocks": blocks, "sessions": sessions, "allday": allday}


def tasks_list():
    from planner import service, task_store
    report = _safe(lambda: service.cushion_report(), None)
    cushions = {c.task_id: c for c in (report.items if report else ())}
    out = []
    for t in _safe(lambda: task_store.list_tasks(), []):
        c = cushions.get(t.id)
        out.append({"id": t.id, "title": t.title, "course_id": t.course_id, "category": t.category, "due": _iso(t.due), "estimate": t.estimate_minutes, "logged": t.logged_minutes,
                    "state": t.state, "personal": t.personal, "completed": _iso(t.completed),
                    "cushion": getattr(c, "cushion_minutes", None) if c else None, "level": c.level if c else None})
    return out


# ---------------------------------------------------------------- the whole manifest
def manifest(courses=None, kinds=None, today=None):
    """Everything the phone shows but the files: see the module text. `courses`, `kinds`: the choice (None = the defaults of `chosen_books`)."""
    from library import homedata
    from version import VERSION
    today = today or date.today()
    all_books = crud.list_books()
    books = chosen_books(courses, kinds, all_books)
    every = crud.list_courses(section=None)
    picked = [c for c in every if courses is None or c["id"] in courses]
    active = [c for c in picked if crud.course_status(c) == "Active"] or picked
    homework = {c["id"]: _safe(lambda: crud.list_homework(c["id"]), []) for c in active}
    graded = {h["id"]: h.get("score") is not None for rows in homework.values() for h in rows}          # a graded homework is not "due next" on the phone
    theme = settings.get_color_theme()
    return {
        "format": FORMAT, "version": FORMAT_VERSION, "app_version": VERSION, "exported_at": datetime.now().astimezone().isoformat(timespec="seconds"), "today": today.isoformat(),
        "appearance": {"mode": settings.get_appearance(), "theme": theme, "dark": settings.theme_colors(theme, "dark"), "light": settings.theme_colors(theme, "light"),
                       "font": settings.get_font(), "time_format": settings.get_time_format(),
                       "themes": _safe(lambda: [{"key": k, "name": v[0], "dark": settings.theme_colors(k, "dark"), "light": settings.theme_colors(k, "light")}
                                                for k, v in settings.COLOR_THEMES.items()], [])},          # the phone may pick its own color theme
        "term": _safe(lambda: dict(settings.get_semester()), {}),
        "terms": _safe(lambda: [{**t, "active": t["id"] == (settings.get_active_term() or {}).get("id")} for t in settings.list_terms()], []),
        "quiz_settings": _safe(lambda: settings.get_quiz(), {}),
        "courses": [_course_entry(c, today) for c in picked],
        "books": [book_entry(b, data_path(b["pdf_path"]).read_text(encoding="utf-8", errors="replace") if is_html(b) and b["kind"] in ("Notes", "Lecture Notes") else None) for b in books],
        "quizzes": {str(c["id"]): quizzes_of(c, all_books) for c in picked},
        "attempts": {str(c["id"]): _jsonable(_safe(lambda: crud.quiz_stats(c["id"]), {})) for c in picked},
        "home": {"countdowns": _safe(lambda: [_jsonable(x) for x in homedata.exam_countdowns(active, today)], []),
                 "upcoming": _safe(lambda: [_jsonable(dict(zip(("day", "time", "title", "kind", "course", "covers", "id"), x))) for x in homedata.upcoming_items(active, homework, today)
                                            if not (x[3] == "Homework" and graded.get(x[6]))], [])},
        "schedule": _safe(lambda: schedule(schedule_start(today), today + timedelta(days=SCHEDULE_AHEAD)), {}),
        "tasks": tasks_list(),
    }


def export(dest, courses=None, kinds=None, progress=None, today=None):
    """Writes the phone zip into the folder `dest` (or to the file `dest` when it ends in .zip) and returns its path. `progress(fraction, message)` is called between files."""
    dest = Path(dest)
    target = dest if dest.suffix.lower() == ".zip" else dest / f"StudyAssistant-Phone-{datetime.now():%Y%m%d-%H%M}.zip"
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".part")
    say = progress or (lambda f, m: None)
    say(0.0, "Reading courses and quizzes")
    data = manifest(courses, kinds, today)
    books = {b["id"]: b for b in crud.list_books()}
    entries = data["books"]
    try:
        with zipfile.ZipFile(tmp, "w") as z:
            for i, e in enumerate(entries):
                b = books[e["id"]]
                say(0.05 + 0.9 * i / max(1, len(entries)), b["title"])
                path = data_path(b["pdf_path"])
                if e["html"]:
                    z.writestr(e["file"], phone_page(b, path.read_text(encoding="utf-8", errors="replace")), compress_type=zipfile.ZIP_DEFLATED)
                else:
                    z.write(path, e["file"], compress_type=zipfile.ZIP_STORED)
            say(0.97, "Writing the course list")
            z.writestr("manifest.json", json.dumps(data, ensure_ascii=False), compress_type=zipfile.ZIP_DEFLATED)
        tmp.replace(target)
        say(1.0, "Done")
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    say(1.0, "Done")
    return target
