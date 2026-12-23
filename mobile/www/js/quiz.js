// The quizzes of a chapter, as on the desktop (study/quizrun.py): conceptual questions, a timed speed round, guided numerical practice and a closed-book round. They are taken
// separately and count together in the chapter's total. On the phone a quiz is one card at a time; an answer is checked at once.
import * as data from "./data.js";
import { esc, md, icon, typeset, pctColor, toast, ring } from "./util.js";
import { header } from "./pages.js";

const LABEL = { concept: "Concept", speed: "Speed", guided: "Guided", closed: "Closed book" };
const LONG = { concept: "Conceptual questions", speed: "Speed round", guided: "Guided practice", closed: "Closed-book round" };
const PARTS = ["concept", "speed", "guided", "closed"];

// ---------- the options in a new order for every attempt (the same rules as quizrun.shuffled)
const ANCHOR = /(all|none|both|neither).{0,25}(above|these|the others|of them)|[A-D]\s+(and|&|or)\s+[A-D]|depends on|cannot be determined|not enough information|none of the/i;
const LETTER_REF = /(option|choice|answer)\s+\(?[A-Da-d]\)?(?![a-z])/i, NUMBER = /^[\d.,\s\-−+]+$/;
function shuffleArr(a) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
function shuffled(q) {
  const o = q.o || [];
  if (q.noshuffle || q.kind !== "mc" || o.length < 2 || q.a == null || LETTER_REF.test(q.q + " " + (q.e || ""))) return q;
  const pinned = o.map((x, i) => ANCHOR.test(x) ? i : -1).filter(i => i >= 0);
  if (pinned.length && pinned.join() !== pinned.map((_, k) => o.length - pinned.length + k).join()) return q;
  const free = o.map((_, i) => i).filter(i => !pinned.includes(i));
  if (free.length < 2 || free.every(i => NUMBER.test(o[i].replace(/\$/g, "").trim()))) return q;
  const order = [...shuffleArr(free), ...pinned];
  return { ...q, o: order.map(i => o[i]), a: order.indexOf(q.a), ofb: q.ofb ? order.map(i => q.ofb[i]) : q.ofb };
}

function pool(ch, part) {
  const p = ch.parts[part];
  if (!p) return [];
  if (part === "speed") return shuffleArr([...p.questions]).slice(0, p.n || p.questions.length);
  if (part === "guided") return p.flatMap(g => g.questions ? g.questions.map(q => ({ ...q, group: q.group || g.id })) : [g]);       // the steps, in order (older exports: grouped)
  return [...p];
}

function newRun(courseId, ch, part) {
  const qs = pool(ch, part).map(shuffled);
  const order = qs.map((_, i) => i);
  if (part !== "guided") shuffleArr(order);
  const run = { course: courseId, book: ch.book_id, part, qs, order, pos: 0, res: {} };
  if (part === "speed") { run.limit = ch.parts.speed.limit || qs.length * 5; run.t0 = Date.now(); }
  return run;
}

function hintFor(q) {
  const wrong = q.o.map((_, i) => i).filter(i => i !== q.a);
  let h = 0; for (const c of q.q) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return { text: ((q.h || "").trim() || (q.tag ? "Think about the section named above." : "")) + " One wrong option is crossed out.", gone: wrong.length ? wrong[h % wrong.length] : null };
}

const isRight = (q, r) => !!r && (q.kind === "mc" ? r.chosen === q.a : !!r.got);

async function finish(run) {
  const review = run.order.map(qi => {
    const q = run.qs[qi], r = run.res[qi] || {};
    return { q: qi, chosen: r.chosen ?? null, ok: isRight(q, r), notes: false, hint: !!r.hint, snap: { kind: q.kind, q: q.q, o: q.o, a: q.a, e: q.e || "", tag: q.tag || null, ofb: q.ofb || null } };
  });
  const correct = review.filter(r => r.ok).length, assisted = review.filter(r => r.ok && r.hint).length;
  const attempt = { course_id: run.course, book_id: run.book, part: run.part, correct, total: review.length, assisted, notes_used: 0, hints_used: review.filter(r => r.hint).length, answers: review };
  await data.addAttempt(attempt);
  await data.dropSaved(run.course, run.book, run.part);
  return attempt;
}

// ---------------------------------------------------------------- the list of chapters and their quizzes
export async function list(view, courseId) {
  const all = data.activeCourses().filter(c => data.chapters(c.id).length);
  const others = data.courses().filter(c => !all.includes(c) && data.chapters(c.id).length);
  const choices = [...all, ...others];
  if (!choices.length) { view.innerHTML = `<h1>Quiz</h1><div class="empty"><div class="big">❓</div>No quizzes on the phone yet. Study guides with a quiz section bring their quizzes along when you export.</div>`; return; }
  const c = data.course(courseId) && data.chapters(courseId).length ? data.course(courseId) : choices[0];
  const chapters = data.chapters(c.id), stats = data.quizStats(c.id);
  const taken = chapters.filter(ch => stats[ch.book_id]).length;
  const pcts = chapters.map(ch => data.bookPct(stats[ch.book_id])).filter(p => p != null);
  const avg = pcts.length ? Math.round(pcts.reduce((a, b) => a + b, 0) / pcts.length) : null;
  const saved = [];
  for (const ch of chapters) for (const p of PARTS) if (ch.parts[p] && await data.getSaved(c.id, ch.book_id, p)) saved.push(`${ch.book_id}:${p}`);
  const groups = [];
  for (const ch of chapters) {
    const key = String(ch.lecture || "").split(/[.\-]/)[0] || ch.name;
    let g = groups.find(x => x.key === key);
    if (!g) groups.push(g = { key, items: [] });
    g.items.push(ch);
  }
  const quizBtn = (ch, p) => {
    if (!ch.parts[p]) return "";
    const s = stats[ch.book_id] && stats[ch.book_id].parts[p], pct = data.partPct(s), res = saved.includes(`${ch.book_id}:${p}`);
    const col = res ? "var(--accent)" : pct == null ? "var(--border)" : pctColor(pct);
    const val = res ? "Resume" : pct == null ? "Start" : p === "guided" && pct === 100 ? "✓" : pct + "%";
    return `<a class="qz" href="#/run/${c.id}/${ch.book_id}/${p}" style="text-decoration:none;border-color:${col};color:${pct == null && !res ? "var(--muted)" : col}">${LABEL[p]} · ${val}</a>`;
  };
  view.innerHTML = `<h1>Quiz</h1>
    <div class="tabs" style="margin-top:8px">${choices.map(x => `<a class="tab ${x.id === c.id ? "on" : ""}" href="#/quiz/${x.id}" style="text-decoration:none">${esc(x.code || x.name)}</a>`).join("")}</div>
    <div class="row" style="gap:10px;margin:6px 0 4px">
      <div class="card" style="flex:1;padding:10px"><div class="sub small">Average</div><b style="font-size:20px;color:${pctColor(avg)}">${avg == null ? "—" : avg + "%"}</b></div>
      <div class="card" style="flex:1;padding:10px;margin:0"><div class="sub small">Taken</div><b style="font-size:20px">${taken} / ${chapters.length}</b></div>
      <div class="card" style="flex:1;padding:10px;margin:0"><div class="sub small">Saved</div><b style="font-size:20px">${saved.length}</b></div></div>
    ${groups.map(g => `<div class="card" style="margin-top:12px">${g.items.length > 1 ? `<div class="t" style="margin-bottom:4px">${esc(g.items[0].name.split("·")[0].replace(/\.\d+\s*$/, "").trim())}</div>` : ""}
      ${g.items.map(ch => `<div style="${g.items.length > 1 ? "border:1px solid var(--border);border-radius:12px;padding:10px;margin-top:8px" : ""}">
        <div class="row"><b class="grow" style="font-size:14px">${esc(ch.name)}</b>${data.user.attempts.some(a => a.book_id === ch.book_id && a.course_id === c.id) ? `<a class="sub small" href="#/attempts/${c.id}/${ch.book_id}/all">View</a>` : ""}</div>
        <div class="row wrap" style="gap:6px;margin-top:8px">${PARTS.map(p => quizBtn(ch, p)).join("")}</div></div>`).join("")}</div>`).join("")}`;
  typeset(view);
}

// ---------------------------------------------------------------- taking a quiz
export async function run(view, courseId, bookId, part) {
  const ch = data.chapter(courseId, bookId);
  if (!ch || !ch.parts[part]) { view.innerHTML = `<div class="empty">This quiz is not on the phone.</div>`; return; }
  let r = await data.getSaved(courseId, bookId, part);
  if (r && !confirm(`Resume the ${LONG[part].toLowerCase()} you saved? Cancel starts a new one.`)) { await data.dropSaved(courseId, bookId, part); r = null; }
  if (r && part === "speed") r.t0 = Date.now() - (r.elapsed || 0) * 1000;
  r = r || newRun(courseId, ch, part);
  let timer = null, done = false;
  const total = r.order.length;

  const stopTimer = () => { clearInterval(timer); timer = null; };
  const score = () => { let ok = 0, bad = 0; for (const [qi, res] of Object.entries(r.res)) { if (isRight(r.qs[qi], res)) ok++; else if (res.chosen != null || res.got === false) bad++; } return [ok, bad]; };

  async function end() {
    if (done) return; done = true; stopTimer();
    const a = await finish(r);
    results(view, ch, a, courseId);
  }

  function draw() {
    if (r.pos >= total) return end();
    const qi = r.order[r.pos], q = r.qs[qi], res = r.res[qi] || {};
    const locked = q.kind === "mc" ? res.chosen != null : res.got != null;
    const [ok, bad] = score();
    const firstOfGroup = r.pos === 0 || r.qs[r.order[r.pos - 1]].group !== q.group;
    const hint = res.hint ? hintFor(q) : null;
    const opts = q.kind === "mc" ? q.o.map((o, i) => {
      let cls = "opt", mark = String.fromCharCode(65 + i);
      if (locked) { if (i === q.a) { cls += " right"; mark = "✓"; } else if (i === res.chosen) { cls += " wrong"; mark = "✗"; } }
      if (hint && hint.gone === i) cls += " gone";
      return `<button class="${cls}" data-o="${i}" ${locked || (hint && hint.gone === i) ? "disabled" : ""}><b class="l">${mark}</b><span>${md(o)}</span></button>`;
    }).join("") : "";
    const speed = part === "speed";
    const labels = (q.labels || []).map(l => `<span class="lbl ${/likely/i.test(l) ? "likely" : ""}">${esc(l)}</span>`).join("");
    let after = "";
    if (locked && q.kind === "mc") {
      const fb = res.chosen !== q.a && q.ofb ? q.ofb[res.chosen] : "";
      if (fb) after += `<div class="card explain w" style="margin-top:10px;font-size:14px">${md(fb)}</div>`;
      if (q.e) after += `<div class="card explain ${res.chosen === q.a ? "" : "w"}" style="margin-top:10px;font-size:14px">${md(q.e)}</div>`;
    }
    view.innerHTML = `<div class="topbar"><button class="iconbtn" id="quit">${icon("close")}</button><div class="grow"><div class="title ell">${esc(ch.name)}</div><div class="sub small">${LONG[part]}</div></div>
        ${speed ? "" : `<button class="chip soft" id="save" style="font-size:12.5px;padding:6px 10px">Save for later</button>`}</div>
      ${speed ? `<div style="text-align:center;margin-top:6px"><div id="clock"></div></div>` : `<div class="row" style="margin:6px 0 4px"><div class="bar grow"><i style="width:${100 * r.pos / total}%;background:var(--accent)"></i></div><span class="sub" style="font-weight:700">${r.pos + 1} / ${total}</span></div>`}
      <div class="row" style="gap:6px;margin:8px 0 12px;${speed ? "justify-content:center" : ""}"><span class="chip" style="background:var(--good)">${ok} right</span>${q.kind === "mc" ? `<span class="chip" style="background:var(--bad)">${bad} wrong</span>` : `<span class="chip" style="background:var(--bad)">${bad} not yet</span>`}${speed ? `<span class="chip soft">${r.pos + 1} / ${total}</span>` : ""}</div>
      ${q.ctx ? `<details class="ctx" ${firstOfGroup ? "open" : ""}><summary><b>Problem</b></summary><div style="margin-top:6px">${md(q.ctx)}</div></details>` : ""}
      <div class="qcard" ${speed ? 'style="text-align:center;padding:22px"' : ""}>${part === "closed" ? `<div class="sub small" style="font-weight:700;letter-spacing:.05em">WRITE FROM MEMORY</div>` : ""}
        <div class="qtext" ${speed ? 'style="font-size:19px"' : ""}>${md(q.q)}${labels}</div>${q.tag && !speed ? `<div class="qtag">${md(q.tag)}</div>` : ""}</div>
      ${opts ? `<div ${speed ? 'class="grid2" style="margin-top:4px"' : ""}>${opts}</div>` : ""}
      ${q.kind !== "mc" ? (res.shown || locked ? `<div class="answer"><div class="small" style="font-weight:700;color:var(--accent)">ANSWER</div><div style="margin-top:8px;line-height:1.5">${md(q.e || "(The page gives no model answer.)")}</div></div>
          <div class="row" style="gap:10px;margin-top:18px"><button class="btn danger" data-got="0" style="flex:1">Not yet</button><button class="btn good" data-got="1" style="flex:1">I had it</button></div>
          <div class="sub small" style="text-align:center;margin-top:10px">Swipe left for Not yet, right for I had it</div>`
        : `<button class="btn soft" id="show" style="margin-top:14px">Show the answer</button>`) : ""}
      ${hint ? `<div class="sub small" style="color:var(--warn);margin-top:10px"><b>Hint used. This is recorded.</b> ${md(hint.text)}</div>` : ""}
      ${after}
      ${q.kind === "mc" && !speed && !locked && !res.hint && part !== "closed" ? `<button class="chip soft" id="hint" style="margin-top:12px;padding:7px 12px;font-size:13px">💡 Hint</button>` : ""}
      ${locked && !speed ? `<button class="btn" id="next" style="margin-top:16px">${r.pos + 1 < total ? "Next question" : "See results"}</button>` : ""}`;
    typeset(view);
    view.querySelector("#quit").addEventListener("click", async () => {
      if (Object.keys(r.res).length && !speed && confirm("Save this quiz for later?")) await data.putSaved(courseId, bookId, part, r);
      stopTimer(); history.back();
    });
    const save = view.querySelector("#save");
    if (save) save.addEventListener("click", async () => { await data.putSaved(courseId, bookId, part, r); toast("Saved. Resume it from the Quiz page."); history.back(); });
    view.querySelectorAll("[data-o]").forEach(b => b.addEventListener("click", () => {
      r.res[qi] = { ...(r.res[qi] || {}), chosen: +b.dataset.o };
      if (speed) { draw(); setTimeout(() => { r.pos++; draw(); }, 450); } else draw();
    }));
    const h = view.querySelector("#hint"); if (h) h.addEventListener("click", () => { r.res[qi] = { ...(r.res[qi] || {}), hint: true }; draw(); });
    const n = view.querySelector("#next"); if (n) n.addEventListener("click", () => { r.pos++; draw(); view.scrollTop = 0; });
    const s = view.querySelector("#show"); if (s) s.addEventListener("click", () => { r.res[qi] = { ...(r.res[qi] || {}), shown: true }; draw(); });
    const grade = got => { r.res[qi] = { ...(r.res[qi] || {}), got }; r.pos++; draw(); view.scrollTop = 0; };
    view.querySelectorAll("[data-got]").forEach(b => b.addEventListener("click", () => grade(b.dataset.got === "1")));
    if (q.kind !== "mc" && (res.shown || locked)) {
      let sx = null;
      view.ontouchstart = e => { sx = e.touches[0].clientX; };
      view.ontouchend = e => { if (sx == null) return; const dx = e.changedTouches[0].clientX - sx; sx = null; if (Math.abs(dx) > 90) grade(dx > 0); };
    } else { view.ontouchstart = view.ontouchend = null; }
    if (speed) tick();
  }

  function tick() {
    const el = view.querySelector("#clock"); if (!el) return;
    const left = Math.max(0, r.limit - (Date.now() - r.t0) / 1000);
    el.innerHTML = ring(100 * left / r.limit, 130, left < r.limit * 0.25 ? "var(--bad)" : left < r.limit * 0.5 ? "var(--warn)" : "var(--good)", `<div style="font-size:36px;font-weight:700">${Math.ceil(left)}</div><div class="sub small">seconds</div>`);
    if (left <= 0) { toast("Time is up."); end(); }
  }
  if (part === "speed") timer = setInterval(() => { r.elapsed = (Date.now() - r.t0) / 1000; tick(); }, 250);
  draw();
  return () => { stopTimer(); view.ontouchstart = view.ontouchend = null; };
}

// ---------------------------------------------------------------- the result and the review
function reviewCards(review) {
  return review.map((r, i) => {
    const q = r.snap; if (!q) return "";
    const body = [];
    if (q.kind === "mc") {
      if (!r.ok) body.push(`<div class="small" style="margin-top:6px">Your answer: ${r.chosen != null ? md(q.o[r.chosen]) : "(none)"}</div>`);
      body.push(`<div class="small" style="margin-top:4px">Answer: <b>${md(q.o[q.a])}</b></div>`);
      if (!r.ok && r.chosen != null && q.ofb && q.ofb[r.chosen]) body.push(`<div class="card explain w" style="margin-top:8px;font-size:13.5px">${md(q.ofb[r.chosen])}</div>`);
    }
    if (q.e) body.push(r.ok ? `<details style="margin-top:6px"><summary class="sub small">Explanation</summary><div class="small" style="margin-top:6px">${md(q.e)}</div></details>` : `<div class="card explain w" style="margin-top:8px;font-size:13.5px">${md(q.e)}</div>`);
    return `<div class="card"><div class="row" style="align-items:flex-start"><span style="width:24px;height:24px;border-radius:12px;background:${r.ok ? "var(--good)" : "var(--bad)"};color:#fff;display:flex;align-items:center;justify-content:center;font-size:13px;flex:none">${r.ok ? "✓" : "✗"}</span>
      <div class="grow"><div class="t" style="font-size:14.5px">${i + 1}. ${md(q.q)}</div>${r.hint ? `<div class="sub small" style="color:var(--warn)">hint used</div>` : ""}${body.join("")}</div></div></div>`;
  }).join("");
}

function results(view, ch, a, courseId) {
  const pct = a.total ? Math.round(100 * (a.correct - a.assisted) / a.total) : 0;
  const wrong = a.answers.filter(r => !r.ok);
  view.innerHTML = `${header(ch.name, LONG[a.part] + " · finished")}
    ${ring(pct, 160, pctColor(pct), `<div style="font-size:34px;font-weight:700">${a.correct}/${a.total}</div><div class="sub">${pct}%${a.assisted ? " unaided" : ""}</div>`)}
    <div class="row" style="gap:8px;justify-content:center"><span class="chip" style="background:var(--good)">${a.correct} right</span><span class="chip" style="background:var(--bad)">${a.total - a.correct} wrong</span>${a.hints_used ? `<span class="chip soft">${a.hints_used} hint${a.hints_used === 1 ? "" : "s"}</span>` : ""}</div>
    <div class="row" style="gap:10px;margin-top:16px"><a class="btn soft" href="#/guide/${ch.book_id}" style="flex:1;text-decoration:none">Open the guide</a><button class="btn" id="again" style="flex:1">Retake</button></div>
    <div class="sub small" style="text-align:center;margin-top:10px">Saved on the phone. It goes to your PC with Sync, Send Results to PC.</div>
    <div class="sec">Review</div>${reviewCards(wrong.length ? [...wrong, ...a.answers.filter(r => r.ok)] : a.answers)}`;
  typeset(view);
  view.querySelector("#again").addEventListener("click", () => { view.scrollTop = 0; run(view, courseId, ch.book_id, a.part); });
}

export async function attempts(view, courseId, bookId, part) {
  const ch = data.chapter(courseId, bookId);
  const mine = data.user.attempts.filter(a => a.course_id === courseId && a.book_id === bookId && (part === "all" || a.part === part)).reverse();
  view.innerHTML = header(ch ? ch.name : "Attempts", "Taken on this phone") + (mine.length ? mine.map((a, i) => {
    const pct = a.total ? Math.round(100 * (a.correct - a.assisted) / a.total) : 0;
    return `<details class="card"><summary class="row between"><span><b>${LONG[a.part]}</b><br><span class="sub small">${new Date(a.taken_at).toLocaleString()}</span></span><span class="chip" style="background:${pctColor(pct)}">${a.correct}/${a.total}</span></summary>
      <div style="margin-top:10px">${reviewCards(a.answers || [])}</div></details>`;
  }).join("") : `<div class="empty">No attempts on this phone yet. Attempts made on the PC show as scores on the Quiz page.</div>`);
  view.querySelectorAll("details").forEach(d => d.addEventListener("toggle", () => typeset(d)));
}
