"""What the viewer of a Library file needs to know, without any widget (moved out of `views/library_view.py`, which imports it under the old names): which files belong together (a problem file, its solution,
its helper, its graded paper), what a link in a written page means, and the boxes to mark on a paper for a problem of a helper or a comment of the grader."""
import re
from functools import lru_cache

from core import crud
from core.database import data_path
from study import gradereport, hwassist


EXPLANATIONS = ("Grade Explanation", "Exam Grade Explanation")
_EXAM_TITLE = re.compile(r"midterm|final|exam", re.I)


def graded_paper(explanation):
    """The paper that goes on the left of a written grade explanation: the graded PDF (a Gradescope copy or one the grader marked), and when there is none the paper as it was handed in (the
    homework or exam file of the same number). None when the course has neither."""
    exam = explanation["kind"] == "Exam Grade Explanation"
    for kinds in (("Graded Exam",) if exam else ("Graded Homework",)), (("Exam",) if exam else ("Homework",)):
        b = sibling(explanation, kinds)
        if b and str(b["pdf_path"]).lower().endswith(".pdf"):
            return b
    return None


def recorded_grade(book):
    """(score, points) typed in the app for the homework or exam this file belongs to (Add Grade), or None."""
    key = pair_key(book)
    if not key:
        return None
    exam = book["kind"] in ("Graded Exam", "Exam", "Exam Grade Explanation", "Practice Exam")
    for cid in book.get("course_ids") or []:
        rows = ([e for e in crud.list_events("2000-01-01", "2100-12-31") if e["course_id"] == cid and _EXAM_TITLE.search(e["title"])] if exam else crud.list_homework(cid))
        for r in rows:
            if r.get("score") is not None and r.get("points") and pair_key({"title": r["title"], "lecture": ""}) == key:
                return r["score"], r["points"]
    return None


def lecture_note(book, lecture):
    """The course's notes file for a lecture (chapter) number, or None."""
    for b in sorted(crud.list_books(), key=lambda b: b["kind"] != "Notes"):
        if (b["kind"] in ("Notes", "Lecture Notes") and set(b["course_ids"]) & set(book["course_ids"])
                and lecture in re.findall(r"\d+", b.get("lecture") or "")):
            return b
    return None


def doc_target(book, text):
    """The Library file that a link named like "Midterm 2 Preparation", "Homework 4 Grades", "Midterm 1 Reflection" or "Homework 5 Helper"
    means, in the course of `book`: the preparation or reflection page itself, the graded paper (it shows the explanation beside it), or
    the problem file (it shows the helper beside it). None if the name says nothing."""
    t = re.sub(r"\s+", " ", text.replace("\u2197", " ")).strip().lower()
    num = re.search(r"(homework|hw|problem set|midterm|exam|quiz|test)\s*#?\s*(\d+)", t)
    key = num.group(2) if num else ("final" if "final" in t else None)
    if not key:
        return None
    homework = bool(re.search(r"homework|\bhw\b|problem set", t))
    if "reflection" in t:
        kinds = ("Exam Reflection",)
    elif "prepar" in t:
        kinds = ("Exam Preparation",)
    elif "helper" in t or "hint" in t:
        kinds = ("Homework",) if homework else ("Exam",)
    elif "grade" in t or "explanation" in t:
        kinds = ("Graded Homework",) if homework else ("Graded Exam",)
    elif "solution" in t:
        kinds = ("Homework Solution",) if homework else ("Exam Solution",)
    elif not homework:
        kinds = ("Exam Preparation",)                    # just "Midterm 2" or "Midterm 2 page": the exam's preparation page
    else:
        return None
    if kinds in (("Graded Homework",), ("Graded Exam",)):
        kinds += ("Grade Explanation",) if homework else ("Exam Grade Explanation",)           # a grade explanation without a graded paper is the graded page too
    found = [b for b in crud.list_books() if b["kind"] in kinds and set(b["course_ids"]) & set(book["course_ids"]) and pair_key(b) == key]
    return min(found, key=lambda b: ("practice" in b["title"].lower(), b["kind"] in EXPLANATIONS, b["id"])) if found else None


def problem_info(book):
    """{problem number: parsed problem} of a homework or exam file."""
    path = data_path(book["pdf_path"])
    try:
        return {str(x["id"]): x for x in hwassist.parse_problems(str(path), path.stat().st_mtime)}
    except Exception:
        return {}


def find_text(page, text):
    """The first place a start of this text appears on a PDF page, or None (the start is tried at several lengths)."""
    text = re.sub(r"\s+", " ", text).strip()
    for n in (32, 20, 12):
        hits = page.search_for(text[:n]) if len(text) >= 6 else []
        if hits:
            return hits[0]
    return None


def problem_marks(book, path, sel):
    """The box to draw on the problem file around the heading of the problem, or the lines of the part, picked in the written helper."""
    m = re.fullmatch(r"p(\d+)([a-z]?)", sel or "")
    found = problem_info(book).get(m.group(1)) if m else None
    if not found:
        return []
    part = next((q for q in found.get("parts") or [] if q["id"] == m.group(2)), None) if m.group(2) else None
    target = part or found
    sizes = page_sizes(path, {target["page"]})
    if target["page"] not in sizes:
        return []
    W, H = sizes[target["page"]]
    rect, label = (W * 0.05, H * 0.05, W * 0.95, H * 0.12), found["title"]        # the top of the page when nothing is found
    try:
        import pymupdf
        page = pymupdf.open(path)[target["page"] - 1]
        if part:
            hit = find_text(page, part["text"])
            if hit:
                later = [h.y0 for q in found["parts"] if q["id"] > part["id"] and q["page"] == part["page"]
                         for h in [find_text(page, q["text"])] if h and h.y0 > hit.y0]
                lines = min(4, max(1, len(re.sub(r"\s+", " ", part["text"])) // 85 + 1))
                bottom = (min(later) - 2) if later else hit.y0 + 15 * lines
                rect, label = (hit.x0 - 30, hit.y0 - 3, W * 0.95, bottom), f"{found['id']}{part['id']})"
        else:
            hit = find_text(page, found["title"])
            if hit:
                rect = (W * 0.05, hit.y0 - 5, W * 0.95, hit.y1 + 5)
    except Exception:
        pass
    return [{"n": f"{found['id']}{part['id'] if part else ''}", "label": label, "md": "", "page": target["page"] - 1, "size": (W, H),
             "sentence": False, "active": True, "rect": rect}]


def pair_key(book):
    """What pairs a graded file, a solution, a helper ... with its problem file: the homework or exam number, or "final"."""
    title, tag = crud.strip_part(book["title"]), crud.part_tag(book["title"])      # a part tag ("(MA 266)") keeps the parts of a merged course apart
    m = re.search(r"\d+", book.get("lecture") or "") or re.search(
        r"(?:homework|hw|problem\s*set|assignment|mid[\s_\-]*term|exam|quiz|test)\s*#?\s*(\d+)", title, re.I) or re.search(r"\d+", title)
    key = m.group(m.lastindex or 0) if m else ("final" if "final" in title.lower() else None)
    return f"{key}|{tag}" if key and tag else key


def sibling(book, kinds):
    """The file of the same course and number as this one: the problem file, the solution, the helper, the graded paper ..."""
    key = pair_key(book)
    if not key:
        return None
    for b in crud.list_books():
        if (b["id"] != book["id"] and b["kind"] in kinds and set(b["course_ids"]) & set(book["course_ids"]) and pair_key(b) == key
                and ("practice" in b["title"].lower()) == ("practice" in book["title"].lower())):
            return b
    return None


def solution_pages(pr, problems, total):
    """The pages of the solution file that answer one problem: from its start to the page before the next problem's."""
    start = pr.get("solution_page")
    later = sorted(p["solution_page"] for p in problems if p.get("solution_page") and p["solution_page"] > (start or 0))
    end = (later[0] - 1) if later else min(total, (start or 1) + 4)
    return list(range(start, max(start, end) + 1)) if start else []


def page_sizes(path, pages):
    import pymupdf
    try:
        doc = pymupdf.open(path)
        return {pg: (doc[pg - 1].rect.width, doc[pg - 1].rect.height) for pg in pages if 1 <= pg <= doc.page_count}
    except Exception:
        return {}


LOST, KEPT = "#d64545", "#2e9e5b"                 # a problem that cost points, a problem with full marks
_PLACE = re.compile(r"(p\d+[a-z]?|c\d+|ec|x)@(\d+)(?:,(\d+(?:\.\d+)?))?(?:,(\d+(?:\.\d+)?))?")


def parse_place(text):
    """(key, page, y, x) of "p2@3,40" (a problem, part, comment or the extra credit, the page of the graded paper, and how far down and across that page in percent; y and x may be None), or
    None. `text` may also be only "@3,40"."""
    m = _PLACE.fullmatch(text if "@" in text and not text.startswith("@") else "x" + text) if "@" in text else None
    if not m:
        return None
    return m.group(1), int(m.group(2)), (float(m.group(3)) if m.group(3) else None), (float(m.group(4)) if m.group(4) else None)


def parse_places(text):
    """{key: (page, y, x)} of what a written grade explanation says about the graded paper: "p1@1;p2@3,40;c1@4,55,30;x@5,20". The unnamed places (rubric lines) get the keys x0, x1 ..."""
    out, n = {}, 0
    for piece in (text or "").split(";"):
        got = parse_place(piece.strip())
        if not got:
            continue
        key = got[0]
        if key == "x":
            key, n = f"x{n}", n + 1
        out.setdefault(key, got[1:])
    return out


def stored_places(book_id):
    """{key: (page, y, x)}: the places of a graded paper the student set by hand (Set Place on Paper), kept with the paper's grade data."""
    data = gradereport.load(book_id) or {}
    return {k: (int(v[0]), v[1], v[2]) for k, v in (data.get("places") or {}).items() if v and v[0]}


def save_place(book_id, key, page, y=None, x=None):
    """Remember where a problem or a comment is on a graded paper that has no grade report."""
    data = gradereport.load(book_id) or {"source": "places", "total": None, "problems": [], "comments": [], "general": []}
    data.setdefault("places", {})[key] = [int(page), y, x]
    gradereport.save(book_id, data)


def place_marks(path, places, sel=None, clicked=None):
    """The marks of a graded paper that has no grade report, from the places its written grade explanation names (`parse_places`): a box with the name of each problem where it starts, a
    numbered badge on each comment of the grader, a thin band on every other place (a rubric line). `sel` is emphasised; `clicked` (page, y, x) is the place of the click when the page named
    one that is not in `places` (a line inside a card)."""
    places = dict(places or {})
    if sel and clicked and clicked[0] and places.get(sel) != tuple(clicked):
        places["click"] = tuple(clicked)
    sizes = page_sizes(path, {p[0] for p in places.values()})
    marks = []
    for key, (pg, y, x) in places.items():
        if pg not in sizes:
            continue
        W, H = sizes[pg]
        at = None if y is None else H * y / 100.0
        base = {"n": key, "md": "", "page": pg - 1, "size": (W, H), "active": key == sel or key == "click"}
        if key[0] == "c" and key[1:].isdigit():
            cx, cy = W * (x if x is not None else 92) / 100.0, (at if at is not None else H * 0.1)
            marks.append({**base, "label": key[1:], "sentence": False, "badge": True, "color": LOST, "rect": (cx - 20, cy - 14, cx + 20, cy + 14)})
        elif key == "ec" or (key[0] == "p" and key[1:2].isdigit()):
            m = re.fullmatch(r"p(\d+)([a-z]?)", key)
            label = "Extra Credit" if key == "ec" else f"Problem {m.group(1)}" + (f" {m.group(2)})" if m.group(2) else "")
            rect = (W * 0.05, H * 0.05, W * 0.95, H * 0.17) if at is None else (W * 0.05, max(0, at - H * 0.02), W * 0.95, min(H, at + H * 0.07))
            marks.append({**base, "label": label, "sentence": False, "chip": True, "rect": rect})
        else:                                                               # a line of the rubric, or the place that was clicked
            cy = at if at is not None else H * 0.1
            marks.append({**base, "label": "", "sentence": True, "color": LOST if key != "click" else None, "rect": (W * 0.05, cy - H * 0.012, W * 0.95, cy + H * 0.012)})
    return marks


@lru_cache(maxsize=32)
def _report_pages(path, mtime):
    import pymupdf
    with pymupdf.open(path) as doc:
        return next((i for i, p in enumerate(doc) if "Question assigned to the following page" in p.get_text()), 0)


def report_offset(path):
    """How many pages of a Gradescope graded copy come before the student's own pages (the grade report). The pages in the saved report (`gradereport`) count from the first student page, so this is
    added to show them on the PDF; 0 for a paper with no such report pages."""
    try:
        return _report_pages(str(path), data_path_mtime(path))
    except Exception:
        return 0


def data_path_mtime(path):
    from pathlib import Path
    return Path(path).stat().st_mtime


def grade_marks(book, path, sel=None):
    """The grader's marks on the paper, all of them at once: for each problem a box round its heading with the score (red when points were lost, green for full marks) and a bar on its other
    pages, and a numbered red badge on every place the grader commented. The problem or comment `sel` ("p2", "c5"; None = nothing picked) is emphasised."""
    data = gradereport.load(book["id"])
    if not data:
        return []
    comments = {c["id"]: c for c in data.get("comments") or []}
    problems = {pr["n"]: pr for pr in data.get("problems") or []}
    if sel and sel.startswith("c") and sel[1:].isdigit() and int(sel[1:]) in comments:
        pn = comments[int(sel[1:])].get("problem")
    else:
        pn = int(sel[1:]) if sel and sel[1:].isdigit() else None
    off = report_offset(path)                                                  # the report pages come first in a Gradescope copy
    pages = {c.get("page") + off for c in comments.values() if c.get("page")}
    for pr in problems.values():
        pages |= {p + off for p in pr.get("pages") or []}
    sizes = page_sizes(path, pages)
    marks = []
    for pr in problems.values():
        cost = (pr.get("max") or 0) - (pr.get("score") or 0)
        color = LOST if cost > 0 else KEPT
        if pr.get("score") is not None and pr.get("max") is not None:
            score = f" · {pr['score']:g}/{pr['max']:g}" if pr["max"] else f" · +{pr['score']:g} extra credit"          # extra credit has no maximum
        else:
            score = ""
        for rel in pr.get("pages") or []:
            pg = rel + off
            if pg not in sizes:
                continue
            W, H = sizes[pg]
            first = rel == pr.get("page")
            marks.append({"n": f"{pr['n']}", "label": f"{pr['title']}{score}" + ("" if first else " (continued)"), "md": "", "page": pg - 1, "size": (W, H), "sentence": not first,
                          "active": pn == pr["n"], "chip": first, "color": color, "rect": (W * 0.05, H * 0.05, W * 0.95, H * 0.17) if first else (6, 8, 22, H - 8)})
    for c in comments.values():
        if not c.get("pos") or (c.get("page") or 0) + off not in sizes:
            continue
        W, H = sizes[c["page"] + off]
        x, y = c["pos"]
        marks.append({"n": f"{c['id']}", "label": str(c["id"]), "md": "", "page": c["page"] + off - 1, "size": (W, H), "sentence": False, "badge": True, "color": LOST,
                      "active": sel == f"c{c['id']}", "rect": (x - 20, y - 14, x + 20, y + 14)})
    return marks
