"""The automatic panels beside a paper as small pages for a web view (they hold formulas, so MathJax draws them like the guides): the Homework / Exam Helper (each problem matched to the section of the course
notes it draws on, with a hint) and the Grade Explanation (the grade, the rubric of each problem, the grader's comments, the corrected answers). A click sends one of these words through the bridge
(`window.__saSend`): page:<n> (a page of this paper), select:<p3|c5>:<page>, open:<book>:<section>, file:<book>:<page>, toggle:<flag>."""
import base64
import html
import re

from core import crud
from core.database import data_path
from qtui import webchannel, webfont
from library import viewerdata as vd
from study import gradereport, hwassist, solcrop

MATHJAX = "https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-svg.js"


def _e(text):
    return html.escape(str(text), quote=True)


def _math(text, limit=None):
    """Text with $...$ formulas for the page: escaped, the formulas kept for MathJax."""
    return _e(hwassist.tex(hwassist.clean(text), limit=limit))                    # the $ signs stay: MathJax reads the text of the page, so < and & inside a formula are fine escaped


def wrap(body, c):
    """The page around a panel: the colors of the app, MathJax, and the bridge."""
    dark = c.get("mode", "dark") == "dark"
    return f"""<!doctype html><html><head><meta charset="utf-8">{webchannel.script_tag()}
<script>window.MathJax = {{tex: {{inlineMath: [['$', '$'], ['\\\\(', '\\\\)']]}}, svg: {{fontCache: 'global'}}}};</script>
<script async src="{MATHJAX}"></script>
<script>
(function () {{
  try {{ if (window.qt && qt.webChannelTransport) new QWebChannel(qt.webChannelTransport, function (ch) {{ var b = ch.objects.bridge; window.__saSend = function (m) {{ b.act(m); }}; }}); }} catch (e) {{}}
  document.addEventListener('click', function (e) {{
    var a = e.target.closest && e.target.closest('[data-a]'); if (!a) return;
    e.preventDefault(); if (window.__saSend) window.__saSend(a.getAttribute('data-a'));
  }});
}})();
</script>
<style>
{webfont.css()}
:root {{ color-scheme: {'dark' if dark else 'light'}; }}
body {{ margin: 0; padding: 14px 16px 30px; background: {c['bg']}; color: {c['text']}; font: 15px/1.5 "{c.get('font', 'Quicksand')}", "Quicksand", "Source Sans 3", "Segoe UI", "Helvetica Neue", Arial, sans-serif; }}
h2 {{ font-size: 20px; margin: 0 0 8px; }} h3 {{ font-size: 24px; margin: 8px 0; }}
.cap {{ font-size: 13px; opacity: .8; margin: 6px 0 10px; }}
.card {{ border: 1px solid {c['border']}; border-radius: 10px; padding: 10px 14px; margin: 10px 0; background: {c['card']}; }}
.row {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
.row .grow {{ flex: 1; min-width: 0; }}
a.act, button.act {{ color: {c['accent']}; background: none; border: none; cursor: pointer; font: inherit; padding: 2px 0; text-align: left; text-decoration: none; }}
a.act:hover, button.act:hover {{ text-decoration: underline; }}
button.btn {{ font: inherit; color: {c['text']}; background: {c['bg']}; border: 1px solid {c['border']}; border-radius: 8px; padding: 6px 12px; cursor: pointer; }}
button.btn:hover {{ border-color: {c['accent']}; }}
.red {{ color: #e5484d; }} .green {{ color: #3fb870; }}
.grader {{ border-left: 3px solid {c['border']}; padding: 2px 0 2px 10px; margin: 4px 0 6px 6px; opacity: .92; }}
details.hint {{ margin: 4px 0 4px 18px; }} details.hint summary {{ cursor: pointer; color: {c['accent']}; }}
.part {{ margin: 8px 0 2px 6px; }}
.tag::before {{ content: "\\1F4D6  "; }} .ex::before {{ content: "\\1F9EE  "; }}
img {{ max-width: 100%; border: 1px solid {c['border']}; border-radius: 6px; margin: 4px 0; background: #fff; }}
</style></head><body>{body}</body></html>"""


def _act(label, action, cls="act", title=""):
    return f'<button class="{cls}" data-a="{_e(action)}" title="{_e(title)}">{label}</button>'


def _tags(tags, kind="tag", limit=2):
    return "".join(f'<div class="{kind}">{_act(_e(label), f"open:{note_id}:{sec_id}", title="open this note at that section" if kind == "tag" else "open a similar worked example in the notes")}</div>'
                   for label, note_id, sec_id in tags[:limit])


# ---------------------------------------------------------------------------------------------------------- helper
def helper_body(book):
    exam = book["kind"] in ("Exam", "Practice Exam")
    course = crud.get_course(book["course_ids"][0])
    try:
        problems = hwassist.analyze(book, course, crud.list_books())
    except Exception:
        problems = []
    out = [f"<h2>{'Exam Helper' if exam else 'Homework Helper'}</h2>"]
    solution = vd.sibling(book, ("Exam Solution",) if exam else ("Homework Solution",))
    if solution:
        out.append(_act("Open Solution", f"file:{solution['id']}:1", "btn", "open the solution file of this homework") + "<br><br>")
    if not problems:
        out.append('<div class="cap">No numbered problems were found in this file.</div>')
        return "".join(out)
    out.append('<div class="cap">Each problem is matched to the section of your course notes that it draws on. A hint is built from that section. The match is automatic, so check the section before relying on it.</div>')
    for pr in problems:
        head = f'<div class="row"><div class="grow"><b>{pr["id"]}.</b> {_math(pr["title"])}</div>{_act(f"Page {pr["page"]}", f"page:{pr["page"]}")}</div>'
        hint = f'<details class="hint"><summary>Hint</summary>{_math(pr["hint"])}</details>' if pr.get("hint") else ""
        parts = []
        for part in pr["parts"]:
            ph = f'<details class="hint"><summary>Hint</summary>{_math(part["hint"])}</details>' if part.get("hint") else ""
            extra = ""
            if part.get("tags") and part["tags"][:1] != pr["tags"][:1]:
                extra += _tags(part["tags"], limit=1)
            if part.get("examples") and part["examples"][:1] != (pr.get("examples") or [])[:1]:
                extra += _tags(part["examples"], "ex", 1)
            parts.append(f'<div class="part"><b>{_e(part["id"])})</b> {_math(part["text"], limit=170)}{ph}{extra}</div>')
        out.append(f'<div class="card">{head}{hint}{_tags(pr["tags"])}{_tags(pr.get("examples") or [], "ex")}{"".join(parts)}</div>')
    return "".join(out)


# ---------------------------------------------------------------------------------------------------------- grade
def grade_header(book):
    """(links html, total text or None): the buttons to the problem file and the solution, and the grade."""
    exam = book["kind"] == "Graded Exam"
    problem_file = vd.sibling(book, ("Exam",) if exam else ("Homework",))
    solution = vd.sibling(book, ("Exam Solution",) if exam else ("Homework Solution",))
    data = gradereport.load(book["id"])
    links = ""
    if problem_file:
        links += _act("Open Exam" if exam else "Open Homework", f"file:{problem_file['id']}:1", "btn", "open the problem file") + " "
    if solution:
        links += _act("Open Solution", f"file:{solution['id']}:1", "btn", "open the solution file")
    if not data or not data.get("total"):
        return links, None
    got, of = data["total"]
    return links, f"{got:g} / {of:g} ({got / of:.0%})"


def grade_body(book, open_flags=()):
    data = gradereport.load(book["id"])
    exam = book["kind"] == "Graded Exam"
    links, total = grade_header(book)
    out = ["<h2>Grade Explanation</h2>", f'<div class="row">{links}</div>']
    if total is None:
        rec = vd.recorded_grade(book)
        if rec:                                                          # graded by hand and entered in the app (Add Grade)
            out.append(f"<h3>{rec[0]:g} / {rec[1]:g} ({rec[0] / rec[1]:.0%})</h3>")
            out.append('<div class="cap">The grade is the one you entered in the app. The grader\'s comments are on the paper.</div>')
        else:
            out.append('<div class="cap">Not graded yet.</div>')
        return "".join(out)
    got, of = data["total"]
    out.append(f"<h3>{_e(total)}</h3>")
    problem_file = vd.sibling(book, ("Exam",) if exam else ("Homework",))
    solution = vd.sibling(book, ("Exam Solution",) if exam else ("Homework Solution",))
    analysis = {}
    if problem_file and problem_file["course_ids"]:
        try:
            analysis = {str(a["id"]): a for a in hwassist.analyze(problem_file, crud.get_course(problem_file["course_ids"][0]), crud.list_books())}
        except Exception:
            analysis = {}
    out.append(f'<div class="cap">Source: {_e(data["source"])}. Click a problem, a line or a comment to see it marked on your paper.</div>')
    for text in data.get("general") or []:
        out.append(f'<div class="red">{_e(text)}</div>')
    problems, comments = data.get("problems") or [], data.get("comments") or []
    by_id = {c["id"]: c for c in comments}
    if not problems and not comments and not data.get("general"):
        out.append(f'<div class="cap">{"Full marks." if got >= of else "Canvas shows only the total for this one, with no comments."}</div>')
    for pr in problems:
        cost = pr["max"] - pr["score"]
        score = f'<b class="{"red" if cost > 0 else "green"}">{pr["score"]:g} / {pr["max"]:g}</b>'
        sol = _act(f"Solution p. {pr['solution_page']}", f"file:{solution['id']}:{pr['solution_page']}", title="open this problem in the solution") if pr.get("solution_page") and solution else ""
        card = [f'<div class="row"><div class="grow">{_act(_e(pr["title"]), f"select:p{pr["n"]}:{pr.get("page") or 0}", title="show this problem on your paper")}<br>{score}</div>{sol}</div>']
        tagged = analysis.get(str(pr["n"]))
        if tagged and tagged.get("tags"):
            card.append(_tags(tagged["tags"]))
        if tagged and tagged.get("examples"):
            card.append(_tags(tagged["examples"], "ex"))
        for k, it in enumerate(pr["items"]):
            note = by_id.get(it.get("comment"))
            label = f'<span class="red">{_e(it["text"])}</span>' if it["lost"] else _e(it["text"])
            target = (f"c{note['id']}", note["page"]) if note and note.get("page") else (f"p{pr['n']}", pr.get("page"))
            card.append(f'<div>{_act(label, f"select:{target[0]}:{target[1] or 0}", title="show this on your paper")}</div>')
            if note:
                card.append(f'<div class="grader"><b>Grader:</b> {_e(note["text"])}</div>')
            part = re.match(r"(?:[\d.]+ pts? )?([a-e])\)", it["text"])
            if it["lost"] and part and tagged:
                sub = next((x for x in tagged.get("parts") or [] if x["id"] == part.group(1) and x.get("tags")), None)
                if sub and sub["tags"][:1] != (tagged.get("tags") or [])[:1]:
                    card.append(_tags(sub["tags"], limit=1))
        feedback = [c for c in comments if c.get("problem") == pr["n"]]
        if solution and pr.get("solution_page") and (cost > 0 or feedback):
            flag = f"p{pr['n']}"
            opened = flag in open_flags
            card.append("<div>" + _act("Hide Corrected Answer" if opened else "Show Corrected Answer", f"toggle:{flag}", "btn", "the solution's answer to this problem, with the grader's comments") + "</div>")
            if opened:
                card.append(_corrected(pr, problems, solution, by_id))
        out.append(f'<div class="card">{"".join(card)}</div>')
    if exam and not problems and analysis:
        out.append('<h2>Problems</h2><div class="cap">Canvas gives only the total for this exam. Each problem below links to the notes it draws on.</div>')
        for pid, a in analysis.items():
            out.append(f'<div class="card"><b>{_e(pid)}.</b> {_math(a["title"])}{_tags(a.get("tags") or [])}</div>')
    for note in comments:
        if problems and any(it.get("comment") == note["id"] for pr in problems for it in pr["items"]):
            continue
        label = f"Page {note['page']}: {note['text']}" if note.get("page") else note["text"]
        out.append(f'<div>{_act(_e(label), f"select:c{note["id"]}:{note.get("page") or 0}", title="show where the grader marked this")}</div>')
    return "".join(out)


def _corrected(pr, problems, solution, by_id):
    """The exact parts of the solution behind each lost or commented line, cut out of the solution file as pictures."""
    sol_path = data_path(solution["pdf_path"])
    try:
        mtime = sol_path.stat().st_mtime
    except OSError:
        return '<div class="cap">The solution file is missing.</div>'
    pages = tuple(vd.solution_pages(pr, problems, solution.get("total_pages") or 1))
    wanted = [it for it in pr["items"] if it["lost"] or it.get("comment")] or [None]
    out, shown = [], set()
    for it in wanted:
        text = it["text"] if it else pr["title"]
        part = re.match(r"(?:[\d.]+ pts? )?([a-e])\)", text)
        target = part.group(1) if part else ("implications" if "implication" in text.lower() else "analysis")
        if target in shown:
            continue
        shown.add(target)
        label = {"implications": "Implications", "analysis": "Solution"}.get(target, f"Part {target})")
        out.append(f"<div><b>{_e(label)}</b> in the solution" + (f" · {_e(text)}" if it else "") + "</div>")
        note = by_id.get(it.get("comment")) if it else None
        if note:
            out.append(f'<div class="grader"><b>Grader:</b> {_e(note["text"])}</div>')
        found = solcrop.crops(str(sol_path), mtime, pages, target)
        for pg, png in found:
            out.append(f'<div class="cap">Solution, page {pg}</div><img src="data:image/png;base64,{base64.b64encode(png).decode()}">')
        if not found:
            out.append('<div class="cap">This part could not be cut out of the solution file.</div>' + _act(f"Open Solution p. {pr['solution_page']}", f"file:{solution['id']}:{pr['solution_page']}"))
    return "".join(out)
