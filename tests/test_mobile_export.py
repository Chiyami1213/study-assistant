"""Export for Phone and Import Phone Results: the zip the phone app reads, and the quiz results that come back from it."""
import json
import zipfile
from datetime import date

import pytest

from core import crud
from core.database import PDF_DIR, stored_path
from datafiles import mobile_export as ME, mobile_results as MR

pytestmark = pytest.mark.usefixtures("fresh_data")

NOTE = r"""<!DOCTYPE html><html><head><title>Bernoulli</title>
<script id="MathJax-script" async src="https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-svg.js"></script></head><body>
<section id="mindmap"><h2>Mind Map</h2></section>
<section id="s1"><h2>Energy along a streamline</h2><h3 id="s1-1">A</h3><p>See slide 14.</p></section>
<section id="eqsheet"><h2>Equation Sheet</h2></section>
<section id="quiz"><h2>Quiz</h2><div id="qBox"></div><div id="speed"><div id="srBox"></div></div>
<div id="cbr"><details class="cb"><summary><span class="cbq">Write: Bernoulli</span></summary><div class="cba">$$p+\tfrac12\rho V^2=C$$</div></details></div></section>
<script>const Q = [["s1-1", "What rises?", ["p","V"], 1, "because", "hint"], ["s1-1","Who?",["c","d"],0,"e"]];</script>
<script>(function(){var BANK=[["q1",["y","n","m"],0,"e1"],["q2",["y","n","m"],1,"e2"],["q3",["y","n"],0,"e3"]],KEY='k',N=2,LIMIT=90;})();</script>
<script type="application/json" id="sa-highlights">{"key": "sg:Bernoulli:highlights", "value": "[1,2]"}</script>
</body></html>"""


def _setup():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    cid = crud.add_course("AE 2010", "Fluid Mechanics", "Fall 2026", 0, "Active")
    note = PDF_DIR / "book_phone.html"
    note.write_text(NOTE, encoding="utf-8")
    nid = crud.add_book("Bernoulli Equation", "", "", stored_path(note), None, [cid], "Notes", "2026", "4")
    slides = PDF_DIR / "book_slides.pdf"
    slides.write_bytes(b"%PDF-1.4\n% slides\n")
    sid = crud.add_book("Lecture 4 slides", "", "", stored_path(slides), 3, [cid], "Lecture Notes", "2026", "4")
    big = PDF_DIR / "book_text.pdf"
    big.write_bytes(b"%PDF-1.4\n% textbook\n")
    tid = crud.add_book("Fox and McDonald", "", "", stored_path(big), 900, [cid], "Textbook", "2020")
    crud.add_homework(cid, "Homework 12", "2026-12-27", "", "")
    crud.add_event("Final exam", "2026-12-28", cid, "09:00")
    return cid, nid, sid, tid


def test_the_zip_holds_the_manifest_and_the_chosen_files(tmp_path):
    cid, nid, sid, tid = _setup()
    out = ME.export(tmp_path, today=date(2026, 12, 23))
    assert out.name.startswith("StudyAssistant-Phone-") and out.suffix == ".zip" and not list(tmp_path.glob("*.part"))
    with zipfile.ZipFile(out) as z:
        names = set(z.namelist())
        data = json.loads(z.read("manifest.json"))
        page = z.read(f"files/{nid}.html").decode("utf-8")
        assert z.getinfo(f"files/{sid}.pdf").compress_type == zipfile.ZIP_STORED
    assert f"files/{tid}.pdf" not in names                                     # a textbook stays on the PC unless it is ticked
    assert data["format"] == ME.FORMAT and data["version"] == ME.FORMAT_VERSION and data["today"] == "2026-12-23"
    course = data["courses"][0]
    assert course["name"] == "Fluid Mechanics" and [h["title"] for h in course["homework"]] == ["Homework 12"] and [e["title"] for e in course["exams"]] == ["Final exam"]
    note = next(b for b in data["books"] if b["id"] == nid)
    assert [p["key"] for p in note["parts"]] == ["notes", "mindmap", "eqsheet", "quiz"] and note["label"] == "Lec 4"
    assert note["slides"].get("") == sid                                        # a slide number opens this deck
    assert "dark" in data["appearance"] and data["appearance"]["dark"]["bg"]


def test_the_page_is_ready_for_the_phone(tmp_path):
    cid, nid, sid, tid = _setup()
    with zipfile.ZipFile(ME.export(tmp_path)) as z:
        page = z.read(f"files/{nid}.html").decode("utf-8")
    assert "__SA_MATHJAX__" in page and "cdn.jsdelivr.net/npm/mathjax" not in page          # MathJax from the copy inside the app: works offline
    assert 'var MODE = "__SA_MODE__"' in page and 'name="viewport"' in page and 'id="sa-phone"' in page
    assert "sa-highlights" not in page and '"sg:Bernoulli:highlights": "[1,2]"' in page      # the saved highlights are set again before the page runs


def test_every_quiz_of_a_chapter_is_in_the_manifest():
    cid, nid, sid, tid = _setup()
    data = ME.manifest(today=date(2026, 12, 23))
    chapters = data["quizzes"][str(cid)]
    assert [c["book_id"] for c in chapters] == [nid]
    parts = chapters[0]["parts"]
    assert set(parts) == {"concept", "speed", "closed"}
    assert [q["q"] for q in parts["concept"]] == ["What rises?", "Who?"] and parts["concept"][0]["a"] == 1
    assert parts["speed"]["n"] == 2 and len(parts["speed"]["questions"]) == 3 and parts["speed"]["limit"] > 0
    assert parts["closed"][0]["kind"] == "open" and "Bernoulli" in parts["closed"][0]["q"]
    assert not any(k.startswith("_") for q in parts["concept"] for k in q)
    json.dumps(data)                                                            # everything is plain JSON


def test_kinds_and_courses_choose_the_files():
    cid, nid, sid, tid = _setup()
    other = crud.add_course("MATH 1", "Calc", "Fall 2026", 0, "Active")
    assert {b["id"] for b in ME.chosen_books()} == {nid, sid}
    assert {b["id"] for b in ME.chosen_books(kinds={"Textbook"})} == {tid}
    assert ME.chosen_books(courses={other}) == []
    assert ME.estimate()["files"] == 2


def test_phone_results_are_added_once_and_count_like_quizzes_on_the_pc(tmp_path):
    cid, nid, sid, tid = _setup()
    results = {"format": MR.FORMAT, "version": 1, "attempts": [
        {"course_id": cid, "book_id": nid, "part": "concept", "correct": 9, "total": 12, "taken_at": "2026-12-23T11:40:00Z", "answers": [{"q": 0, "ok": True}]},
        {"course_id": cid, "book_id": nid, "part": "speed", "correct": 2, "total": 2, "taken_at": "2026-12-23T11:45:00Z"},
        {"course_id": cid, "book_id": 99999, "part": "concept", "correct": 1, "total": 2, "taken_at": "2026-12-23T11:50:00Z"}]}
    f = tmp_path / "phone-results.json"
    f.write_text(json.dumps(results), encoding="utf-8")
    first = MR.merge(MR.read(f))
    assert (first["added"], first["skipped_missing"]) == (2, 1)
    again = MR.merge(MR.read(f))
    assert (again["added"], again["skipped_same"]) == (0, 2)                    # importing the same file twice adds nothing
    s = crud.quiz_stats(cid)[nid]
    assert (s["last_correct"], s["last_total"]) == (11, 14) and set(s["parts"]) == {"concept", "speed"}
    assert crud.quiz_attempts(cid, nid, "concept")[0]["taken_at"] == "2026-12-23 11:40:00"
    assert "2 quiz attempts added" in MR.summary(first)


def test_a_file_that_is_not_phone_results_is_refused(tmp_path):
    f = tmp_path / "x.json"
    f.write_text('{"hello": 1}', encoding="utf-8")
    with pytest.raises(RuntimeError):
        MR.read(f)


def test_work_ticked_on_the_phone_is_done_on_the_pc():
    cid, nid, sid, tid = _setup()
    hw = crud.list_homework(cid)[0]
    MR.merge({"format": MR.FORMAT, "done": [{"kind": "Homework", "id": hw["id"]}]})
    assert crud.list_homework(cid)[0]["status"] == "verified"


def test_the_schedule_starts_at_the_first_day_of_a_term_that_just_ended():
    from core import settings
    settings.add_term("Fall 2026", "2026-08-24", "2026-12-08", "2026-12-18", make_active=True)
    assert ME.schedule_start(date(2026, 12, 23)) == date(2026, 8, 24)          # the whole fall term, finals included
    assert ME.schedule_start(date(2028, 9, 1)) == date(2028, 8, 18)            # a term long over is left out: two weeks back


def test_tasks_and_terms_changed_on_the_phone_reach_the_pc_once(tmp_path):
    from core import settings
    from planner import task_store
    course = crud.add_course("AE 2010", "Fluid Mechanics", "Fall 2026", 0, "Active")
    keep = task_store.add_task("Lab report", course, "Lab")
    gone = task_store.add_task("Old reading", course, "Reading")
    settings.add_term("Fall 2026", "2026-08-24", "2026-12-08", "2026-12-18", make_active=True)
    manifest = ME.manifest()
    assert [t["name"] for t in manifest["terms"]] == ["Fall 2026"] and manifest["terms"][0]["active"]
    assert {t["title"] for t in manifest["tasks"]} == {"Lab report", "Old reading"}
    results = {"format": MR.FORMAT, "attempts": [], "done": [], "changes": [
        {"kind": "task", "op": "add", "ref": "p-abc", "fields": {"title": "Read ch 5", "course_id": course, "category": "Reading", "due": "2027-01-15T15:00:00Z", "estimate": 90}},
        {"kind": "task", "op": "edit", "ref": keep, "fields": {"title": "Lab report 6", "estimate": 120}},
        {"kind": "task", "op": "delete", "ref": gone},
        {"kind": "term", "op": "add", "ref": "p-t1", "fields": {"name": "Spring 2027", "start": "2027-01-11", "end": "2027-05-01", "exam_end": "2027-05-08"}},
        {"kind": "term", "op": "active", "ref": "p-t1"},
        {"kind": "task", "op": "add", "ref": "p-bad", "fields": {"title": "  ", "category": "Other"}}]}
    path = tmp_path / "results.json"
    path.write_text(json.dumps(results), encoding="utf-8")
    r = MR.merge(MR.read(path))
    assert r["tasks"] == 3 and r["terms"] == 2 and len(r["refused"]) == 1
    titles = {t.title: t for t in task_store.list_tasks()}
    assert set(titles) == {"Lab report 6", "Read ch 5"} and titles["Lab report 6"].estimate_minutes == 120
    assert titles["Read ch 5"].estimate_minutes == 90 and titles["Read ch 5"].due.isoformat().startswith("2027-01-15T15:00")
    assert settings.get_active_term()["name"] == "Spring 2027"
    again = MR.merge(MR.read(path))                                   # the same file again changes nothing
    assert again["tasks"] == 0 and again["terms"] == 0 and len(task_store.list_tasks()) == 2 and len(settings.list_terms()) == 2
    assert "3 task changes" in MR.summary(r) and "Not taken" in MR.summary(r)


def test_classes_of_a_course_finished_this_term_are_on_the_phone():
    from core import settings
    settings.add_term("Fall 2026", "2026-08-24", "2026-12-08", "2026-12-18", make_active=True)
    done = crud.add_course("AE 6009", "Viscous Flow", "Fall 2026", 0, "Completed")
    old = crud.add_course("AE 1000", "Intro", "Fall 2024", 0, "Completed")
    crud.add_meeting(done, [0, 2], "09:30", "10:45")
    crud.add_meeting(old, [1], "13:00", "14:00")
    s = ME.schedule(date(2026, 11, 2), date(2026, 11, 8))
    owners = {b["owner_id"] for b in s["blocks"] if b["kind"] == "class"}
    assert done in owners and old not in owners


def test_a_task_added_and_ticked_on_the_phone_is_done_on_the_pc(tmp_path):
    from planner import task_store
    course = crud.add_course("AE 2010", "Fluid Mechanics", "Fall 2026", 0, "Active")
    results = {"format": MR.FORMAT, "attempts": [],
               "changes": [{"kind": "task", "op": "add", "ref": "p-new", "fields": {"title": "Read ch 6", "course_id": course, "category": "Reading", "due": None}}],
               "done": [{"kind": "Task", "id": "p-new", "at": "2026-12-23T16:00:00Z"}]}
    path = tmp_path / "r.json"
    path.write_text(json.dumps(results), encoding="utf-8")
    r = MR.merge(MR.read(path))
    assert r["tasks"] == 1 and r["done"] == 1
    assert [t.state for t in task_store.list_tasks()] == ["done"]
