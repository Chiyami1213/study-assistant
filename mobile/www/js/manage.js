// Tasks and terms changed on the phone: the editor sheets and the Terms page. A change is saved on the phone at once and goes to the PC with the results (Sync > Send Results to PC).
import * as data from "./data.js";
import { esc, icon, state, localISO, minutesOfDay, dayText, toast } from "./util.js";
import { header } from "./pages.js";

export const CATEGORIES = ["Homework", "Exam", "Quiz", "Reading", "Project", "Lab", "Other"];

// A day and a time in the term's zone as a UTC moment (ISO, "Z")
export function zonedToUTC(day, hhmm) {
  const [y, mo, d] = day.split("-").map(Number), [h, mi] = (hhmm || "23:59").split(":").map(Number);
  let t = Date.UTC(y, mo - 1, d, h, mi);
  for (let i = 0; i < 2; i++) {                                    // the zone's offset at that moment, found twice for a change of clocks
    const p = new Intl.DateTimeFormat("en-GB", { timeZone: state.zone, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(new Date(t));
    const g = k => +p.find(x => x.type === k).value;
    const shown = Date.UTC(g("year"), g("month") - 1, g("day"), g("hour"), g("minute"));
    t += Date.UTC(y, mo - 1, d, h, mi) - shown;
  }
  return new Date(t).toISOString().slice(0, 19) + "Z";
}

let open = null;
export function closeForm() { if (open) { open.el.remove(); open.scrim.remove(); open = null; } }

function form(title, body) {
  closeForm();
  const scrim = document.createElement("div"); scrim.className = "scrim"; scrim.addEventListener("click", closeForm);
  const el = document.createElement("div"); el.className = "sheet form";
  el.innerHTML = `<div class="grab"></div><div class="row" style="padding:0 16px 6px"><div class="grow t" style="font-size:17px">${esc(title)}</div><button class="iconbtn" data-close>${icon("close")}</button></div>
    <div class="formbody">${body}</div>`;
  document.body.append(scrim, el);
  el.querySelector("[data-close]").addEventListener("click", closeForm);
  open = { el, scrim };
  return el;
}

const field = (label, html) => `<label class="field"><span class="sub small">${esc(label)}</span>${html}</label>`;

// ---------------------------------------------------------------- a task: add (id = null) or edit
export function taskEditor(id, done) {
  const t = id != null ? data.task(id) : null;
  if (id != null && !t) return;
  const day = t && t.due ? localISO(new Date(t.due)) : "", mins = t && t.due ? minutesOfDay(new Date(t.due)) : 23 * 60 + 59;
  const time = `${String(Math.floor(mins / 60)).padStart(2, "0")}:${String(mins % 60).padStart(2, "0")}`;
  const active = data.activeCourses(), own = t && t.course_id != null ? data.course(t.course_id) : null;
  const courses = own && !active.includes(own) ? [...active, own] : active;          // a task of a finished course keeps its course
  const el = form(t ? "Edit Task" : "Add Task", `
    ${field("Title", `<input id="f-title" value="${esc(t ? t.title : "")}" placeholder="for example, Homework 5">`)}
    ${field("Course", `<select id="f-course"><option value="personal" ${t && t.personal ? "selected" : ""}>Personal (not for a course)</option>${courses.map(c => `<option value="${c.id}" ${t ? (t.course_id === c.id ? "selected" : "") : (c === courses[0] ? "selected" : "")}>${esc(c.code ? c.code + " · " + c.name : c.name)}</option>`).join("")}</select>`)}
    ${field("Category", `<select id="f-cat">${CATEGORIES.map(k => `<option ${(t ? t.category : "Homework") === k ? "selected" : ""}>${k}</option>`).join("")}</select>`)}
    <div class="row" style="gap:10px">${field("Due date", `<input type="date" id="f-day" value="${day}">`)}${field("Time", `<input type="time" id="f-time" value="${time}">`)}</div>
    ${field("Time it takes (hours)", `<input type="number" id="f-est" min="0.25" step="0.25" inputmode="decimal" value="${t && t.estimate ? +(t.estimate / 60).toFixed(2) : ""}" placeholder="the PC's default for the category">`)}
    <button class="btn" id="f-save" style="margin-top:6px">${t ? "Save" : "Add Task"}</button>
    ${t ? `<button class="btn danger" id="f-del" style="margin-top:10px">Delete Task</button>` : ""}
    <div class="sub small" style="margin-top:10px;text-align:center">Saved on the phone now. It reaches your PC with your next results.</div>`);
  el.querySelector("#f-save").addEventListener("click", async () => {
    const title = el.querySelector("#f-title").value.trim();
    if (!title) { toast("A task needs a title."); return; }
    const c = el.querySelector("#f-course").value, d = el.querySelector("#f-day").value, est = parseFloat(el.querySelector("#f-est").value);
    const fields = { title, category: el.querySelector("#f-cat").value, personal: c === "personal", course_id: c === "personal" ? null : +c,
                     due: d ? zonedToUTC(d, el.querySelector("#f-time").value) : null };
    if (est > 0) fields.estimate = Math.round(est * 60);
    if (t) await data.change("task", "edit", t.id, fields);
    else await data.change("task", "add", null, { ...fields, state: "todo", logged: 0 });
    closeForm(); toast(t ? "Task saved." : "Task added."); done && done();
  });
  const del = el.querySelector("#f-del");
  if (del) del.addEventListener("click", async () => {
    if (del.dataset.sure !== "1") { del.dataset.sure = "1"; del.textContent = "Tap Again to Delete"; return; }
    await data.change("task", "delete", t.id); closeForm(); toast("Task deleted."); done && done();
  });
}

// ---------------------------------------------------------------- terms
export function termsPage(view) {
  const draw = () => {
    const list = data.terms(), viewed = data.viewedTerm();
    view.innerHTML = header("Terms", "Semesters and their dates", `<button class="iconbtn" id="t-add" aria-label="add a term">${icon("plus")}</button>`) + `
      ${list.length ? `<div class="card list">${list.map(t => `<button class="li termrow" data-term="${esc(t.id)}"><div class="grow" style="text-align:left"><div class="t">${esc(t.name)}
          ${t.active ? `<span class="chip" style="background:var(--accent);margin-left:6px">Active on PC</span>` : ""}${viewed && String(viewed.id) === String(t.id) && !t.active ? `<span class="chip soft" style="margin-left:6px">Shown here</span>` : ""}</div>
          <div class="sub small">${esc(dayText(t.start))} – ${esc(dayText(t.end))} · exams end ${esc(dayText(t.exam_end || t.end))}</div></div><span class="sub">›</span></button>`).join("")}</div>`
        : `<div class="empty">No terms yet. Add one with +.</div>`}
      <p class="sub small" style="text-align:center;margin-top:14px">The term shown here sets the week number on Home. Changes reach your PC with your next results; the PC's schedule follows its active term.</p>`;
    view.querySelector("#t-add").addEventListener("click", () => termEditor(null, draw));
    view.querySelectorAll("[data-term]").forEach(b => b.addEventListener("click", () => termEditor(b.dataset.term, draw)));
  };
  draw();
  return closeForm;
}

function termEditor(id, done) {
  const t = id != null ? data.terms().find(x => String(x.id) === String(id)) : null;
  const viewed = data.viewedTerm();
  const el = form(t ? "Edit Term" : "Add Term", `
    ${field("Name", `<input id="f-name" value="${esc(t ? t.name : "")}" placeholder="for example, Spring 2027">`)}
    <div class="row" style="gap:10px">${field("Classes start", `<input type="date" id="f-start" value="${t ? t.start : ""}">`)}${field("Classes end", `<input type="date" id="f-end" value="${t ? t.end : ""}">`)}</div>
    ${field("Exams end", `<input type="date" id="f-exam" value="${t ? t.exam_end || t.end : ""}">`)}
    ${t ? "" : `<label class="row" style="gap:10px;margin:4px 0 12px"><input type="checkbox" id="f-active" style="width:auto;transform:scale(1.3)"><span>Make it the active term on the PC</span></label>`}
    <button class="btn" id="f-save">${t ? "Save" : "Add Term"}</button>
    ${t && !(viewed && String(viewed.id) === String(t.id)) ? `<button class="btn soft" id="f-view" style="margin-top:10px">Show This Term on the Phone</button>` : ""}
    ${t && !t.active ? `<button class="btn soft" id="f-active2" style="margin-top:10px">Make Active on PC</button>` : ""}
    ${t ? `<a class="btn soft" href="#/schedule/week/${t.start}" id="f-sched" style="margin-top:10px">Open Its First Week</a>` : ""}`);
  el.querySelector("#f-save").addEventListener("click", async () => {
    const f = { name: el.querySelector("#f-name").value.trim(), start: el.querySelector("#f-start").value, end: el.querySelector("#f-end").value, exam_end: el.querySelector("#f-exam").value };
    f.exam_end = f.exam_end || f.end;
    if (!f.name || !f.start || !f.end) { toast("A term needs a name and its first and last day of classes."); return; }
    if (f.end < f.start || f.exam_end < f.end) { toast("Classes end after they start, and exams end after classes."); return; }
    const clash = data.terms().find(x => String(x.id) !== String(id) && f.start <= (x.exam_end || x.end) && x.start <= f.exam_end);
    if (clash) { toast(`Those dates overlap ${clash.name}.`); return; }
    if (t) await data.change("term", "edit", t.id, f);
    else {
      const active = el.querySelector("#f-active").checked, ref = await data.change("term", "add", null, { ...f, active: false });
      if (active) await data.change("term", "active", ref);
    }
    closeForm(); toast(t ? "Term saved." : "Term added."); done();
  });
  const on = (sel, fn) => { const b = el.querySelector(sel); if (b) b.addEventListener("click", fn); };
  on("#f-view", async () => { await data.saveSettings({ viewTerm: t.id }); closeForm(); toast(`Showing ${t.name}.`); done(); });
  on("#f-active2", async () => { await data.change("term", "active", t.id); await data.saveSettings({ viewTerm: null }); closeForm(); toast(`${t.name} is the active term.`); done(); });
  on("#f-sched", closeForm);
}
