// The schedule from the PC: a day with a week strip, a week grid, a month, and the task list with each task's cushion (the free time left before its deadline).
import * as data from "./data.js";
import { taskEditor } from "./manage.js";
import { esc, icon, todayISO, addDays, dayText, monthText, weekday, daysBetween, localISO, minutesOfDay, clock, clockMin, hm, dayObj, textOn } from "./util.js";

const LEVEL = { green: "var(--good)", yellow: "var(--warn)", red: "var(--bad)" };
const SHOWN = ["class", "activity", "event"];

function itemsOf(day) {
  const s = data.manifest().schedule || {};
  const out = [];
  for (const b of s.blocks || []) {
    if (b.all_day || !SHOWN.includes(b.kind)) continue;
    if (localISO(new Date(b.start)) !== day) continue;
    const c = b.kind === "class" ? data.course(b.owner_id) : null;
    out.push({ start: minutesOfDay(new Date(b.start)), end: minutesOfDay(new Date(b.end)) || 1440, label: b.label, sub: [b.kind === "class" ? "Class" : b.kind === "activity" ? "Activity" : "Event", b.location].filter(Boolean).join(" · "), color: b.color || (c ? c.color : "#6b7280"), kind: b.kind });
  }
  for (const x of s.sessions || []) {
    if (localISO(new Date(x.start)) !== day) continue;
    out.push({ start: minutesOfDay(new Date(x.start)), end: minutesOfDay(new Date(x.end)) || 1440, label: x.label, sub: "Study session", color: x.color, kind: "study" });
  }
  return out.sort((a, b) => a.start - b.start);
}

const allday = day => ((data.manifest().schedule || {}).allday || {})[day] || [];

function hourRange(lists) {
  let lo = 8 * 60, hi = 20 * 60;
  for (const l of lists) for (const it of l) { lo = Math.min(lo, it.start); hi = Math.max(hi, it.end); }
  return [Math.floor(lo / 60), Math.min(24, Math.ceil(hi / 60))];
}

function seg(view, current, day) {
  return `<div class="seg" style="margin:8px 0 10px">${[["day", "Day"], ["week", "Week"], ["month", "Month"], ["tasks", "Tasks"]].map(([k, l]) => `<button class="${k === current ? "on" : ""}" onclick="saGo('schedule/${k}/${day}')">${l}</button>`).join("")}</div>`;
}

function inRange(day) {
  const s = data.manifest().schedule || {};
  return !s.first || (day >= s.first && day <= s.last);
}

export async function show(view, mode, day) {
  day = day || todayISO();
  const fn = { day: dayView, week: weekView, month: monthView, tasks: taskView }[mode] || dayView;
  fn(view, day);
}

function weekStart(day) { const wd = (dayObj(day).getUTCDay() + 6) % 7; return addDays(day, -wd); }

function dayView(view, day) {
  const today = todayISO(), ws = weekStart(day), items = itemsOf(day);
  const [h0, h1] = hourRange([items]), PX = 44;
  const dots = d => { const has = allday(d).length; return has ? `<div class="dot" style="background:${allday(d)[0][1]}"></div>` : `<div class="dot"></div>`; };
  const tasks = data.tasks().filter(t => t.state !== "done" && t.due && t.cushion != null).sort((a, b) => a.cushion - b.cushion);
  const tight = tasks[0];
  const nowMin = minutesOfDay(new Date());
  view.innerHTML = `<div class="row between"><h1>${esc(monthText(day).split(" ")[0])}</h1><button class="chip soft" style="font-size:13px;padding:6px 12px" onclick="saGo('schedule/day/${today}')">Today</button></div>
    ${seg(view, "day", day)}
    <div class="week"><button class="iconbtn" onclick="saGo('schedule/day/${addDays(ws, -7)}')" style="width:24px">${icon("prev")}</button>
      ${[0, 1, 2, 3, 4, 5, 6].map(i => { const d = addDays(ws, i); return `<button class="${d === day ? "on" : ""}" onclick="saGo('schedule/day/${d}')"><div class="sub small" style="${d === today ? "color:var(--accent)" : ""}">${weekday(d)}</div><div class="d">${+d.slice(8)}</div>${dots(d)}</button>`; }).join("")}
      <button class="iconbtn" onclick="saGo('schedule/day/${addDays(ws, 7)}')" style="width:24px">${icon("next")}</button></div>
    <div class="sub" style="font-weight:700;margin:6px 0">${esc(dayText(day))}</div>
    ${tight ? `<div class="card" style="padding:10px 14px;margin:8px 0 10px;display:flex;align-items:center;gap:10px"><span style="width:10px;height:10px;border-radius:5px;background:${LEVEL[tight.level] || "var(--muted)"}"></span><div class="small grow" style="font-weight:600">Cushion before ${esc(tight.title)}: ${hm(tight.cushion)} ${tight.cushion < 0 ? "short" : "free"}</div></div>` : ""}
    ${allday(day).map(([l, c]) => `<div class="card" style="padding:8px 12px;margin:6px 0;border-left:4px solid ${c};font-size:13.5px;font-weight:600">${esc(l)}</div>`).join("")}
    ${!inRange(day) ? `<div class="empty">This day is outside what was exported. Export again on the PC for later days.</div>` :
      `<div class="grid" style="height:${(h1 - h0) * PX + 10}px;margin-top:12px">
        ${Array.from({ length: h1 - h0 + 1 }, (_, i) => `<div class="hr" style="top:${i * PX}px"><span>${clockMin((h0 + i) * 60)}</span></div>`).join("")}
        ${items.map(it => `<div class="ev" style="left:56px;right:2px;top:${(it.start - h0 * 60) / 60 * PX + 1}px;height:${Math.max(20, (it.end - it.start) / 60 * PX - 2)}px;background:color-mix(in srgb,${it.color} ${it.kind === "study" ? 25 : 40}%,var(--bg));border-left:4px solid ${it.color};${it.kind === "study" ? "border-style:solid dashed dashed solid;border-width:1px 1px 1px 4px" : ""}">${esc(it.label)}<small>${esc(it.sub)} · ${clockMin(it.start)} – ${clockMin(it.end % 1440)}</small></div>`).join("")}
        ${day === today && nowMin >= h0 * 60 && nowMin <= h1 * 60 ? `<div class="now" style="left:50px;right:0;top:${(nowMin - h0 * 60) / 60 * PX}px"></div>` : ""}
      </div>${items.length ? "" : `<div class="sub" style="text-align:center;margin-top:-40px">Nothing planned.</div>`}`}`;
  let sx = null;                                                       // swipe for the next or previous day
  view.ontouchstart = e => { sx = e.touches[0].clientX; };
  view.ontouchend = e => { if (sx == null) return; const dx = e.changedTouches[0].clientX - sx; sx = null; if (Math.abs(dx) > 90) window.saGo(`schedule/day/${addDays(day, dx < 0 ? 1 : -1)}`); };
}

function weekView(view, day) {
  const ws = weekStart(day), today = todayISO();
  const days = [0, 1, 2, 3, 4, 5, 6].map(i => addDays(ws, i)), lists = days.map(itemsOf);
  const [h0, h1] = hourRange(lists), PX = 36, W = `calc((100% - 30px) / 7)`;
  view.ontouchstart = view.ontouchend = null;
  view.innerHTML = `<div class="row between"><h1 style="font-size:22px">${esc(dayText(ws).replace(/^\w+, /, ""))} – ${esc(dayText(days[6]).replace(/^\w+, /, ""))}</h1>
      <div class="row" style="gap:2px"><button class="iconbtn" onclick="saGo('schedule/week/${addDays(ws, -7)}')">${icon("prev")}</button><button class="iconbtn" onclick="saGo('schedule/week/${addDays(ws, 7)}')">${icon("next")}</button></div></div>
    ${seg(view, "week", day)}
    <div style="display:flex;margin-left:30px">${days.map(d => `<button style="flex:1;text-align:center;font-size:12px;font-weight:700;color:${d === today ? "var(--accent)" : "var(--muted)"}" onclick="saGo('schedule/day/${d}')">${weekday(d).slice(0, 2)}<br>${+d.slice(8)}</button>`).join("")}</div>
    <div class="grid" style="height:${(h1 - h0) * PX + 8}px;margin-top:6px">
      ${Array.from({ length: h1 - h0 + 1 }, (_, i) => `<div class="hr" style="top:${i * PX}px"><span style="font-size:10px">${h0 + i}</span></div>`).join("")}
      ${lists.map((items, i) => items.map(it => `<div class="ev" onclick="saGo('schedule/day/${days[i]}')" style="left:calc(30px + ${i} * ${W} + 1px);width:calc(${W} - 3px);top:${(it.start - h0 * 60) / 60 * PX}px;height:${Math.max(14, (it.end - it.start) / 60 * PX - 2)}px;background:color-mix(in srgb,${it.color} 45%,var(--bg));border-left:3px solid ${it.color};font-size:10px;padding:2px 3px">${esc(it.label)}</div>`).join("")).join("")}
    </div>
    <div class="row wrap" style="gap:6px;margin-top:10px">${days.flatMap(d => allday(d).map(([l, c]) => `<span class="chip" style="background:${c};color:${textOn(c)}">${esc(weekday(d))}: ${esc(l)}</span>`)).join("")}</div>`;
}

function monthView(view, day) {
  const first = day.slice(0, 8) + "01", today = todayISO();
  const lead = (dayObj(first).getUTCDay() + 6) % 7, start = addDays(first, -lead);
  const prev = addDays(first, -1).slice(0, 8) + "01", next = addDays(first, 32).slice(0, 8) + "01";
  const cells = Array.from({ length: 42 }, (_, i) => addDays(start, i));
  view.ontouchstart = view.ontouchend = null;
  const listDay = day;
  view.innerHTML = `<div class="row between"><h1>${esc(monthText(first))}</h1><div class="row" style="gap:2px"><button class="iconbtn" onclick="saGo('schedule/month/${prev}')">${icon("prev")}</button><button class="iconbtn" onclick="saGo('schedule/month/${next}')">${icon("next")}</button></div></div>
    ${seg(view, "month", day)}
    <div class="mgrid">${["M", "T", "W", "T", "F", "S", "S"].map(d => `<div style="text-align:center;font-size:12px;font-weight:700;color:var(--muted);padding-bottom:4px">${d}</div>`).join("")}
      ${cells.map(d => { const inM = d.slice(0, 7) === first.slice(0, 7), ad = allday(d), cls = itemsOf(d).filter(x => x.kind !== "class");
        return `<button class="mcell ${d === today ? "today" : ""}" style="${inM ? "" : "opacity:.35"}" onclick="saGo('schedule/month/${d}')"><span style="${d === today ? "color:var(--accent)" : ""}${d === listDay ? ";text-decoration:underline" : ""}">${+d.slice(8)}</span>${[...ad.map(x => x[1]), ...cls.map(x => x.color)].slice(0, 3).map(c => `<i style="background:${c}"></i>`).join("")}</button>`; }).join("")}</div>
    <div class="sec">${esc(dayText(listDay))}</div>
    <div class="card list">${[...allday(listDay).map(([l, c]) => `<div class="li"><span style="width:10px;height:28px;border-radius:5px;background:${c}"></span><div class="grow t">${esc(l)}</div></div>`),
      ...itemsOf(listDay).map(it => `<div class="li"><span style="width:10px;height:28px;border-radius:5px;background:${it.color}"></span><div class="grow"><div class="t">${esc(it.label)}</div><div class="sub small">${clockMin(it.start)} – ${clockMin(it.end % 1440)} · ${esc(it.sub)}</div></div></div>`)].join("") || `<div class="li sub">Nothing on this day.</div>`}</div>
    <a class="btn soft" style="margin-top:10px;text-decoration:none" href="#/schedule/day/${listDay}">Open the day</a>`;
}

function taskView(view, day) {
  view.ontouchstart = view.ontouchend = null;
  let by = "due";
  const draw = () => {
    const tasks = data.tasks().filter(t => t.state !== "done");
    const local = t => t.due ? localISO(new Date(t.due)) : null;
    const today = todayISO(), weekEnd = addDays(weekStart(today), 6);
    let groups;
    if (by === "course") {
      const m = new Map();
      for (const t of tasks) { const k = t.personal ? "Personal" : (data.course(t.course_id) || {}).name || "Other"; if (!m.has(k)) m.set(k, []); m.get(k).push(t); }
      groups = [...m];
    } else {
      const g = { Overdue: [], "This week": [], "Next week": [], Later: [], "No due date": [] };
      for (const t of tasks) { const d = local(t); g[!d ? "No due date" : d < today ? "Overdue" : d <= weekEnd ? "This week" : d <= addDays(weekEnd, 7) ? "Next week" : "Later"].push(t); }
      groups = Object.entries(g).filter(([, l]) => l.length);
    }
    for (const [, l] of groups) l.sort((a, b) => (a.due || "9").localeCompare(b.due || "9"));
    const row = t => {
      const c = data.course(t.course_id), d = local(t), time = t.due ? clockMin(minutesOfDay(new Date(t.due))) : "";
      const left = Math.max(0, (t.estimate || 0) - (t.logged || 0));
      return `<div class="li"><button class="check" data-task="${esc(t.id)}"></button><div class="grow" data-edit="${esc(t.id)}"><div class="t ell" style="font-size:14.5px">${esc(t.title)}${t.phone || t.edited ? ` <span class="sub small">· changed on phone</span>` : ""}</div>
        <div class="sub small ell"><span style="color:${c ? c.color : "var(--muted)"}">●</span> ${esc(c ? c.code || c.name : t.personal ? "Personal" : "")} · ${esc(t.category)}${d ? " · " + esc(dayText(d)) + " " + time : ""}</div>
        ${t.cushion != null && !t.phone && !t.edited ? `<div class="small" style="font-weight:600;color:${LEVEL[t.level] || "var(--muted)"};margin-top:2px">${hm(left)} left · ${t.cushion < 0 ? hm(-t.cushion) + " short" : hm(t.cushion) + " cushion"}</div>` : left ? `<div class="sub small">${hm(left)} left</div>` : ""}</div></div>`;
    };
    view.innerHTML = `<div class="row between"><h1>Tasks</h1><button class="iconbtn" id="t-new" aria-label="add a task">${icon("plus")}</button></div>${seg(view, "tasks", day)}
      <div class="tabs">${[["due", "By due date"], ["course", "By course"]].map(([k, l]) => `<button class="tab ${by === k ? "on" : ""}" data-by="${k}">${l}</button>`).join("")}</div>
      ${groups.length ? groups.map(([name, l]) => `<div class="sec">${esc(name)}</div><div class="card list">${l.map(row).join("")}</div>`).join("") : `<div class="empty">No open tasks.</div>`}
      <p class="sub small" style="text-align:center;margin-top:14px">Tap a task to change or delete it, or + to add one. Changes and ticks reach your PC with your next results; plan study time on the PC.</p>`;
    view.querySelector("#t-new").addEventListener("click", () => taskEditor(null, draw));
    view.querySelectorAll("[data-edit]").forEach(b => b.addEventListener("click", () => taskEditor(b.dataset.edit, draw)));
    view.querySelectorAll("[data-by]").forEach(b => b.addEventListener("click", () => { by = b.dataset.by; draw(); }));
    view.querySelectorAll("[data-task]").forEach(b => b.addEventListener("click", async () => { await data.setDone("Task", /^\d+$/.test(b.dataset.task) ? +b.dataset.task : b.dataset.task, true); b.classList.add("done"); setTimeout(draw, 500); }));
  };
  draw();
}
