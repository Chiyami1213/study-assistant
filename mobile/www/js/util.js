// Shared helpers: escaping, the Markdown-with-TeX text of questions (as the desktop's qtui/quizhtml.md writes it), dates and times in the term's zone, icons, MathJax.
export const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const MATH = /(\$\$[\s\S]+?\$\$|\$[^$]+?\$)/g;
export function md(text) {
  // bold, italics, code and line breaks; the math is left for MathJax
  return String(text ?? "").split(MATH).map((part, i) => {
    if (i % 2) return esc(part);
    let s = esc(part);
    s = s.replace(/\*\*(.+?)\*\*/gs, "<b>$1</b>");
    s = s.replace(/(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])/gs, "<i>$1</i>");
    s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
    s = s.replace(/\n\s*\n/g, "<br><br>").replace(/ {2}\n|\n/g, "<br>");
    return s;
  }).join("");
}

export function typeset(el) {
  const go = () => { if (window.MathJax && MathJax.typesetPromise) MathJax.typesetPromise(el ? [el] : undefined).catch(() => {}); };
  if (window.MathJax && MathJax.typesetPromise) go(); else setTimeout(go, 400);
}

// ---------- dates (the term's zone for moments; plain YYYY-MM-DD days are local days already)
export const state = { manifest: null, zone: Intl.DateTimeFormat().resolvedOptions().timeZone, clock24: true };

export function todayISO() { return localISO(new Date()); }
export function localISO(d) {
  const p = new Intl.DateTimeFormat("en-CA", { timeZone: state.zone, year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(d);
  const g = t => p.find(x => x.type === t).value;
  return `${g("year")}-${g("month")}-${g("day")}`;
}
export function minutesOfDay(d) {
  const p = new Intl.DateTimeFormat("en-GB", { timeZone: state.zone, hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(d);
  return +p.find(x => x.type === "hour").value * 60 + +p.find(x => x.type === "minute").value;
}
export function clock(hhmm) {
  if (!hhmm) return "";
  const [h, m] = String(hhmm).split(":").map(Number);
  if (state.clock24) return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
  return `${(h % 12) || 12}:${String(m).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`;
}
export const clockMin = mins => clock(`${Math.floor(mins / 60)}:${mins % 60}`);
export function dayObj(iso) { const [y, m, d] = iso.split("-").map(Number); return new Date(Date.UTC(y, m - 1, d, 12)); }
export function addDays(iso, n) { const d = dayObj(iso); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }
export function daysBetween(a, b) { return Math.round((dayObj(b) - dayObj(a)) / 86400000); }
export function weekday(iso, len = "short") { return dayObj(iso).toLocaleDateString("en-US", { weekday: len, timeZone: "UTC" }); }
export function dayText(iso) { return dayObj(iso).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", timeZone: "UTC" }); }
export function monthText(iso) { return dayObj(iso).toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" }); }
export function inDays(iso) {
  const n = daysBetween(todayISO(), iso);
  return n < 0 ? "Overdue" : n === 0 ? "Today" : n === 1 ? "Tomorrow" : `${n} days`;
}
export function hm(minutes) {
  minutes = Math.round(minutes || 0);
  const h = Math.floor(Math.abs(minutes) / 60), m = Math.abs(minutes) % 60;
  return (minutes < 0 ? "−" : "") + (h ? `${h} h` : "") + (h && m ? " " : "") + (m || !h ? `${m} min` : "");
}

// ---------- colors that carry a meaning (the theme's own, like qtui/theme.status)
export const status = k => `var(--${k})`;
export function pctColor(p) { return p == null ? "var(--muted)" : p >= 80 ? "var(--good)" : p >= 60 ? "var(--warn)" : "var(--bad)"; }
export function textOn(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || ""); if (!m) return "#fff";
  const n = parseInt(m[1], 16), l = (0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
  return l > 0.62 ? "#111" : "#fff";
}

// ---------- icons (the same line icons as the desktop rail)
const P = {
  home: '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>',
  courses: '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/>',
  quiz: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7M12 17h.01"/>',
  schedule: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
  back: '<path d="M15 18l-6-6 6-6"/>', close: '<path d="M6 6l12 12M18 6L6 18"/>', search: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-5-5"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  prev: '<path d="M15 18l-6-6 6-6"/>', next: '<path d="M9 18l6-6-6-6"/>', plus: '<path d="M12 5v14M5 12h14"/>', minus: '<path d="M5 12h14"/>',
  sync: '<path d="M21 12a9 9 0 0 1-15.4 6.4L3 16M3 12a9 9 0 0 1 15.4-6.4L21 8"/><path d="M21 3v5h-5M3 21v-5h5"/>',
  library: '<path d="M4 19V5M9 19V5M14 19l-3-14M19 19l-3-14"/>',
};
export const icon = (name, extra = "") => `<svg class="i" viewBox="0 0 24 24" ${extra}>${P[name] || ""}</svg>`;

let toastTimer = null;
export function toast(text, ms = 2600) {
  let el = document.querySelector(".toast");
  if (!el) { el = document.createElement("div"); el.className = "toast"; document.body.appendChild(el); }
  el.textContent = text; el.style.display = "block";
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { el.style.display = "none"; }, ms);
}

export function ring(pct, size, color, inner) {
  const w = Math.round(size * 0.84);
  return `<div class="ring" style="width:${size}px;height:${size}px;background:conic-gradient(${color} 0 ${Math.max(0, Math.min(100, pct))}%,var(--input) 0)"><div style="width:${w}px;height:${w}px">${inner}</div></div>`;
}
