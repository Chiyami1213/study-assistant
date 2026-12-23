// The shell of the phone app: the theme from the desktop, the bottom bar, and the pages by address (#/home, #/course/3/exams, #/guide/12, #/pdf/40/14, #/quiz/3, #/run/3/12/concept, #/schedule/day ...).
import * as data from "./data.js";
import { icon, state } from "./util.js";
import * as pages from "./pages.js";
import * as manage from "./manage.js";
import * as reader from "./reader.js";
import * as quiz from "./quiz.js";
import * as schedule from "./schedule.js";
import * as eyerest from "./eyerest.js";

const NAV = [["home", "Home"], ["courses", "Courses"], ["quiz", "Quiz"], ["schedule", "Schedule"]];
const view = document.getElementById("view"), nav = document.getElementById("nav");
let cleanup = null;

nav.innerHTML = NAV.map(([k, label]) => `<a href="#/${k}" data-k="${k}"><span class="pill">${icon(k)}</span>${label}</a>`).join("");

let themed = [];                                       // the color variables the last theme set, taken off before the next one
export function themeOf(m) {
  const a = (m && m.appearance) || {}, pick = data.user.settings.theme;
  return (pick && (a.themes || []).find(t => t.key === pick)) || { key: a.theme, dark: a.dark, light: a.light };
}
export function applyTheme() {
  const m = data.manifest(), a = (m && m.appearance) || {};
  const mode = data.user.settings.mode === "device" ? (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark") : data.user.settings.mode;
  const colors = themeOf(m)[mode] || null, root = document.documentElement.style;
  for (const k of themed) root.removeProperty(`--${k}`);
  themed = [];
  if (colors) for (const [k, v] of Object.entries(colors)) if (/^[a-z0-9-]+$/.test(k) && typeof v === "string" && !v.includes(",")) { root.setProperty(`--${k}`, v); themed.push(k); }
  if (!colors && mode === "light") Object.entries({ bg: "#ffffff", bg2: "#f4f5f7", input: "#eef0f4", border: "#d9dce3", text: "#2b2d33", card: "#f5f6f8", accent: "#2f6fe0", active: "#dfe8fb", qcard: "#f4f6fb", qline: "#d3d9e6" }).forEach(([k, v]) => { root.setProperty(`--${k}`, v); themed.push(k); });
  root.setProperty("--muted", mode === "light" ? "#6b7280" : "#9aa0ab");
  const fonts = { quicksand: "Quicksand", source: "Source Sans Pro", atkinson: "Atkinson Hyperlegible" };
  root.setProperty("--font", `"${fonts[a.font] || "Quicksand"}"`);
  document.documentElement.dataset.mode = mode;
  document.querySelector('meta[name="theme-color"]').setAttribute("content", getComputedStyle(document.documentElement).getPropertyValue("--bg").trim() || "#0e1117");
}
matchMedia("(prefers-color-scheme: light)").addEventListener("change", applyTheme);

const ROUTES = [
  [/^home$/, () => pages.home(view), "home"],
  [/^courses$/, () => pages.courses(view), "courses"],
  [/^course\/(\d+)(?:\/(\w+))?$/, m => pages.course(view, +m[1], m[2] || "overview"), "courses"],
  [/^library(?:\/(\d+))?$/, m => pages.library(view, m[1] ? +m[1] : null), "courses"],
  [/^guide\/(\d+)(?:\/([\w-]+))?$/, m => reader.guide(view, +m[1], m[2]), null],
  [/^page\/(\d+)$/, m => reader.page(view, +m[1]), null],
  [/^pdf\/(\d+)(?:\/(\d+))?$/, m => reader.pdf(view, +m[1], m[2] ? +m[2] : 1), null],
  [/^quiz(?:\/(\d+))?$/, m => quiz.list(view, m[1] ? +m[1] : null), "quiz"],
  [/^run\/(\d+)\/(\d+)\/(\w+)$/, m => quiz.run(view, +m[1], +m[2], m[3]), null],
  [/^attempts\/(\d+)\/(\d+)\/(\w+)$/, m => quiz.attempts(view, +m[1], +m[2], m[3]), "quiz"],
  [/^schedule(?:\/(\w+))?(?:\/([\d-]+))?$/, m => schedule.show(view, m[1] || "day", m[2]), "schedule"],
  [/^settings$/, () => pages.settings(view), "home"],
  [/^terms$/, () => manage.termsPage(view), "home"],
  [/^sync$/, () => pages.sync(view), "home"],
];

async function route() {
  const path = location.hash.replace(/^#\/?/, "") || "home";
  if (typeof cleanup === "function") { try { cleanup(); } catch (e) {} }
  cleanup = null;
  view.className = ""; view.scrollTop = 0;
  if (!data.manifest() && !/^(sync|settings)$/.test(path)) { cleanup = await pages.welcome(view); nav.classList.add("hidden"); return; }
  for (const [rx, fn, tab] of ROUTES) {
    const m = rx.exec(path);
    if (!m) continue;
    nav.classList.toggle("hidden", tab === null);
    for (const a of nav.querySelectorAll("a")) a.classList.toggle("on", a.dataset.k === tab);
    try { cleanup = await fn(m); } catch (e) { console.error(e); view.innerHTML = `<div class="empty"><div class="big">⚠️</div>Something went wrong on this page.<br><span class="small">${String(e.message || e)}</span><br><br><a href="#/home">Back to Home</a></div>`; }
    return;
  }
  location.hash = "#/home";
}

export const go = path => { location.hash = "#/" + path; };
export const back = fallback => { if (history.length > 1) history.back(); else go(fallback || "home"); };
window.saGo = go; window.saBack = back;

(async function start() {
  await data.load();
  applyTheme();
  window.addEventListener("hashchange", route);
  route();
  eyerest.start();
  if (window.Capacitor && window.Capacitor.Plugins && window.Capacitor.Plugins.App) {          // the PC's Use USB Cable opens the app with a sync request to allow
    const A = window.Capacitor.Plugins.App;
    A.addListener("appUrlOpen", e => pages.usbRequest(e && e.url));
    A.getLaunchUrl().then(r => { if (r && r.url) pages.usbRequest(r.url); }).catch(() => {});
  }
  window.saUsbRequest = url => pages.usbRequest(url);                                      // for trying it in a browser
  if (window.Capacitor && window.Capacitor.Plugins && window.Capacitor.Plugins.App) {          // the phone's back button walks back through the pages
    window.Capacitor.Plugins.App.addListener("backButton", () => {
      if (document.querySelector(".sheet")) { document.dispatchEvent(new CustomEvent("sa-close-sheet")); return; }
      const path = location.hash.replace(/^#\/?/, "") || "home";
      if (path === "home") window.Capacitor.Plugins.App.minimizeApp(); else back();
    });
  }
})();

export { state };
