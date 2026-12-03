"""SQLite connection, schema (DDL) and seed data for Study Assistant."""
import re
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent                      # the program: code only (everything that is on GitHub); personal files are in DATA_DIR


def default_data_dir():
    r"""The usual place of the user's files: %APPDATA%\Study Assistant on Windows, ~/Library/Application Support/Study Assistant on a Mac,
    ~/.local/share/Study Assistant elsewhere (running from source on Linux)."""
    import os
    import sys
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Study Assistant"
    if sys.platform == "win32" or os.environ.get("APPDATA"):
        return Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming")) / "Study Assistant"
    return Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")) / "Study Assistant"


def _data_root():
    r"""Where the user's own files live: the database, settings, imported files, covers, photos, grades, drawings, backups.
    STUDY_ASSISTANT_DATA overrides it (for tests); otherwise %APPDATA%\Study Assistant. A copy that has not been migrated yet
    (data/study.db inside the program folder) keeps using that folder, so updating the program never loses anything."""
    import os
    env = os.environ.get("STUDY_ASSISTANT_DATA")
    if env:
        return Path(env)
    roaming = default_data_dir()
    if roaming.exists():
        return roaming
    legacy = BASE_DIR / "data"
    return legacy if (legacy / "study.db").exists() else roaming


DATA_DIR = _data_root()
DB_PATH = DATA_DIR / "study.db"


def backups_dir():
    """Where the safety copies are kept (the snapshots made when the app starts, and the copies made before a restore, an import, a merge or a delete): the folder chosen in Settings > Backup
    (`backups_dir` in settings.json; the variable STUDY_ASSISTANT_BACKUPS overrides it in tests), else <data folder>\\Backups. Read from the settings file itself so this module needs nothing else."""
    import json
    import os
    if os.environ.get("STUDY_ASSISTANT_BACKUPS"):
        return Path(os.environ["STUDY_ASSISTANT_BACKUPS"])
    try:
        chosen = json.loads((DATA_DIR / "settings.json").read_text(encoding="utf-8")).get("backups_dir")
    except (OSError, ValueError):
        chosen = None
    return Path(chosen) if isinstance(chosen, str) and chosen.strip() else DATA_DIR / "Backups"
PDF_DIR = DATA_DIR / "pdfs"


def data_path(rel):
    r"""The real file of a path stored in the database: 'pdfs\book_x.pdf' (or the older 'data\pdfs\book_x.pdf') inside DATA_DIR."""
    p = str(rel or "").replace("/", "\\")                    # the database may come from a Windows computer (backslashes) or a Mac (slashes)
    if re.match(r"^[A-Za-z]:\\", p) or p.startswith("\\\\"):
        return Path(p)
    p = p[5:] if p.lower().startswith("data\\") else p
    return DATA_DIR.joinpath(*[part for part in p.split("\\") if part])


def stored_path(path):
    """What to store in the database for a file inside DATA_DIR: its path relative to DATA_DIR."""
    return str(Path(path).relative_to(DATA_DIR))

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS courses (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    code           TEXT NOT NULL,
    name           TEXT NOT NULL,
    semester       TEXT NOT NULL,
    school         TEXT,
    photo_file     TEXT,  -- file name of the course photo in data/course_photos
    category       TEXT,
    color          TEXT,  -- tile color (NULL = default from palette)
    is_active      INTEGER NOT NULL DEFAULT 1,
    target_hours   REAL NOT NULL DEFAULT 0,
    icon           TEXT,
    sort_order     INTEGER,  -- manual order within a sidebar section (NULL = default order)
    section        TEXT NOT NULL DEFAULT 'courses',  -- 'courses' (numbered) | 'library' (custom)
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS syllabus_topics (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id   INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    week        INTEGER,
    title       TEXT NOT NULL,
    completed   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS study_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id   INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    hours       REAL NOT NULL,
    note        TEXT,
    logged_on   TEXT NOT NULL DEFAULT (date('now'))
);

-- Reference material (textbook PDFs). pdf_path may be NULL until uploaded.
CREATE TABLE IF NOT EXISTS references_ (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id   INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    pdf_path    TEXT,
    total_pages INTEGER
);

-- body_md = prose/history, derivation_md = collapsible step-by-step,
-- key_formula = LaTeX for the exam formula sheet, importance: 'core' | 'detail'
CREATE TABLE IF NOT EXISTS notes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id     INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    reference_id  INTEGER REFERENCES references_(id) ON DELETE SET NULL,
    title         TEXT NOT NULL,
    body_md       TEXT NOT NULL DEFAULT '',
    derivation_md TEXT,
    key_formula   TEXT,
    importance    TEXT NOT NULL DEFAULT 'detail' CHECK (importance IN ('core','detail')),
    ref_page      INTEGER,
    position      INTEGER NOT NULL DEFAULT 0,
    updated_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS errata (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id     INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    note_id       INTEGER REFERENCES notes(id) ON DELETE SET NULL,
    reference_id  INTEGER REFERENCES references_(id) ON DELETE SET NULL,
    page          INTEGER,
    description   TEXT NOT NULL,
    correction    TEXT,
    status        TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','resolved')),
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS homework_pairs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id     INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    title         TEXT NOT NULL,
    due_date      TEXT,
    due_time      TEXT,   -- 'HH:MM' (optional)
    problem_md    TEXT,
    solution_md   TEXT,
    problem_file  TEXT,
    solution_file TEXT,
    status        TEXT NOT NULL DEFAULT 'todo' CHECK (status IN ('todo','attempted','verified'))
);

-- Flashcards using Leitner boxes (box 1..5).
CREATE TABLE IF NOT EXISTS quizzes (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id    INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    note_id      INTEGER REFERENCES notes(id) ON DELETE SET NULL,
    question     TEXT NOT NULL,
    answer       TEXT NOT NULL,
    box          INTEGER NOT NULL DEFAULT 1,
    times_right  INTEGER NOT NULL DEFAULT 0,
    times_wrong  INTEGER NOT NULL DEFAULT 0,
    next_review  TEXT NOT NULL DEFAULT (date('now'))
);

-- Calendar events (homework due dates come from homework_pairs).
CREATE TABLE IF NOT EXISTS events (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    title     TEXT NOT NULL,
    date      TEXT NOT NULL,
    course_id INTEGER REFERENCES courses(id) ON DELETE SET NULL,
    time      TEXT,         -- 'HH:MM' (optional)
    end_time  TEXT          -- 'HH:MM' (optional)
);

-- Library books / PDFs (stored under data/pdfs). course_id is optional.
CREATE TABLE IF NOT EXISTS books (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    author      TEXT,
    kind        TEXT NOT NULL DEFAULT 'Textbook',  -- 'Textbook' | 'Notes'
    edition     TEXT,
    year        TEXT,
    lecture     TEXT,  -- lecture number(s) for notes, e.g. '3' or '3-4'
    pdf_path    TEXT NOT NULL,
    total_pages INTEGER,
    course_id   INTEGER REFERENCES courses(id) ON DELETE SET NULL,
    added_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- A file can belong to several courses (books.course_id only mirrors the first one for older code).
CREATE TABLE IF NOT EXISTS book_courses (
    book_id   INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    PRIMARY KEY (book_id, course_id)
);

-- Weekly class meetings of a course. days = weekday numbers (Mon=0 ... Sun=6), e.g. "1,3" = Tue and Thu.
CREATE TABLE IF NOT EXISTS class_meetings (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id  INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    days       TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time   TEXT NOT NULL,
    location   TEXT
);

-- Days off inside the term (no classes). Both dates are inclusive.
CREATE TABLE IF NOT EXISTS holidays (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date   TEXT NOT NULL
);

-- Web links of a course (class pages, syllabus, ...).
CREATE TABLE IF NOT EXISTS course_links (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    title     TEXT NOT NULL,
    url       TEXT NOT NULL
);

-- Lab: notes being built next to a reference file.
CREATE TABLE IF NOT EXISTS lab_notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL DEFAULT 'Untitled Note',
    notes      TEXT NOT NULL DEFAULT '',
    exercises  TEXT NOT NULL DEFAULT '',
    summary    TEXT NOT NULL DEFAULT '',
    course_id  INTEGER REFERENCES courses(id) ON DELETE SET NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Quiz attempts: one row per finished quiz (a chapter or lecture of a course).
CREATE TABLE IF NOT EXISTS quiz_attempts (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    book_id   INTEGER NOT NULL,
    taken_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    correct   INTEGER NOT NULL,
    total     INTEGER NOT NULL,
    answers   TEXT,
    assisted  INTEGER NOT NULL DEFAULT 0,  -- correct answers made with the notes or a hint
    notes_used INTEGER NOT NULL DEFAULT 0, -- questions where Check Notes was used
    hints_used INTEGER NOT NULL DEFAULT 0, -- questions where Hint was used
    part TEXT NOT NULL DEFAULT 'concept',  -- which of the three quizzes of a chapter: concept (conceptual questions), speed (speed round), guided (guided numerical practice)
    chapter_key TEXT                       -- which chapter of the course the quiz is (its lecture number), so the record finds its notes again when the page is replaced by a new import
);

-- Study planner setup (planner/store.py). The term dates are in settings.json (semester) and the breaks are the rows of `holidays`.
CREATE TABLE IF NOT EXISTS planner_settings (
    id                INTEGER PRIMARY KEY CHECK (id = 1),
    tz                TEXT NOT NULL,                       -- IANA time zone of the term, such as America/New_York
    min_block_minutes INTEGER NOT NULL DEFAULT 30          -- the shortest study block that is worth planning
);
CREATE TABLE IF NOT EXISTS planner_awake (
    weekday INTEGER PRIMARY KEY CHECK (weekday BETWEEN 0 AND 6),     -- 0 = Monday
    wake    TEXT NOT NULL,                                 -- 'HH:MM' on the wall clock of the term's zone
    bed     TEXT NOT NULL,                                 -- later than the time studying starts, or in the small hours of the next day
    study   TEXT                                           -- when studying starts (empty: the wake time)
);

-- Study planner, phase 2: commitments that are not classes (office hours, work, gym, me-time), with weekly meetings like a course has,
-- and the exceptions of a recurring meeting ("this occurrence only": skipped, or moved / shortened).
CREATE TABLE IF NOT EXISTS activities (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL,
    color     TEXT,                                    -- tile color (NULL = default from palette)
    location  TEXT,
    busy      INTEGER NOT NULL DEFAULT 1,              -- 0: shown on the calendar but study may be planned over it
    in_breaks INTEGER NOT NULL DEFAULT 0,              -- 1: it also happens on the days of a break (work, for example)
    source    TEXT                                     -- where it came from (NULL = typed in); ready for imports
);
CREATE TABLE IF NOT EXISTS activity_meetings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    activity_id INTEGER NOT NULL REFERENCES activities(id) ON DELETE CASCADE,
    days        TEXT NOT NULL,                         -- weekday numbers, Monday = 0, such as '0,2,4'
    start_time  TEXT NOT NULL,                         -- 'HH:MM' on the wall clock of the term's time zone
    end_time    TEXT NOT NULL,
    location    TEXT,
    end_date    TEXT                                   -- last day it happens (NULL = to the end of the term)
);
CREATE TABLE IF NOT EXISTS meeting_exceptions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    owner      TEXT NOT NULL CHECK (owner IN ('course', 'activity')),
    meeting_id INTEGER NOT NULL,                       -- a row of class_meetings or activity_meetings, by owner
    day        TEXT NOT NULL,                          -- the date of the occurrence that is different
    kind       TEXT NOT NULL CHECK (kind IN ('skip', 'override')),
    start_time TEXT,                                   -- for an override
    end_time   TEXT,
    location   TEXT,
    UNIQUE (owner, meeting_id, day)
);

-- Study planner, phase 3: tasks (work with a due date and a time estimate) and the default estimate of each category per course.
CREATE TABLE IF NOT EXISTS tasks (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    title            TEXT NOT NULL,
    course_id        INTEGER REFERENCES courses(id) ON DELETE SET NULL,
    category         TEXT NOT NULL DEFAULT 'Homework' CHECK (category IN ('Homework','Exam','Quiz','Reading','Project','Lab','Other')),
    due_utc          TEXT,                                  -- '2026-11-20T04:59:00Z' or NULL (no due date)
    estimate_minutes INTEGER NOT NULL,
    start_ahead_days INTEGER,                               -- NULL: no limit; n: start working n days before the due date
    state            TEXT NOT NULL DEFAULT 'todo' CHECK (state IN ('todo','done')),
    logged_minutes   INTEGER NOT NULL DEFAULT 0,
    source           TEXT,                                  -- where it came from (NULL = typed in); ready for imports
    created_utc      TEXT NOT NULL,
    completed_utc    TEXT,
    personal         INTEGER NOT NULL DEFAULT 0             -- 1: not for school (no course; may be planned in a break and outside the term)
);
CREATE INDEX IF NOT EXISTS idx_tasks_due ON tasks(state, due_utc);
CREATE TABLE IF NOT EXISTS task_defaults (
    course_id        INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    category         TEXT NOT NULL CHECK (category IN ('Homework','Exam','Quiz','Reading','Project','Lab','Other')),
    estimate_minutes INTEGER NOT NULL,
    PRIMARY KEY (course_id, category)
);

-- Study planner, phase 5: the blocks of time set aside for a task (placed by the auto-planner or by hand).
CREATE TABLE IF NOT EXISTS study_sessions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id     INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    start_utc   TEXT NOT NULL,
    end_utc     TEXT NOT NULL,
    source      TEXT NOT NULL DEFAULT 'manual' CHECK (source IN ('auto', 'manual')),
    created_utc TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_start ON study_sessions(start_utc);

-- Study planner, phase 7: time worked on tasks (from the study timer or typed in) and the one study timer that may be running.
CREATE TABLE IF NOT EXISTS time_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id     INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    session_id  INTEGER REFERENCES study_sessions(id) ON DELETE SET NULL,
    start_utc   TEXT NOT NULL,
    minutes     INTEGER NOT NULL CHECK (minutes > 0),
    source      TEXT NOT NULL DEFAULT 'timer' CHECK (source IN ('timer', 'manual')),
    created_utc TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_time_logs_task ON time_logs(task_id);
CREATE TABLE IF NOT EXISTS study_timer (
    id          INTEGER PRIMARY KEY CHECK (id = 1),
    task_id     INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    session_id  INTEGER REFERENCES study_sessions(id) ON DELETE SET NULL,
    started_utc TEXT NOT NULL
);

-- Notes exported from the Note Reader; the File page lists them under their course.
CREATE TABLE IF NOT EXISTS exported_notes (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    source_note_id INTEGER,
    course_id      INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    title          TEXT NOT NULL,
    notes          TEXT NOT NULL DEFAULT '',
    exercises      TEXT NOT NULL DEFAULT '',
    exported_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Course outline: main topics ('I') with sub topics ('A'), in page order.
CREATE TABLE IF NOT EXISTS course_outline (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    position  INTEGER NOT NULL,
    level     TEXT NOT NULL,
    marker    TEXT NOT NULL,
    title     TEXT NOT NULL,
    hours     TEXT,
    url       TEXT,
    book_id   INTEGER,   -- Library file the point links to (opens its preview)
    page      INTEGER    -- page of that file
);

CREATE INDEX IF NOT EXISTS idx_notes_course  ON notes(course_id);
CREATE INDEX IF NOT EXISTS idx_errata_course ON errata(course_id);
CREATE INDEX IF NOT EXISTS idx_quiz_review   ON quizzes(course_id, next_review);
"""


_FOLDERS_MADE = set()                      # the folders get_conn has made sure of (a thousand connections at start-up must not make them a thousand times)


def get_conn() -> sqlite3.Connection:
    folders = (str(DB_PATH.parent), str(PDF_DIR))
    if folders not in _FOLDERS_MADE:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        PDF_DIR.mkdir(parents=True, exist_ok=True)
        _FOLDERS_MADE.add(folders)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _allow_task_category_lab(conn) -> None:
    """Databases made before the category Lab existed: widen the CHECK of tasks and task_defaults by editing the stored table text (no rows are copied or dropped, so nothing that points at a
    task can be lost). This is the way SQLite documents for a CHECK that only gets looser."""
    old = "'Quiz','Reading','Project','Other')"
    rows = [r for r in conn.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND name IN ('tasks', 'task_defaults')") if r["sql"] and old in r["sql"]]
    if not rows:
        return
    version = conn.execute("PRAGMA schema_version").fetchone()[0]
    conn.execute("PRAGMA writable_schema=ON")
    for r in rows:
        conn.execute("UPDATE sqlite_master SET sql=? WHERE type='table' AND name=?", (r["sql"].replace(old, "'Quiz','Reading','Project','Lab','Other')"), r["name"]))
    conn.execute(f"PRAGMA schema_version={version + 1}")
    conn.execute("PRAGMA writable_schema=OFF")


def init_db() -> None:
    with get_conn() as conn:
        had_links = conn.execute("SELECT 1 FROM sqlite_master WHERE name='book_courses'").fetchone()
        conn.executescript(SCHEMA)
        if not had_links:    # first run with multi-course files: carry over each file's single course
            conn.execute("INSERT OR IGNORE INTO book_courses(book_id, course_id) "
                         "SELECT id, course_id FROM books WHERE course_id IS NOT NULL")
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(courses)")]
        if "icon" not in cols:  # migrate databases created before icons existed
            conn.execute("ALTER TABLE courses ADD COLUMN icon TEXT")
        book_cols = [r["name"] for r in conn.execute("PRAGMA table_info(books)")]
        if "lecture" not in book_cols:
            conn.execute("ALTER TABLE books ADD COLUMN lecture TEXT")
            from library.pdfmeta import split_lecture
            for row in conn.execute("SELECT id, title FROM books WHERE kind IN ('Notes', 'Lecture Notes')").fetchall():
                lecture, title = split_lecture(row["title"])
                if lecture:    # "Lec 2 Notes Measurement..." -> lecture "2", title "Notes Measurement..."
                    conn.execute("UPDATE books SET lecture=?, title=? WHERE id=?", (lecture, title, row["id"]))
        if "year" not in book_cols:
            conn.execute("ALTER TABLE books ADD COLUMN year TEXT")
            for row in conn.execute("SELECT id, edition FROM books WHERE edition IS NOT NULL").fetchall():
                m = re.fullmatch(r"\s*(.*?)\s*\((\d{4})\)\s*", row["edition"])
                if m:      # "7th Edition (2019)" -> edition "7th Edition", year "2019"
                    conn.execute("UPDATE books SET edition=?, year=? WHERE id=?", (m.group(1) or None, m.group(2), row["id"]))
                elif re.fullmatch(r"\d{4}", row["edition"].strip()):   # a bare year
                    conn.execute("UPDATE books SET edition=NULL, year=? WHERE id=?", (row["edition"].strip(), row["id"]))
        if "kind" not in book_cols:
            conn.execute("ALTER TABLE books ADD COLUMN kind TEXT NOT NULL DEFAULT 'Textbook'")
        if "author" not in book_cols:
            conn.execute("ALTER TABLE books ADD COLUMN author TEXT")
        if "chapter_key" not in [r["name"] for r in conn.execute("PRAGMA table_info(quiz_attempts)")]:
            conn.execute("ALTER TABLE quiz_attempts ADD COLUMN chapter_key TEXT")
        if "part" not in [r["name"] for r in conn.execute("PRAGMA table_info(quiz_attempts)")]:
            conn.execute("ALTER TABLE quiz_attempts ADD COLUMN part TEXT NOT NULL DEFAULT 'concept'")
        if "time" not in [r["name"] for r in conn.execute("PRAGMA table_info(events)")]:
            conn.execute("ALTER TABLE events ADD COLUMN time TEXT")
        if "book_id" not in [r["name"] for r in conn.execute("PRAGMA table_info(course_outline)")]:
            conn.execute("ALTER TABLE course_outline ADD COLUMN book_id INTEGER")
            conn.execute("ALTER TABLE course_outline ADD COLUMN page INTEGER")
        if "end_time" not in [r["name"] for r in conn.execute("PRAGMA table_info(events)")]:
            conn.execute("ALTER TABLE events ADD COLUMN end_time TEXT")
        if "study" not in [r["name"] for r in conn.execute("PRAGMA table_info(planner_awake)")]:
            conn.execute("ALTER TABLE planner_awake ADD COLUMN study TEXT")                                  # when studying starts (empty: the wake time)
        if "due_time" not in [r["name"] for r in conn.execute("PRAGMA table_info(homework_pairs)")]:
            conn.execute("ALTER TABLE homework_pairs ADD COLUMN due_time TEXT")
        for table, columns in (("homework_pairs", ("score REAL", "points REAL", "grade_note TEXT")),
                               ("events", ("score REAL", "points REAL", "grade_note TEXT", "notes TEXT"))):
            have = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})")]
            for column in columns:
                if column.split()[0] not in have:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {column}")
        if "course_id" not in [r["name"] for r in conn.execute("PRAGMA table_info(lab_notes)")]:
            conn.execute("ALTER TABLE lab_notes ADD COLUMN course_id INTEGER")
        if "covers" not in [r["name"] for r in conn.execute("PRAGMA table_info(events)")]:
            conn.execute("ALTER TABLE events ADD COLUMN covers TEXT")
        _allow_task_category_lab(conn)
        if "personal" not in [r["name"] for r in conn.execute("PRAGMA table_info(tasks)")]:
            conn.execute("ALTER TABLE tasks ADD COLUMN personal INTEGER NOT NULL DEFAULT 0")
        if "part" not in [r["name"] for r in conn.execute("PRAGMA table_info(course_outline)")]:
            conn.execute("ALTER TABLE course_outline ADD COLUMN part TEXT NOT NULL DEFAULT ''")       # the part of a merged course ("MA266"); '' for a plain course
        if "orig_name" not in [r["name"] for r in conn.execute("PRAGMA table_info(books)")]:
            conn.execute("ALTER TABLE books ADD COLUMN orig_name TEXT")           # the file name the file had when it was added
        if "end_date" not in [r["name"] for r in conn.execute("PRAGMA table_info(class_meetings)")]:
            conn.execute("ALTER TABLE class_meetings ADD COLUMN end_date TEXT")                     # planner: the last day a weekly meeting happens
        event_cols = [r["name"] for r in conn.execute("PRAGMA table_info(events)")]
        for col, ddl in (("all_day", "INTEGER NOT NULL DEFAULT 0"), ("location", "TEXT"), ("commute_before", "INTEGER NOT NULL DEFAULT 0"),
                         ("commute_after", "INTEGER NOT NULL DEFAULT 0"), ("busy", "INTEGER NOT NULL DEFAULT 1"),
                         ("start_utc", "TEXT"), ("end_utc", "TEXT"), ("source", "TEXT")):         # planner events: UTC times, commute, busy flag
            if col not in event_cols:
                conn.execute(f"ALTER TABLE events ADD COLUMN {col} {ddl}")
        if "done" not in [r["name"] for r in conn.execute("PRAGMA table_info(events)")]:
            conn.execute("ALTER TABLE events ADD COLUMN done INTEGER NOT NULL DEFAULT 0")      # an exam marked complete before its date
        for col in ("notes_used", "hints_used"):
            if col not in [r["name"] for r in conn.execute("PRAGMA table_info(quiz_attempts)")]:
                conn.execute(f"ALTER TABLE quiz_attempts ADD COLUMN {col} INTEGER NOT NULL DEFAULT 0")
        if "assisted" not in [r["name"] for r in conn.execute("PRAGMA table_info(quiz_attempts)")]:
            conn.execute("ALTER TABLE quiz_attempts ADD COLUMN assisted INTEGER NOT NULL DEFAULT 0")
        if "photo_file" not in cols:
            conn.execute("ALTER TABLE courses ADD COLUMN photo_file TEXT")
        if "category" not in cols:
            conn.execute("ALTER TABLE courses ADD COLUMN category TEXT")
        if "color" not in cols:
            conn.execute("ALTER TABLE courses ADD COLUMN color TEXT")
        if "school" not in cols:
            conn.execute("ALTER TABLE courses ADD COLUMN school TEXT")
        if "sort_order" not in cols:
            conn.execute("ALTER TABLE courses ADD COLUMN sort_order INTEGER")
        if "section" not in cols:
            conn.execute("ALTER TABLE courses ADD COLUMN section TEXT NOT NULL DEFAULT 'courses'")


if __name__ == "__main__":
    init_db()
    print(f"Database ready at {DB_PATH}")
