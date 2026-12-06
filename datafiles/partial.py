"""Export and import of a CHOSEN part of the files: some courses, some document types (Library types: Homework, Lecture Notes, Textbook ...). Pure Python, no Qt: the window that asks is
`qtui/selection_dialog.py`; `exportfiles.make_export(selection=...)` and `dataimport.import_zip(selection=...)` call this.

A selection is `(courses, kinds)`: a set of course ids and a set of kinds, either one None = all of them. A file of the Library is chosen when its kind is chosen AND one of its courses is. What belongs to a
course itself (homework, exams, class times, outline, tasks, quiz attempts, syllabus, equation sheets, photo) goes with the course.

EXPORT of a part: `payload/data/` holds only the chosen files and a database cut down to them, and `payload/selection.json` says the zip is partial.
IMPORT of a part is a MERGE (never a replacement of the database): a course the app already has (same code and name) gets the new files and the rows it lacks, a new course is added; a book the app has
already (same stored file) is not added twice; the ids of books and courses are made new where needed (the covers, grades and saved quizzes are renamed with them). Nothing is deleted; a file that
differs is first copied to Backups\\Before Import <time>, like the full import. Importing everything a FULL export holds stays the usual import that replaces the database."""
import json
import os
import re
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path

LEGACY = {"notes", "errata", "quizzes", "references_", "lab_notes", "exported_notes", "syllabus_topics", "study_log"}          # empty tables of the old interface
COURSE_TABLES = ("homework_pairs", "events", "class_meetings", "course_links", "course_outline", "quiz_attempts", "tasks", "task_defaults")
SELECTION = "payload/selection.json"


# ---------------------------------------------------------------- what is in a database
def _ro(path):
    return sqlite3.connect("file:" + Path(path).as_posix() + "?mode=ro", uri=True)


def catalog(db_path):
    """What a database holds, for the window that chooses: {courses: [{id, label, books, active}], kinds: [{kind, count}]}. The courses of the current semester (Active, as
    `crud.course_status` says: not Self-Study and `is_active`) come first, then the others; each group by code, numbers in order (MA 9 before MA 101), courses with no code last."""
    con = _ro(db_path)
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(courses)")}
        extra = (", is_active" if "is_active" in cols else ", 1") + (", section" if "section" in cols else ", ''")
        courses = []
        for cid, code, name, active, section in con.execute(f"SELECT id, code, name{extra} FROM courses"):
            n = con.execute("SELECT COUNT(*) FROM books WHERE course_id=? OR id IN (SELECT book_id FROM book_courses WHERE course_id=?)", (cid, cid)).fetchone()[0]
            courses.append({"id": cid, "label": f"{code} · {name}" if code else name, "books": n, "active": bool(active) and section != "library", "_code": code or "", "_name": name or ""})
        natural = lambda t: [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", t)]
        courses.sort(key=lambda c: (not c["active"], not c["_code"], natural(c["_code"]), c["_name"].lower()))
        for c in courses:
            del c["_code"], c["_name"]
        kinds = [{"kind": k, "count": n} for k, n in con.execute("SELECT kind, COUNT(*) FROM books GROUP BY kind ORDER BY kind")]
        return {"courses": courses, "kinds": kinds}
    finally:
        con.close()


def is_everything(selection, cat):
    """True when the selection covers every course and every kind of the catalog (a full export or import)."""
    if selection is None:
        return True
    courses, kinds = selection
    return ((courses is None or {c["id"] for c in cat["courses"]} <= set(courses))
            and (kinds is None or {k["kind"] for k in cat["kinds"]} <= set(kinds)))


def book_ids(con, courses, kinds):
    """Ids of the books chosen: kind among `kinds` and a course among `courses` (None = any)."""
    out = set()
    for bid, kind, cid in con.execute("SELECT id, kind, course_id FROM books"):
        if kinds is not None and kind not in kinds:
            continue
        if courses is not None:
            mine = {r[0] for r in con.execute("SELECT course_id FROM book_courses WHERE book_id=?", (bid,))} | ({cid} if cid is not None else set())
            if not mine & set(courses):
                continue
        out.add(bid)
    return out


def rel_path(p):
    """A book's stored path as a path inside the data folder ('pdfs/book_x.pdf'; older rows start with 'data\\')."""
    p = (p or "").replace("\\", "/")
    return p[5:] if p.startswith("data/") else p


def _norm_path(p):
    return rel_path(p).lower()


# ---------------------------------------------------------------- export
def files(data_dir, db_path, selection):
    """{path inside the data folder: file} of the chosen part (only files that exist)."""
    data_dir = Path(data_dir)
    courses, kinds = selection
    con = _ro(db_path)
    try:
        ids = book_ids(con, courses, kinds)
        cids = [r[0] for r in con.execute("SELECT id FROM courses")] if courses is None else [c for c in courses]
        out = {}

        def add(rel):
            src = data_dir / rel
            if src.is_file():
                out[rel.replace("\\", "/")] = src
        for bid, pdf in con.execute("SELECT id, pdf_path FROM books"):
            if bid in ids:
                add(rel_path(pdf)); add(f"covers/book_{bid}.jpg"); add(f"grading/{bid}.json")
        for cid in cids:
            for sub in ("syllabus", "equation_sheets"):
                for f in (data_dir / sub).glob(f"{cid}.json") if (data_dir / sub).is_dir() else []:
                    add(f"{sub}/{f.name}")
                for f in (data_dir / sub).glob(f"{cid}_*.json") if (data_dir / sub).is_dir() else []:
                    add(f"{sub}/{f.name}")
            if (data_dir / "quiz_progress").is_dir():
                for f in (data_dir / "quiz_progress").glob(f"{cid}_*.json"):
                    try:
                        if int(f.stem.split("_")[1]) in ids:
                            add(f"quiz_progress/{f.name}")
                    except ValueError:
                        pass
            row = con.execute("SELECT photo_file FROM courses WHERE id=?", (cid,)).fetchone()
            if row and row[0]:
                add(f"course_photos/{row[0]}")
        return out
    finally:
        con.close()


def filtered_database(src_db, dest_db, selection):
    """A copy of the database cut down to the selection (made at dest_db; the source is only read)."""
    courses, kinds = selection
    a = _ro(src_db)
    b = sqlite3.connect(dest_db)
    try:
        a.backup(b)
    finally:
        a.close()
    try:
        keep = book_ids(b, courses, kinds)
        mark = ",".join(map(str, keep)) or "NULL"
        b.execute("PRAGMA foreign_keys=OFF")
        cids = {r[0] for r in b.execute("SELECT id FROM courses")} if courses is None else set(courses)
        cmark = ",".join(map(str, cids)) or "NULL"
        b.execute(f"DELETE FROM book_courses WHERE book_id NOT IN ({mark}) OR course_id NOT IN ({cmark})")
        b.execute(f"DELETE FROM books WHERE id NOT IN ({mark})")
        for (t,) in b.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
            cols = [r[1] for r in b.execute(f"PRAGMA table_info({t})")]
            if "course_id" in cols and t not in ("books", "book_courses"):
                b.execute(f"DELETE FROM {t} WHERE course_id IS NOT NULL AND course_id NOT IN ({cmark})")
        b.execute(f"DELETE FROM courses WHERE id NOT IN ({cmark})")
        b.execute(f"DELETE FROM quiz_attempts WHERE book_id NOT IN ({mark})")
        b.execute(f"UPDATE course_outline SET book_id=NULL WHERE book_id IS NOT NULL AND book_id NOT IN ({mark})")
        b.execute("DELETE FROM study_sessions WHERE task_id NOT IN (SELECT id FROM tasks)")
        for t in ("time_logs", "study_timer"):
            b.execute(f"DELETE FROM {t} WHERE task_id NOT IN (SELECT id FROM tasks)")
        b.execute("DELETE FROM meeting_exceptions WHERE meeting_id IS NOT NULL AND owner='course' AND meeting_id NOT IN (SELECT id FROM class_meetings)")
        for t in ("planner_settings", "planner_awake", "holidays"):
            b.execute(f"DELETE FROM {t}")
        b.commit()
        b.execute("VACUUM")
    finally:
        b.close()


def manifest(selection):
    courses, kinds = selection
    return json.dumps({"partial": True, "courses": None if courses is None else sorted(courses), "kinds": None if kinds is None else sorted(kinds)})


# ---------------------------------------------------------------- import
def read_zip(path):
    """(catalog of the database in the zip, is the zip a partial export) or (None, False) when the zip holds no database. Extracts the database to a scratch folder only."""
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        partial = SELECTION in names and bool(json.loads(z.read(SELECTION)).get("partial"))
        if "payload/data/study.db" not in names:
            return None, partial
        scratch = Path(tempfile.mkdtemp(prefix="sa_zipcat_"))
        try:
            with z.open("payload/data/study.db") as fi, open(scratch / "study.db", "wb") as fo:
                shutil.copyfileobj(fi, fo, 1 << 20)
            return catalog(scratch / "study.db"), partial
        finally:
            shutil.rmtree(scratch, ignore_errors=True)


def _cols(con, table):
    return [r[1] for r in con.execute(f"PRAGMA table_info({table})")]


def merge_import(zip_path, data_dir, live_db, selection, members, put, progress=None):
    """Merge the chosen part of a zip into the live database and the data folder. `members` is {path inside the data folder: ZipInfo}, `put(info, rel)` writes one file (backing up a
    different one first, counting added / replaced / same). Returns {courses, books}: how many were new."""
    progress = progress or (lambda f, m: None)
    courses, kinds = selection
    scratch = Path(tempfile.mkdtemp(prefix="sa_merge_"))
    z = zipfile.ZipFile(zip_path)
    try:
        src_db = scratch / "src.db"
        with z.open("payload/data/study.db") as fi, open(src_db, "wb") as fo:
            shutil.copyfileobj(fi, fo, 1 << 20)
        src = _ro(src_db)
        live = sqlite3.connect(live_db, timeout=30)
        live.execute("PRAGMA foreign_keys=ON")
        new_courses = new_books = 0
        try:
            src.row_factory = sqlite3.Row
            ccols = [c for c in _cols(src, "courses") if c != "id"]
            cmap = {}
            for row in src.execute("SELECT * FROM courses ORDER BY id").fetchall():
                if courses is not None and row["id"] not in courses:
                    continue
                hit = live.execute("SELECT id FROM courses WHERE lower(code)=lower(?) AND lower(name)=lower(?)", (row["code"], row["name"])).fetchone()
                if hit:
                    cmap[row["id"]] = hit[0]
                else:
                    cur = live.execute(f"INSERT INTO courses({','.join(ccols)}) VALUES ({','.join('?' * len(ccols))})", [row[c] for c in ccols])
                    cmap[row["id"]] = cur.lastrowid
                    new_courses += 1
            progress(0.05, "Courses")
            chosen = book_ids(src, courses, kinds)
            bcols = [c for c in _cols(src, "books") if c != "id"]
            have = {_norm_path(p): i for i, p in live.execute("SELECT id, pdf_path FROM books")}
            bmap, fresh = {}, set()
            for row in src.execute("SELECT * FROM books ORDER BY id").fetchall():
                if row["id"] not in chosen:
                    continue
                mine = [cmap[r[0]] for r in src.execute("SELECT course_id FROM book_courses WHERE book_id=?", (row["id"],)) if r[0] in cmap]
                if row["course_id"] in cmap:
                    mine.insert(0, cmap[row["course_id"]])
                if not mine:
                    continue
                key = _norm_path(row["pdf_path"])
                if key in have:
                    bmap[row["id"]] = have[key]
                else:
                    vals = [row[c] for c in bcols]
                    vals[bcols.index("course_id")] = mine[0]
                    cur = live.execute(f"INSERT INTO books({','.join(bcols)}) VALUES ({','.join('?' * len(bcols))})", vals)
                    bmap[row["id"]] = have[key] = cur.lastrowid
                    fresh.add(row["id"])
                    new_books += 1
                for cid in dict.fromkeys(mine):
                    live.execute("INSERT OR IGNORE INTO book_courses(book_id, course_id) VALUES (?,?)", (bmap[row["id"]], cid))
            progress(0.15, "Books")
            for table in COURSE_TABLES:
                if not _cols(live, table):
                    continue
                cols = [c for c in _cols(src, table) if c != "id" and c in _cols(live, table)]
                for row in src.execute(f"SELECT * FROM {table}").fetchall():
                    if row["course_id"] not in cmap:
                        continue
                    vals = {c: row[c] for c in cols}
                    vals["course_id"] = cmap[row["course_id"]]
                    if "book_id" in vals and vals["book_id"] is not None:
                        if vals["book_id"] not in bmap:
                            if table == "course_outline":
                                vals["book_id"] = None
                            else:
                                continue
                        else:
                            vals["book_id"] = bmap[vals["book_id"]]
                    where = " AND ".join(f"{c} IS ?" for c in vals)
                    if not live.execute(f"SELECT 1 FROM {table} WHERE {where}", list(vals.values())).fetchone():
                        live.execute(f"INSERT OR IGNORE INTO {table}({','.join(vals)}) VALUES ({','.join('?' * len(vals))})", list(vals.values()))
            live.commit()
            progress(0.25, "Files")
            todo = []                                                       # (path in the zip, path to write, backup name)
            for row in src.execute("SELECT id, pdf_path FROM books").fetchall():
                if row["id"] in chosen and row["id"] in bmap:
                    todo.append((rel_path(row["pdf_path"]), rel_path(row["pdf_path"])))
                    if row["id"] in fresh:
                        todo.append((f"covers/book_{row['id']}.jpg", f"covers/book_{bmap[row['id']]}.jpg"))
                        todo.append((f"grading/{row['id']}.json", f"grading/{bmap[row['id']]}.json"))
            for sid, nid in cmap.items():
                for rel in members:
                    top, _, name = rel.partition("/")
                    if top in ("syllabus", "equation_sheets") and re.fullmatch(rf"{sid}(_.*)?\.json", name):
                        todo.append((rel, f"{top}/{nid}{name[len(str(sid)):]}"))
                    elif top == "quiz_progress":
                        m = re.fullmatch(r"(\d+)_(\d+)\.json", name)
                        if m and int(m.group(1)) == sid and int(m.group(2)) in bmap:
                            todo.append((rel, f"quiz_progress/{nid}_{bmap[int(m.group(2))]}.json"))
                photo = src.execute("SELECT photo_file FROM courses WHERE id=?", (sid,)).fetchone()[0]
                if photo:
                    todo.append((f"course_photos/{photo}", f"course_photos/{photo}"))
            seen = set()
            for i, (zrel, target) in enumerate(todo):
                if zrel in members and target not in seen:
                    seen.add(target)
                    progress(0.25 + 0.7 * i / max(len(todo), 1), f"Importing {target}")
                    put(members[zrel], target)
        finally:
            src.close()
            live.close()
        return {"courses": new_courses, "books": new_books}
    finally:
        z.close()
        shutil.rmtree(scratch, ignore_errors=True)
