"""What the viewer of a Library file needs to know, without any widget (moved out of `views/library_view.py`, which imports it under the old names): which files belong together (a problem file, its solution,
its helper, its graded paper), what a link in a written page means, and the boxes to mark on a paper for a problem of a helper or a comment of the grader."""
import re

from core import crud
from core.database import data_path
from study import gradereport, hwassist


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
    found = [b for b in crud.list_books() if b["kind"] in kinds and set(b["course_ids"]) & set(book["course_ids"]) and pair_key(b) == key]
    return min(found, key=lambda b: ("practice" in b["title"].lower(), b["id"])) if found else None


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


def grade_marks(book, path, sel):
    """Boxes to draw on the paper for the clicked problem: its heading, a bar on its other pages, and the places the grader marked.
    The clicked one is emphasised."""
    data = gradereport.load(book["id"])
    if not data or not sel:
        return []
    comments = {c["id"]: c for c in data.get("comments") or []}
    problems = {pr["n"]: pr for pr in data.get("problems") or []}
    if sel.startswith("c") and int(sel[1:]) in comments:
        pn = comments[int(sel[1:])].get("problem")
    else:
        pn = int(sel[1:]) if sel[1:].isdigit() else None
    pr = problems.get(pn)
    sizes = page_sizes(path, {c.get("page") for c in comments.values() if c.get("page")} | set((pr or {}).get("pages") or []))
    marks = []
    if pr:
        for pg in pr.get("pages") or []:
            if pg not in sizes:
                continue
            W, H = sizes[pg]
            first = pg == pr.get("page")
            marks.append({"n": f"{pn}", "label": pr["title"] + ("" if first else " (continued)"), "md": "", "page": pg - 1,
                          "size": (W, H), "sentence": not first, "active": sel == f"p{pn}",
                          "rect": (W * 0.05, H * 0.05, W * 0.95, H * 0.17) if first else (6, 8, 22, H - 8)})
    for c in comments.values():
        if (pr and c.get("problem") != pn) or not c.get("pos") or c.get("page") not in sizes:
            continue
        if not pr and sel != f"c{c['id']}":
            continue
        W, H = sizes[c["page"]]
        x, y = c["pos"]
        marks.append({"n": f"{c['id']}", "label": c["text"][:70], "md": "", "page": c["page"] - 1, "size": (W, H), "sentence": True,
                      "active": sel == f"c{c['id']}", "rect": (x - 20, y - 14, x + 20, y + 14)})
    return marks
