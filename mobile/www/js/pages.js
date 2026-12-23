// Home, Courses (with each course's tabs), the Library, Settings and Sync.
import * as data from "./data.js";
import { esc, md, icon, todayISO, dayText, inDays, daysBetween, clock, pctColor, textOn, toast, hm, typeset, ring } from "./util.js";
import { applyTheme } from "./app.js";

const kindColor = { Homework: "var(--s1, #3987e5)", Exam: "var(--bad)", Lab: "var(--s7, #3fb8c9)", Project: "var(--s4, #c98500)", Task: "var(--s5, #9b6bdf)" };
const fileKindShort = b => b.html ? "HTML" : "PDF";

export function header(title, sub, right = "") {
  return `<div class="topbar"><button class="iconbtn" onclick="saBack()">${icon("back")}</button><div class="grow"><div class="title ell">${esc(title)}</div>${sub ? `<div class="sub small ell">${esc(sub)}</div>` : ""}</div>${right}</div>`;
}

// ---------------------------------------------------------------- first start
export async function welcome(view) {
  view.innerHTML = `<div class="empty" style="padding-top:12vh"><div class="big">📚</div><h1>Study Assistant</h1>
    <p class="sub" style="margin:10px 0 26px;line-height:1.6">Your courses, study guides, quizzes and schedule, on your phone and offline.<br><br>
    On your PC open <b>Settings → Backup → Phone</b> and press <b>Export for Phone</b>. Save the zip in OneDrive (or copy it to the phone), then open it here.</p>
    <a class="btn" href="#/sync">Open the Export From My PC</a></div>`;
}

// ---------------------------------------------------------------- Home
export async function home(view) {
  const m = data.manifest(), today = todayISO();
  const term = data.viewedTerm() || {};
  let week = "";
  if (term.start && term.end) {
    const w = Math.floor(daysBetween(term.start, today) / 7) + 1, of = Math.floor(daysBetween(term.start, term.end) / 7) + 1;
    if (w >= 1 && w <= of + 3) week = ` · Week ${Math.min(w, of)} of ${of}`;
  }
  const hour = new Date().getHours(), greet = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
  const countdowns = (m.home.countdowns || []).filter(c => c.day >= today && !data.isDone("Exam", c.id));
  const examsById = {};
  for (const c of data.courses()) for (const e of c.exams || []) examsById[e.id] = e;
  const tiles = countdowns.map(c => {
    const course = data.course(c.course.course_id) || {}, n = daysBetween(today, c.day), rv = (examsById[c.id] || {}).review;
    return `<a class="card" href="#/course/${course.id}/exams" style="flex:0 0 46%;text-decoration:none;color:inherit;border-left:5px solid ${c.color}">
      <div class="big">${n === 0 ? "Today" : n === 1 ? "1<span class='sub'> day</span>" : `${n}<span class="sub"> days</span>`}</div>
      <div class="t ell" style="font-size:14px">${esc(course.name || "")}</div><div class="sub small ell">${esc(c.title)} · ${esc(dayText(c.day))}${c.time ? " " + clock(c.time) : ""}</div>
      ${rv ? `<div class="bar" style="margin-top:8px"><i style="width:${rv.done}%;background:${pctColor(rv.done)}"></i></div><div class="sub small" style="margin-top:4px">Review ${rv.done}%${rv.weakest && rv.weakest[0] ? " · " + esc(rv.weakest[0]) : ""}</div>` : ""}</a>`;
  }).join("");
  const sched = m.schedule || {}, nowISO = new Date().toISOString();
  const todays = [...(sched.blocks || []).filter(b => ["class", "activity", "event"].includes(b.kind) && !b.all_day).map(b => ({ ...b, what: b.kind })),
                  ...(sched.sessions || []).map(s => ({ ...s, what: "study" }))]
    .filter(x => new Date(x.start).toLocaleDateString("en-CA", { timeZone: sched.zone }) === today).sort((a, b) => a.start.localeCompare(b.start));
  const tf = iso => new Date(iso).toLocaleTimeString(data.manifest().appearance.time_format === "12h" ? "en-US" : "en-GB", { timeZone: sched.zone, hour: "2-digit", minute: "2-digit" });
  const todayRows = todays.map(x => `<div class="li"><span class="chip" style="background:${x.what === "study" ? "var(--s5,#9b6bdf)" : x.color || "var(--accent)"};color:${textOn(x.color)}">${x.what === "study" ? "STUDY" : x.what.toUpperCase()}</span>
      <div class="grow"><div class="t ell">${esc(x.label)}</div><div class="sub small">${x.end < nowISO ? "Done · " : ""}${tf(x.start)} – ${tf(x.end)}${x.location ? " · " + esc(x.location) : ""}</div></div></div>`).join("");
  const upcoming = (m.home.upcoming || []).filter(u => !data.isDone(u.kind === "Exam" ? "Exam" : u.kind, u.id)).slice(0, 8);
  const dueRows = upcoming.map(u => {
    const c = data.course(u.course.course_id) || {}, n = daysBetween(today, u.day);
    const col = n < 0 ? "var(--bad)" : n <= 1 ? "var(--warn)" : "var(--good)";
    return `<div class="li"><button class="check" data-done="${esc(u.kind)}:${u.id}"></button><div class="grow"><div class="t ell">${esc(u.title)}</div>
      <div class="sub small ell">${esc(c.code || c.name || "")} · ${esc(u.kind)} · ${esc(dayText(u.day))}${u.time ? " " + clock(u.time) : ""}</div></div>
      <span class="chip" style="background:${col};color:${n <= 1 && n >= 0 ? "#111" : "#fff"}">${inDays(u.day)}</span></div>`;
  }).join("");
  const unsent = data.unsent().length + data.undoneSent().length;
  view.innerHTML = `<div class="row between"><div class="sub">${esc(dayText(today))}${week}</div>
      <div class="row" style="gap:4px"><a class="iconbtn" href="#/sync" style="color:var(--text)">${icon("sync")}</a><a class="iconbtn" href="#/settings" style="color:var(--text)">${icon("gear")}</a></div></div>
    <h1>${greet}</h1>
    ${unsent ? `<a class="card" href="#/sync" style="display:flex;gap:10px;align-items:center;margin-top:10px;text-decoration:none;color:inherit;background:var(--active)"><span style="font-size:20px">📤</span><div class="grow small"><b>${unsent} result${unsent === 1 ? "" : "s"}</b> waiting to go to your PC</div><span class="sub">›</span></a>` : ""}
    ${tiles ? `<div class="sec">Exam countdown</div><div class="row" style="gap:10px;overflow-x:auto;align-items:stretch;padding-bottom:4px">${tiles}</div>` : ""}
    <div class="sec">Today</div>${todayRows ? `<div class="card list">${todayRows}</div>` : `<div class="card sub">Nothing on the calendar today.</div>`}
    <div class="sec">Due next</div>${dueRows ? `<div class="card list">${dueRows}</div>` : `<div class="card sub">Nothing due. Nice.</div>`}
    <div class="sec">Courses</div><div class="card list">${data.activeCourses().map(c => {
      const g = c.grade; return `<a class="li" href="#/course/${c.id}" style="text-decoration:none;color:inherit"><span style="width:10px;height:36px;border-radius:5px;background:${c.color}"></span>
      <div class="grow"><div class="t ell">${esc(c.name)}</div><div class="sub small">${esc(c.code)}</div></div>${g ? `<b>${g.percent.toFixed(1)}%</b><span class="chip" style="background:var(--${g.meaning || "mid"})">${esc(g.letter)}</span>` : ""}</a>`;
    }).join("")}</div>
    <p class="sub small" style="text-align:center;margin:18px 0 4px">From your PC: ${esc(new Date(m.exported_at).toLocaleString())}</p>`;
  view.querySelectorAll("[data-done]").forEach(btn => btn.addEventListener("click", async () => {
    const [kind, id] = btn.dataset.done.split(":");
    await data.setDone(kind, +id, true);
    btn.classList.add("done");
    const row = btn.closest(".li"); row.style.opacity = ".45";
    toast("Marked done. It goes to your PC with your next results.");
    setTimeout(() => home(view), 900);
  }));
}

// ---------------------------------------------------------------- Courses
export async function courses(view) {
  let filter = "Active";
  const draw = () => {
    const all = data.courses(), shown = all.filter(c => filter === "All" || c.status === filter);
    const iconOf = c => c.icon && c.icon.length <= 4 ? c.icon : "📘";
    view.innerHTML = `<div class="row between"><h1>Courses</h1><a class="chip soft" href="#/library" style="font-size:13px;padding:6px 12px;text-decoration:none">${"Library ›"}</a></div>
      <div class="seg" style="margin:10px 0 14px">${["Active", "Self-Study", "Completed", "All"].map(k => `<button class="${k === filter ? "on" : ""}" data-f="${k}">${k}</button>`).join("")}</div>
      ${shown.length ? `<div class="grid2">${shown.map(c => {
        const g = c.grade, files = data.booksOf(c.id).length;
        return `<a class="tile" href="#/course/${c.id}"><div class="ban" style="background:linear-gradient(135deg,${c.color},color-mix(in srgb,${c.color} 40%,#000))">${esc(iconOf(c))}</div>
          <div class="bd"><div class="t ell" style="font-size:14px">${esc(c.name)}</div><div class="sub small ell">${esc(c.code)}</div>
          <div class="row between" style="margin-top:8px"><b style="font-size:18px">${g ? esc(g.letter) : "—"}</b><span class="sub small">${g ? g.percent.toFixed(1) + "%" : files + (files === 1 ? " file" : " files")}</span></div></div></a>`;
      }).join("")}</div>` : `<div class="empty">No ${filter.toLowerCase()} courses.</div>`}`;
    view.querySelectorAll("[data-f]").forEach(b => b.addEventListener("click", () => { filter = b.dataset.f; draw(); }));
  };
  draw();
}

const TABS = [["overview", "Overview"], ["homework", "Homework"], ["exams", "Exams"], ["notes", "Notes"], ["outline", "Outline"], ["files", "Files"]];

export async function course(view, id, tab) {
  const c = data.course(id);
  if (!c) { view.innerHTML = `<div class="empty">This course is not on the phone.</div>`; return; }
  const body = { overview: overviewTab, homework: homeworkTab, exams: examsTab, notes: notesTab, outline: outlineTab, files: filesTab }[tab] || overviewTab;
  view.innerHTML = header(c.name, c.code + (c.semester ? " · " + c.semester : ""), `<a class="iconbtn" href="#/quiz/${c.id}" style="color:var(--text)">${icon("quiz")}</a>`) +
    `<div class="tabs">${TABS.map(([k, l]) => `<a class="tab ${k === tab ? "on" : ""}" href="#/course/${id}/${k}" style="text-decoration:none">${l}</a>`).join("")}</div><div id="tabbody" style="margin-top:12px">${body(c)}</div>`;
  const on = view.querySelector(".tab.on"); if (on) on.scrollIntoView({ inline: "center", block: "nearest" });
  typeset(view);
}

function overviewTab(c) {
  const g = c.grade;
  const need = g && g.needed && g.needed.length ? `<div class="card" style="flex:1.3"><div class="sub small">The rest must average</div>${g.needed.map(n => {
    const e = n.every; const t = e == null ? "—" : e <= 0 ? "secured" : e > 1 ? "not reachable" : Math.round(e * 100) + "%";
    return `<div class="row between" style="margin-top:6px"><b>${esc(n.grade)}</b><span>${t}</span></div>`; }).join("")}</div>` : "";
  const weights = (c.weights || []).filter(w => w.percent);
  const palette = ["var(--s1,#3987e5)", "var(--s7,#3fb8c9)", "var(--s4,#c98500)", "var(--s5,#9b6bdf)", "var(--s2,#d95926)", "var(--s3,#199e70)", "var(--s6,#d6458f)", "var(--s8,#8fa34a)"];
  const total = weights.reduce((t, w) => t + w.percent, 0) || 1;
  const coming = (c.coming_up || []).map(r => `<div class="li"><span class="chip" style="background:${kindColor[r[3]] || "var(--accent)"}">${esc(r[3].toUpperCase())}</span><div class="grow"><div class="t ell">${esc(r[2])}</div><div class="sub small">${esc(dayText(r[0]))}${r[1] ? " " + clock(r[1]) : ""} · ${inDays(r[0])}</div></div></div>`).join("");
  return `<div class="row" style="gap:10px;align-items:stretch">
      <div class="card" style="flex:1"><div class="sub small">Grade so far</div>${g ? `<div class="big">${g.percent.toFixed(1)}<span style="font-size:16px">%</span></div><span class="chip" style="background:var(--${g.meaning || "mid"})">${esc(g.letter)}</span><div class="sub small" style="margin-top:6px">${Math.round((g.graded || 0) * 100)}% of the course graded</div>` : `<div class="sub" style="margin-top:8px">No grades yet, or no grading in the syllabus.</div>`}</div>${need}</div>
    ${weights.length ? `<div class="sec">What each part is worth</div><div class="card"><div style="display:flex;height:16px;border-radius:8px;overflow:hidden">${weights.map((w, i) => `<i style="width:${100 * w.percent / total}%;background:${palette[i % 8]}"></i>`).join("")}</div>
      ${weights.map((w, i) => `<div class="row" style="margin-top:9px;font-size:14px"><span style="width:10px;height:10px;border-radius:3px;background:${palette[i % 8]}"></span><span class="grow ell">${esc(w.label)}</span><span class="sub" style="width:44px">${w.percent}%</span><b style="width:44px;text-align:right">${w.score == null ? "—" : Math.round(w.score * 100) + "%"}</b></div>`).join("")}</div>` : ""}
    <div class="sec">Coming up</div>${coming ? `<div class="card list">${coming}</div>` : `<div class="card sub">Nothing coming up.</div>`}`;
}

function gradeChip(score, points) {
  if (score == null || !points) return "";
  const p = Math.round(100 * score / points);
  return `<div style="text-align:right"><b>${score} / ${points}</b><div><span class="chip" style="background:${pctColor(p)};color:${p >= 60 && p < 80 ? "#111" : "#fff"}">${p}%</span></div></div>`;
}

function pairedFiles(c, title, kinds) {
  // the Library files of a homework or exam: problem, solution, graded paper, helper, grade explanation (matched by number in the title, as the desktop pairs them)
  const num = (/(\d+)/.exec(title.replace(/\(.*?\)/g, "")) || [])[1];
  const word = /final/i.test(title) ? "final" : /midterm/i.test(title) ? "midterm" : null;
  return data.booksOf(c.id, b => kinds.some(k => b.kind.includes(k)) && (word ? new RegExp(word, "i").test(b.title) && (!num || new RegExp(`\\b${num}\\b`).test(b.title)) : num && new RegExp(`\\b${num}\\b`).test(b.title.replace(/\(.*?\)/g, ""))));
}

const fileLink = b => `<a class="qz" href="#/${b.html ? "page" : "pdf"}/${b.id}" style="text-decoration:none;color:${/Helper|Explanation/.test(b.kind) ? "var(--accent)" : "var(--text)"};border-color:${/Helper|Explanation/.test(b.kind) ? "var(--accent)" : "var(--border)"}">${/Helper/.test(b.kind) ? "💡 Helper" : /Explanation/.test(b.kind) ? "Grades explained" : /Solution/.test(b.kind) ? "✓ Solution" : /Graded/.test(b.kind) ? "Graded" : "📄 " + esc(b.kind)}</a>`;

function homeworkTab(c) {
  const today = todayISO(), hw = c.homework || [];
  const up = hw.filter(h => h.due_date && h.due_date >= today && h.score == null && h.status !== "verified");
  const past = hw.filter(h => !up.includes(h)).reverse();
  const row = h => {
    const files = pairedFiles(c, h.title, ["Homework", "Solution", "Graded"]);
    return `<div class="card"><div class="row"><div class="grow"><div class="t">${esc(h.title)}</div><div class="sub small">${h.due_date ? "Due " + esc(dayText(h.due_date)) + (h.due_time ? " " + clock(h.due_time) : "") : "No due date"}</div></div>
      ${h.score != null ? gradeChip(h.score, h.points) : h.due_date >= today ? `<span class="chip" style="background:var(--good)">${inDays(h.due_date)}</span>` : `<span class="chip soft">Not graded</span>`}</div>
      ${files.length ? `<div class="row wrap" style="gap:8px;margin-top:10px">${files.map(fileLink).join("")}</div>` : ""}</div>`;
  };
  return (up.length ? `<div class="sec" style="margin-top:0">Upcoming</div>${up.map(row).join("")}` : "") + (past.length ? `<div class="sec">Past</div>${past.map(row).join("")}` : "") || `<div class="empty">No homework in this course.</div>`;
}

function examsTab(c) {
  const ex = c.exams || [], today = todayISO();
  if (!ex.length) return `<div class="empty">No exams in this course.</div>`;
  const scale = ["#e5484d", "#f08a24", "#e9b824", "#e9b824", "#9bc53d", "#9bc53d", "#2e9e5b", "#2e9e5b", "#2e9e5b", "#2e9e5b"];
  return ex.slice().sort((a, b) => (b.date >= today) - (a.date >= today) || a.date.localeCompare(b.date)).map(e => {
    const rv = e.review, upcoming = e.date >= today && e.score == null;
    const files = pairedFiles(c, e.title, ["Exam"]);
    return `<div class="card" style="${upcoming ? "border-left:5px solid var(--bad)" : ""}"><div class="row"><div class="grow"><div class="t" style="font-size:16.5px">${esc(e.title)}</div>
        <div class="sub small">${esc(dayText(e.date))}${e.time ? " " + clock(e.time) : ""}${upcoming ? " · " + inDays(e.date) : ""}${e.location ? " · " + esc(e.location) : ""}</div></div>${gradeChip(e.score, e.points)}</div>
      ${e.covers ? `<div class="sub small" style="margin-top:8px">Covers: ${esc(e.covers)}</div>` : ""}
      ${rv ? `<div class="row between small" style="margin-top:10px;font-weight:700;color:var(--muted)"><span>Not started</span><span>Ready</span></div>
        <div style="display:flex;gap:3px;margin-top:4px">${scale.map((col, i) => `<i style="flex:1;height:8px;border-radius:3px;background:${i < Math.round(rv.done / 10) ? col : "var(--input)"}"></i>`).join("")}</div>
        <div class="sub small" style="margin-top:6px">${rv.taken} of ${rv.total} guides quizzed${rv.average != null ? " · average " + rv.average + "%" : ""}</div>
        ${rv.weakest && rv.weakest.length ? `<div class="sec" style="margin-top:10px">Review first</div>${rv.weakest.map(w => `<div style="font-size:14px;margin:4px 0">${esc(w)}</div>`).join("")}` : ""}` : ""}
      ${e.notes ? `<div class="sub small" style="margin-top:8px">📝 ${esc(e.notes)}</div>` : ""}
      ${files.length ? `<div class="row wrap" style="gap:8px;margin-top:10px">${files.map(fileLink).join("")}</div>` : ""}</div>`;
  }).join("");
}

function notesTab(c) {
  const notes = data.booksOf(c.id, b => b.kind === "Notes" && b.html);
  if (!notes.length) return `<div class="empty">No study guides of this course are on the phone.</div>`;
  const stats = data.quizStats(c.id);
  return `<div class="card list">${notes.map(b => { const p = data.bookPct(stats[b.id]);
    return `<a class="li" href="#/guide/${b.id}" style="text-decoration:none;color:inherit"><div class="thumb" style="background:${c.color}">${esc(b.label.replace(/^(Ch|Lec)\s*/, "") || "HTML")}</div>
      <div class="grow"><div class="t ell" style="font-size:14px">${esc(b.title)}</div><div class="sub small">${esc(b.label || "Study guide")} · ${b.parts ? b.parts.map(p => p.label).join(", ") : ""}</div></div>
      ${p != null ? `<span class="chip" style="background:${pctColor(p)}">${p}%</span>` : ""}</a>`; }).join("")}</div>`;
}

function outlineTab(c) {
  const items = c.outline || [];
  if (!items.length) return `<div class="empty">This course has no outline yet.</div>`;
  return `<div class="card list">${items.map(o => `<div class="li" style="padding-left:${(o.level || 0) * 16}px">${o.marker ? `<span class="sub" style="font-weight:700;min-width:30px">${esc(o.marker)}</span>` : ""}
    <span class="grow" style="font-size:${o.level ? 14 : 15}px;font-weight:${o.level ? 500 : 700}">${md(o.title)}</span>${o.book_id && data.book(o.book_id) ? `<a class="sub" href="#/${data.book(o.book_id).html ? "page" : "pdf"}/${o.book_id}${o.page ? "/" + o.page : ""}">›</a>` : ""}</div>`).join("")}</div>`;
}

function filesTab(c) {
  const files = data.booksOf(c.id);
  if (!files.length) return `<div class="empty">No files of this course are on the phone.</div>`;
  const groups = {};
  for (const b of files) (groups[b.kind] = groups[b.kind] || []).push(b);
  return Object.entries(groups).map(([k, list]) => `<div class="sec">${esc(k)}</div><div class="card list">${list.map(b => bookRow(b, c)).join("")}</div>`).join("");
}

function bookRow(b, c) {
  const href = b.kind === "Notes" && b.html ? `#/guide/${b.id}` : `#/${b.html ? "page" : "pdf"}/${b.id}`;
  return `<a class="li" href="${href}" style="text-decoration:none;color:inherit"><div class="thumb" style="background:${b.html ? (c ? c.color : "var(--accent)") : "#7a7f8a"}">${fileKindShort(b)}</div>
    <div class="grow"><div class="t ell" style="font-size:14px">${esc(b.name || b.title)}</div><div class="sub small ell">${esc(b.kind)}${b.pages ? " · " + b.pages + " pages" : ""}</div></div></a>`;
}

// ---------------------------------------------------------------- Library
export async function library(view, courseId) {
  let q = "", kind = "All";
  const kinds = ["All", ...new Set(data.books().map(b => b.kind))];
  const draw = () => {
    const list = data.books().filter(b => (kind === "All" || b.kind === kind) && (!q || (b.title + " " + (b.label || "")).toLowerCase().includes(q)) && (!courseId || b.course_ids.includes(courseId)));
    const groups = new Map();
    for (const c of data.courses()) groups.set(c.id, []);
    const other = [];
    for (const b of list) { const cid = b.course_ids.find(id => groups.has(id)); (cid ? groups.get(cid) : other).push(b); }
    const out = [...groups].filter(([, l]) => l.length).map(([cid, l]) => { const c = data.course(cid); return `<div class="sec">${esc(c.name)}</div><div class="card list">${l.map(b => bookRow(b, c)).join("")}</div>`; }).join("")
      + (other.length ? `<div class="sec">Other</div><div class="card list">${other.map(b => bookRow(b)).join("")}</div>` : "");
    view.querySelector("#libbody").innerHTML = out || `<div class="empty">No files match.</div>`;
    view.querySelectorAll("[data-k]").forEach(t => t.classList.toggle("on", t.dataset.k === kind));
  };
  view.innerHTML = header("Library", `${data.books().length} files on the phone`) +
    `<input id="libq" placeholder="Search titles" style="margin:6px 0 10px"><div class="tabs">${kinds.map(k => `<button class="tab" data-k="${esc(k)}">${esc(k)}</button>`).join("")}</div><div id="libbody"></div>`;
  view.querySelector("#libq").addEventListener("input", e => { q = e.target.value.trim().toLowerCase(); draw(); });
  view.querySelectorAll("[data-k]").forEach(t => t.addEventListener("click", () => { kind = t.dataset.k; draw(); }));
  draw();
}

// ---------------------------------------------------------------- Settings
export async function settings(view) {
  const s = data.user.settings, m = data.manifest();
  const usage = await (await import("./db.js")).usage();
  view.innerHTML = header("Settings", "") + `
    <div class="sec">Appearance</div><div class="card"><div class="seg">${[["light", "Light"], ["dark", "Dark"], ["device", "Device"]].map(([k, l]) => `<button data-mode="${k}" class="${s.mode === k ? "on" : ""}">${l}</button>`).join("")}</div>
      </div>
    <div class="sec">Color theme</div><div class="card"><div class="themes">${themeChoices(m, s.theme || "")}</div>
      <div class="sub small" style="margin-top:10px">Same as PC follows the theme you use on the PC. Font and clock come from your PC.</div></div>
    <div class="sec">Eye rest</div><div class="card"><label class="row between"><span>Remind me every 20 minutes</span><input type="checkbox" id="eye" ${s.eyeRest ? "checked" : ""} style="width:auto;transform:scale(1.4)"></label></div>
    <div class="sec">Terms</div><div class="card"><a class="row between" href="#/terms" style="color:inherit;text-decoration:none"><span>Manage Terms</span><span class="sub">${esc((data.viewedTerm() || {}).name || "")} ›</span></a></div>
    <div class="sec">Data</div><div class="card"><a class="row between" href="#/sync" style="color:inherit;text-decoration:none"><span>Sync with PC</span><span class="sub">${m ? esc(new Date(m.exported_at).toLocaleDateString()) : "never"} ›</span></a>
      <div class="row between" style="margin-top:12px"><span>Storage used</span><span class="sub">${(usage / 2 ** 20).toFixed(0)} MB</span></div></div>
    <p class="sub small" style="text-align:center;margin-top:20px">Study Assistant for phones · reads exports from Study Assistant ${esc(m ? m.app_version : "")}</p>`;
  view.querySelectorAll("[data-mode]").forEach(b => b.addEventListener("click", async () => { await data.saveSettings({ mode: b.dataset.mode }); applyTheme(); settings(view); }));
  view.querySelector("#eye").addEventListener("change", e => data.saveSettings({ eyeRest: e.target.checked }));
  view.querySelectorAll("[data-theme]").forEach(b => b.addEventListener("click", async () => { await data.saveSettings({ theme: b.dataset.theme }); applyTheme(); settings(view); }));
}

function themeChoices(m, pick) {
  const a = (m && m.appearance) || {}, themes = a.themes || [];
  const mode = document.documentElement.dataset.mode === "light" ? "light" : "dark";
  const pc = themes.find(t => t.key === a.theme) || { name: a.theme || "Graphite", dark: a.dark, light: a.light };
  const chip = (key, name, t) => { const c = (t && t[mode]) || {};
    return `<button class="theme ${pick === key ? "on" : ""}" data-theme="${esc(key)}"><span class="sw" style="background:${esc(c.bg || "#0e1117")}"><i style="background:${esc(c.accent || c.primary || "#4c8dff")}"></i><i style="background:${esc(c.card || "#22242a")}"></i></span><span class="nm">${esc(name)}</span></button>`; };
  if (!themes.length) return `<div class="sub small">Export again from the PC to choose a theme here.</div>`;
  return chip("", `Same as PC (${pc.name})`, pc) + themes.map(t => chip(t.key, t.name, t)).join("");
}

// ---------------------------------------------------------------- Sync
export async function sync(view) {
  const m = data.manifest(), last = await data.lastSync(), sent = await data.lastSent();
  const counts = {};
  for (const b of data.books()) for (const cid of b.course_ids) counts[cid] = (counts[cid] || 0) + 1;
  const att = data.unsent().length, done = data.undoneSent().length, chg = data.unsentChanges().length;
  view.innerHTML = header("Sync with PC", last ? "Last update " + new Date(last).toLocaleString() : "Not updated yet") + `
    <div style="text-align:center;margin:14px 0 6px;font-size:42px">💻 ⇄ 📱</div>
    <div class="card"><div class="t">Wi-Fi or USB</div><div class="sub small" style="margin:4px 0 10px">On the PC: Settings → Backup → Phone → Connect Phone. Type the address and code it shows (with a USB cable press Use USB Cable there and type localhost).</div>
      <div class="row" style="gap:8px"><input id="pc-addr" placeholder="192.168.1.20" value="${esc(data.user.settings.pcAddress || "")}" autocapitalize="off" autocomplete="off" style="flex:2">
        <input id="pc-code" placeholder="code" inputmode="numeric" maxlength="7" style="flex:1"></div>
      <button class="btn" id="pc-sync" style="margin-top:10px">Sync Now</button>
      <div id="pc-prog" class="sub small" style="margin-top:8px"></div></div>
    <div class="card"><div class="t">Update from PC with a file</div><div class="sub small" style="margin:4px 0 12px">On the PC: Settings → Backup → Phone → Export for Phone. Then pick the zip here (from OneDrive, Downloads, or a cable copy). Your quiz results on the phone are kept.</div>
      <label class="btn" for="zip">Choose the Export Zip</label><input type="file" id="zip" accept=".zip,application/zip" style="display:none">
      <div id="prog" class="sub small" style="margin-top:10px"></div></div>
    ${m ? `<div class="sec">On this phone</div><div class="card list">${data.courses().map(c => `<div class="li"><span style="width:10px;height:30px;border-radius:5px;background:${c.color}"></span><div class="grow"><div class="t">${esc(c.name)}</div><div class="sub small">${counts[c.id] || 0} file${counts[c.id] === 1 ? "" : "s"} · ${data.chapters(c.id).length} quiz chapters</div></div></div>`).join("")}</div>` : ""}
    <div class="sec">Waiting to go to your PC</div><div class="card"><div class="row"><span style="font-size:20px">📝</span><div class="grow">${att} quiz attempt${att === 1 ? "" : "s"}, ${done} item${done === 1 ? "" : "s"} marked done${chg ? `, ${chg} task or term change${chg === 1 ? "" : "s"}` : ""}</div></div>
      <button class="btn soft" id="send" style="margin-top:12px" ${att + done + chg ? "" : "disabled"}>Send Results to PC</button>
      <div class="sub small" style="margin-top:8px">Save the file in OneDrive (or send it to yourself), then on the PC: Settings → Backup → Phone → Import Phone Results.${sent ? " Last sent " + esc(new Date(sent).toLocaleString()) + "." : ""}</div></div>`;
  view.querySelector("#pc-sync").addEventListener("click", async () => {
    const addr = view.querySelector("#pc-addr").value.trim(), code = view.querySelector("#pc-code").value.trim(), prog = view.querySelector("#pc-prog"), btn = view.querySelector("#pc-sync");
    if (!addr || !code) { prog.textContent = "Type the address and the code shown on the PC."; prog.style.color = "var(--bad)"; return; }
    btn.disabled = true; prog.style.color = "";
    try { await syncWithPC(addr, code, t => { prog.textContent = t; }, true); }
    catch (err) { prog.textContent = String(err.message || err); prog.style.color = "var(--bad)"; btn.disabled = false; }
  });
  view.querySelector("#zip").addEventListener("change", async e => {
    const f = e.target.files[0]; if (!f) return;
    const prog = view.querySelector("#prog");
    try {
      const r = await data.importZip(f, (frac, name) => { prog.textContent = `Reading ${Math.round(frac * 100)}%  ${name}`; });
      applyTheme();
      toast(`Updated: ${r.files} files from your PC.`);
      location.hash = "#/home";
    } catch (err) { prog.textContent = String(err.message || err); prog.style.color = "var(--bad)"; }
  });
  view.querySelector("#send").addEventListener("click", async () => {
    const payload = JSON.stringify(data.resultsFile(), null, 1);
    const name = `StudyAssistant-PhoneResults-${new Date().toISOString().slice(0, 16).replace(/[-:T]/g, "")}.json`;
    try {
      const ok = await shareFile(name, payload);
      if (ok) { await data.markSent(); toast("Results ready. Import them on the PC."); sync(view); }
    } catch (err) { toast("Could not share the file: " + (err.message || err)); }
  });
}

async function shareFile(name, text) {
  const P = window.Capacitor && window.Capacitor.Plugins;
  if (P && P.Filesystem && P.Share) {                                    // the Android app: write the file, then the share sheet (OneDrive, Drive, mail ...)
    const w = await P.Filesystem.writeFile({ path: name, data: text, directory: "CACHE", encoding: "utf8" });
    await P.Share.share({ title: "Study Assistant results", files: [w.uri], dialogTitle: "Save or send the results file" });
    return true;
  }
  const file = new File([text], name, { type: "application/json" });
  if (navigator.canShare && navigator.canShare({ files: [file] })) { await navigator.share({ files: [file], title: "Study Assistant results" }); return true; }
  const a = document.createElement("a");                                // a browser: download it
  a.href = URL.createObjectURL(file); a.download = name; document.body.appendChild(a); a.click(); a.remove();
  return true;
}

// ---------------------------------------------------------------- sync with the PC (Wi-Fi, or USB through adb reverse: address localhost)
export async function syncWithPC(addr, code, say = () => {}, remember = false) {
  say("Connecting...");
  const hello = await data.pcHello(addr, code);
  if (remember) await data.saveSettings({ pcAddress: addr });
  let sentence = "";
  if (data.unsent().length + data.undoneSent().length + data.unsentChanges().length) { say("Sending your results..."); sentence = await data.pcSendResults(addr, code); }
  say(`Connected to ${hello.name}. The PC is making the export...`);
  const blob = await data.pcDownload(addr, code, (f, got) => say(`Downloading ${f ? Math.round(f * 100) + "%" : (got / 2 ** 20).toFixed(0) + " MB"}`));
  const r = await data.importZip(blob, (frac, name) => say(`Saving ${Math.round(frac * 100)}%  ${name}`));
  applyTheme();
  toast(`Synced: ${r.files} files from your PC.${sentence ? " PC: " + sentence : ""}`, 5000);
  location.hash = "#/home";
}

// The PC pressed Use USB Cable: it opened this app with studyassistant://usb?port=&code=. Nothing happens until the student allows it.
let asking = false;
export function usbRequest(url) {
  let u;
  try { u = new URL(url); } catch (e) { return; }
  if (u.protocol !== "studyassistant:" || u.hostname !== "usb" || asking) return;
  const code = (u.searchParams.get("code") || "").replace(/\D/g, ""), port = +(u.searchParams.get("port") || 8766);
  if (code.length !== 6 || !(port > 0 && port < 65536)) return;
  asking = true;
  const scrim = document.createElement("div"); scrim.className = "scrim";
  const box = document.createElement("div"); box.className = "ask";
  box.innerHTML = `<div style="font-size:36px;text-align:center">💻 ⇄ 📱</div><div class="t" style="font-size:18px;text-align:center;margin:8px 0">Allow the USB Connection?</div>
    <div class="sub" style="text-align:center;line-height:1.5">Your PC wants to sync with this phone over the USB cable: your quiz results and changes go to the PC, and the newest export comes back.</div>
    <div id="ask-prog" class="sub small" style="text-align:center;margin-top:10px;min-height:1.2em"></div>
    <div class="row" style="gap:10px;margin-top:12px"><button class="btn soft" id="ask-no">Don't Allow</button><button class="btn" id="ask-yes">Allow</button></div>`;
  document.body.append(scrim, box);
  const close = () => { scrim.remove(); box.remove(); asking = false; };
  box.querySelector("#ask-no").addEventListener("click", () => { close(); toast("USB connection not allowed."); });
  box.querySelector("#ask-yes").addEventListener("click", async () => {
    const prog = box.querySelector("#ask-prog");
    box.querySelectorAll("button").forEach(b => { b.disabled = true; });
    try { await syncWithPC(`localhost:${port}`, code, t => { prog.textContent = t; }); close(); }
    catch (err) { prog.textContent = String(err.message || err); prog.style.color = "var(--bad)"; box.querySelector("#ask-no").disabled = false; box.querySelector("#ask-no").textContent = "Close"; }
  });
}
