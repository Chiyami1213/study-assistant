"""Bulk import into the Library: from a zip file, or from a folder the software reads again whenever the student presses Update.

Nothing is imported before the student confirms a list of what was found. A source file is only READ (a folder on the student's own drive is never changed, never deleted); an import is a COPY
into pdfs/ of the data folder. Folder files that were imported before are remembered (`settings` key `import_sources`: size and time of each), so an Update lists only what is new, and
what changed since (an updated file replaces the stored copy of its book)."""
import io
import os
import re
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from core import crud
from core import settings
from core.database import PDF_DIR, data_path, stored_path

SUPPORTED = (".pdf", ".html", ".htm")
MAX_FILE = 600 * 1024 * 1024            # a single file in a zip
MAX_TOTAL = 3 * 1024 * 1024 * 1024      # everything in a zip
MAX_FILES = 3000
SKIP_DIRS = {"__macosx", ".git", "node_modules", "$recycle.bin", "system volume information"}


@dataclass
class Candidate:
    key: str                    # where it came from: the path in the folder or in the zip (what is remembered for an Update)
    name: str                   # the file name
    size: int
    mtime: float
    status: str                 # "New", "Changed" (a stored copy exists but the file is newer) or "In Library" (already there)
    book_id: int = None         # the book a changed file replaces
    kind: str = "Textbook"
    title: str = ""
    lecture: str = ""
    course_ids: list = field(default_factory=list)
    reader: object = None       # a function that returns the bytes of the file (read only when it is imported)
    picked: bool = None         # ticked in the confirmation page (None = not decided: everything not in the Library yet)
    existing: str = "Replace"   # what to do when the Library already has this file (book_id is set): "Replace" its stored copy (the usual) or "Keep" it and leave this file out


# ---------------------------------------------------------------- finding files
def _skipped(parts):
    return any(p.lower() in SKIP_DIRS or p.startswith(".") for p in parts[:-1]) or parts[-1].startswith(("~$", "._", ".")) or parts[-1].lower().endswith((".tmp", ".part", ".crdownload"))


def scan_folder(folder, limit=MAX_FILES):
    """[(key, path, size, mtime)] of the pdf and html files in a folder and the folders in it. A link to another folder is not entered (nothing outside the chosen folder is read)."""
    root = Path(folder)
    out = []
    if not root.is_dir():
        return out
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_DIRS and not d.startswith(".") and not os.path.islink(os.path.join(dirpath, d))]
        for name in filenames:
            p = Path(dirpath) / name
            rel = p.relative_to(root)
            if p.suffix.lower() in SUPPORTED and not _skipped(rel.parts) and not p.is_symlink():
                try:
                    st = p.stat()
                except OSError:
                    continue
                out.append((str(p), p, st.st_size, st.st_mtime))
                if len(out) >= limit:
                    return out
    return sorted(out, key=lambda x: x[0].lower())


def scan_zip(data):
    """[(key, name, size, reader)] of the pdf and html files in zip bytes. Refused (ValueError): not a zip, too many files, or too large when unpacked (a zip bomb). Folders inside
    the zip are read; a zip inside the zip is not opened; a path that leaves the zip is ignored."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("That is not a zip file.")
    infos = [i for i in zf.infolist() if not i.is_dir()]
    if len(infos) > MAX_FILES * 4 or sum(i.file_size for i in infos) > MAX_TOTAL:
        raise ValueError("That zip holds too much to import at once.")
    out = []
    for i in infos:
        parts = [p for p in i.filename.replace("\\", "/").split("/") if p]
        if not parts or ".." in parts or parts[0].endswith(":") or _skipped(parts) or not parts[-1].lower().endswith(SUPPORTED) or i.file_size > MAX_FILE:
            continue
        out.append(("/".join(parts), parts[-1], i.file_size, (lambda info=i: zf.read(info))))
    return sorted(out, key=lambda x: x[0].lower())[:MAX_FILES]


# ---------------------------------------------------------------- what each file probably is
FOLDER_KINDS = (("solution", None), ("syllab", "Syllabus"), ("equation", "Equation Sheet"), ("formula", "Equation Sheet"), ("helper", "Homework Helper"), ("homework", "Homework"),
                ("assignment", "Homework"), ("problem set", "Homework"), ("midterm", "Exam"), ("final", "Exam"), ("exam", "Exam"), ("quiz", "Exam"), ("lecture", "Lecture Notes"), ("slide", "Lecture Notes"),
                ("notes", "Notes"), ("note", "Notes"), ("textbook", "Textbook"), ("book", "Textbook"), ("reference", "Textbook"), ("paper", "Textbook"))


def kind_from_folders(key):
    """The type the folders a file is in suggest ('.../AE 6765/Homework/HW 5/x.pdf' -> Homework); None when no folder says. The nearest folder counts most."""
    parts = [p.lower() for p in re.split(r"[\/]", key or "")[:-1]]
    for part in reversed(parts):
        for word, kind in FOLDER_KINDS:
            if word in part:
                return kind
    return None


def guess_fields(name, default_course=None, key=""):
    """(kind, title, lecture, course ids) guessed from the file name alone (the file itself is read when it is imported)."""
    from library import browse as L
    from library import pdfmeta
    stem = Path(name).stem
    kind = L.detect_kind(name, "") or kind_from_folders(key) or "Textbook"           # the file name first, then the folders it is in
    lec, clean = pdfmeta.split_lecture(stem.replace("_", " ").replace("-", " ") if " " not in stem else stem)
    title = crud.fix_course_ids(pdfmeta.strip_notes_prefix(clean) if kind in ("Lecture Notes", "Notes") else stem.replace("_", " ").strip())
    lecture = ""
    if kind in L.HW_KINDS:
        m = re.search(r"(?:hw|homework|problem\s*set|pset|ps)[\s_#-]*(\d+)", stem, re.I) or re.search(r"(\d+)(?!.*\d)", stem)
        lecture = m.group(1) if m else ""
        if lecture and not title.lower().startswith("hw"):
            title = f"HW {lecture}" + {"Homework Solution": " Solution", "Graded Homework": " Graded", "Homework Helper": " Helper", "Grade Explanation": " Grade Explanation"}.get(kind, "")
    elif kind in ("Lecture Notes", "Notes"):
        lecture = lec or pdfmeta.guess_lecture(stem, "") or ""
    from library import naming
    named, named_lecture = naming.default_title(kind, name)                 # the Library's own forms: HW 5 Solution, Midterm 1 Practice, a note's topic with its number apart
    if named:
        title, lecture = named, named_lecture or lecture
    courses = {c["id"] for c in crud.list_courses(section=None)}
    guessed = L.detect_course(name, title) or L.detect_course(" ".join(re.split(r"[\/]", key or "")[:-1]), "")      # the course may be named by a folder
    ids = [guessed] if guessed in courses else ([default_course] if default_course in courses else [])
    return kind, title or stem, lecture, ids


def _stored_by_size():
    """{size: [(book id, path)]} of the files the Library keeps (read once per scan)."""
    out = {}
    for b in crud.list_books():
        try:
            p = data_path(b["pdf_path"])
            out.setdefault(p.stat().st_size, []).append((b["id"], p))
        except (OSError, TypeError):
            continue
    return out


def _digest(data):
    import hashlib
    return hashlib.sha1(data).hexdigest()


def same_file_in_library(size, reader, stored):
    """The id of a book whose stored copy has exactly the same content, or None. Only files of the same size are read and compared."""
    same = stored.get(size)
    if not same:
        return None
    try:
        mine = _digest(reader())
    except Exception:
        return None
    for book_id, path in same:
        try:
            if _digest(path.read_bytes()) == mine:
                return book_id
        except OSError:
            continue
    return None


def _stored_differs(reader, book):
    """True when the file is NOT the content of the book's stored copy (an html page is compared without the highlights kept in it). A stored copy that cannot be read counts as different."""
    try:
        stored = data_path(book["pdf_path"])
        mine = reader()
        if stored.suffix.lower() in (".html", ".htm"):
            from study import hlstore
            return hlstore.split(stored.read_text(encoding="utf-8", errors="replace"))[0].encode("utf-8") != hlstore.split(mine.decode("utf-8", errors="replace"))[0].encode("utf-8")
        return stored.read_bytes() != mine
    except Exception:
        return True


def classify(entries, remembered=None, default_course=None):
    """Candidates for [(key, name, size, mtime, reader)]: New, Changed (remembered and different) or In Library (remembered and the same, or a book with that file name and size)."""
    remembered = remembered or {}
    names = {}
    for b in crud.list_books():
        if b.get("orig_name"):
            names.setdefault(b["orig_name"].lower(), []).append(b)
    out = []
    stored = _stored_by_size()
    for key, name, size, mtime, reader in entries:
        known = remembered.get(key)
        if known and crud.get_book(known.get("book_id")) is None:
            known = None                                                    # its book was deleted since: matched by its file like one never imported
        status, book_id = "New", None
        if known:
            if known.get("size") != size or abs(known.get("mtime", 0) - mtime) > 1:
                status, book_id = "Changed", known["book_id"]
            else:
                status, book_id = "In Library", known["book_id"]
        elif (same := same_file_in_library(size, reader, stored)) is not None:
            status, book_id = "In Library", same                                 # the very same file, whatever it is titled
        elif name.lower() in names:
            book = names[name.lower()][0]                                     # a file with the name of one the Library has: the same file, unless its content is different (a newer version)
            status, book_id = ("Changed" if _stored_differs(reader, book) else "In Library"), book["id"]
        kind, title, lecture, ids = guess_fields(name, default_course, key)
        out.append(Candidate(key, name, size, mtime, status, book_id, kind, title, lecture, ids, reader))
    return sorted(out, key=priority)


def priority(c):
    """The order files are listed in: homework and exam documents first (the homework, its solution, helper, grade explanation; the exam, practice exam, preparation, reflection, equation sheet),
    then the syllabus, then notes and lecture slides, then everything else. Inside a group by type, then by title with the numbers in order."""
    from library import browse as L
    if c.kind in L.HW_GROUP or c.kind in L.EXAM_GROUP or c.kind == "Equation Sheet":
        group = 0
    elif c.kind == "Syllabus":
        group = 1
    elif c.kind in ("Notes", "Lecture Notes"):
        group = 2
    else:
        group = 3
    kind_rank = L.KINDS.index(c.kind) if c.kind in L.KINDS else 99
    return (group, c.course_ids[0] if c.course_ids else 10 ** 9, kind_rank, crud._natural_key(c.title))


def folder_candidates(folder, default_course=None):
    remembered = settings.get_import_sources()
    entries = [(key, p.name, size, mtime, (lambda p=p: p.read_bytes())) for key, p, size, mtime in scan_folder(folder)]
    return classify(entries, remembered, default_course)


def zip_candidates(data, default_course=None):
    entries = [(key, name, size, 0.0, reader) for key, name, size, reader in scan_zip(data)]
    return classify(entries, {}, default_course)


# ---------------------------------------------------------------- importing
def import_candidate(c, remember=False, default_course=None):
    """Copy one file into the Library (a New file is a new book, a Changed file replaces the stored copy of its book). Returns the book id. The title, author, edition, year and page
    count are read from the file like the Add File window does."""
    from library import pdfmeta
    from library import syllabus
    data = c.reader()
    is_pdf = c.name.lower().endswith(".pdf")
    try:
        info = (pdfmeta.extract_info if is_pdf else pdfmeta.extract_html_info)(data, c.name)
    except Exception:
        info = {"title": "", "author": "", "edition": "", "year": "", "pages": None}
    if c.status in ("Changed", "In Library") and c.book_id and crud.get_book(c.book_id):          # the Library has it already: its stored copy is replaced (Keep is decided in import_all)
        book = crud.get_book(c.book_id)
        dest = data_path(book["pdf_path"])
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not is_pdf:                                                      # the highlights made in the old stored page stay in the new one (study/hlstore.py)
            from study import hlstore
            try:
                data = hlstore.carry_over(dest.read_text(encoding="utf-8", errors="replace"), data.decode("utf-8", errors="replace")).encode("utf-8")
            except OSError:
                pass
        old_text = None
        if not is_pdf:
            try:
                old_text = dest.read_text(encoding="utf-8", errors="replace")
            except OSError:
                pass
        dest.write_bytes(data)                                              # the stored copy is ours to replace; the source file is untouched
        c.quiz_notice = None
        if old_text is not None:                                            # does the quiz of the new guide ask something else? Then the old record is erased and the student is told
            try:
                from study import quizrun
                changes = quizrun.quiz_discrepancies(old_text, data.decode("utf-8", errors="replace"))
                quizrun.clear_caches()
                if changes:
                    c.quiz_notice = quizrun.discrepancy_notice(book["title"], changes, quizrun.erase_changed(book, changes))
            except Exception:
                pass
        crud._exec("UPDATE books SET total_pages=? WHERE id=?", (info.get("pages"), c.book_id))
        try:
            from library import covers
            covers.remove_cover(c.book_id)
        except Exception:
            pass
        book_id = c.book_id
    else:
        PDF_DIR.mkdir(parents=True, exist_ok=True)
        dest = PDF_DIR / f"book_{uuid.uuid4().hex[:10]}{'.pdf' if is_pdf else '.html'}"
        dest.write_bytes(data)
        title = c.title.strip() or info.get("title") or Path(c.name).stem
        ids = c.course_ids or ([default_course] if default_course else [])
        year = info.get("year") or ("" if c.kind not in ("Lecture Notes", "Notes") else str(__import__("datetime").date.today().year))
        book_id = crud.add_book(title, info.get("author") or "", info.get("edition") or "", stored_path(dest), info.get("pages"), ids, c.kind, year, c.lecture, orig_name=c.name)
        if c.kind == "Syllabus" and is_pdf:
            try:
                syllabus.auto_build(ids, book_id, dest)
            except Exception:
                pass
    if remember:
        settings.remember_import_source(c.key, c.size, c.mtime, book_id)
    return book_id


def import_all(candidates, remember=False, default_course=None, kept=None, notices=None, progress=None):
    """Import the given candidates. Returns (new books, replaced books, [problems]). A file the Library has already and that is set to Keep is left out (its name is added to `kept` when
    a list is given); with `remember` it is still marked as seen, so an update does not offer it again. When a replaced guide has a different quiz, what was found and erased is added to `notices` (a list).
    `progress(done, total, name)` is called before each file (and with name None before the library backup at the end); when it returns True the import stops there (Cancel): the files
    already imported stay, the rest are not touched."""
    added = replaced = 0
    problems = []
    candidates = list(candidates)
    for n, c in enumerate(candidates):
        if progress and progress(n, len(candidates), c.name):
            problems.append(f"Cancelled: {len(candidates) - n} file{'s' if len(candidates) - n != 1 else ''} not imported.")
            break
        try:
            if c.book_id and c.existing == "Keep" and c.status in ("Changed", "In Library"):
                if remember:
                    settings.remember_import_source(c.key, c.size, c.mtime, c.book_id)
                if kept is not None:
                    kept.append(c.name)
                continue
            import_candidate(c, remember, default_course)
            if notices is not None and getattr(c, "quiz_notice", None):
                notices.append(c.quiz_notice)
            if c.status in ("Changed", "In Library") and c.book_id:
                replaced += 1
            else:
                added += 1
        except Exception as e:
            problems.append(f"{c.name}: {e}")
    if added or replaced:
        if progress:
            progress(len(candidates), len(candidates), None)
        try:
            from datafiles import libbackup
            libbackup.auto()
        except Exception:
            pass
    return added, replaced, problems


# ---------------------------------------------------------------- the confirmation page
STATUSES = ("New", "Changed", "In Library")


def tick_status(candidates, status, on):
    """Update Files: tick (or untick) every file of one status (New, Changed, In Library) and leave the others as they are; a ticked file the Library has already replaces its copy."""
    for c in candidates:
        if c.status == status:
            c.picked = bool(on)
            if on and c.book_id:
                c.existing = "Replace"


def select(candidates, which):
    """Tick (all), untick (none) or tick only the changed files (changed) of the list; "replace" and "keep" set what happens to the files the Library has already.
    The two modes of Update Files: "fresh" ticks the new and the changed files only (a changed one replaces its stored copy), "everything" ticks every file and replaces every stored copy."""
    for c in candidates:
        if which in ("fresh", "everything"):
            c.picked = which == "everything" or c.status != "In Library"
            if c.book_id:
                c.existing = "Replace"
        elif which in ("replace", "keep"):
            if c.book_id:
                c.existing = "Replace" if which == "replace" else "Keep"
        else:
            c.picked = True if which == "all" else False if which == "none" else c.status == "Changed"


def add_syllabus(course_id, name, data, part=None):
    """Add a syllabus file to the Library as the Syllabus of a course and read it: the grading breakdown, the letter-grade scale and the instructor are kept for the course page (an outline
    that was not typed by hand follows it). For one part of a merged course the data is kept for that part. Returns (book id, the data read or None)."""
    from library import syllabus
    before = syllabus.load(course_id)
    candidate = Candidate(key=name, name=name, size=len(data), mtime=0.0, status="New", kind="Syllabus", title=f"Syllabus ({part})" if part else "Syllabus", course_ids=[course_id],
                          reader=lambda: data)
    book_id = import_candidate(candidate)                                    # a pdf is read as it is added (syllabus.auto_build)
    if part:
        built = syllabus.load(course_id)
        if built:
            syllabus.save(course_id, built, part)
        if before:
            syllabus.save(course_id, before)
        else:
            (syllabus.DIR / f"{course_id}.json").unlink(missing_ok=True)
    return book_id, syllabus.load(course_id, part)
