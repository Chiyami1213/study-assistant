// The eye rest of the desktop (qtui/eyerest.py): every 20 minutes of use a card asks to look 6 m away for 20 seconds. Off in Settings.
import * as data from "./data.js";
import { ring } from "./util.js";

const EVERY = 20 * 60 * 1000, REST = 20;
let used = 0, last = Date.now(), timer = null;

export function start() {
  document.addEventListener("visibilitychange", () => { last = Date.now(); });
  timer = setInterval(() => {
    const now = Date.now();
    if (document.visibilityState === "visible") used += Math.min(now - last, 5000);
    last = now;
    if (used >= EVERY && data.user.settings.eyeRest && !document.querySelector(".eyerest")) show();
  }, 1000);
}

export function show() {
  used = 0;
  let left = REST;
  const el = document.createElement("div");
  el.className = "eyerest scrim";
  el.style.cssText = "display:flex;align-items:center;justify-content:center;padding:28px;z-index:60";
  const draw = () => {
    el.innerHTML = `<div class="card" style="width:100%;text-align:center;padding:26px 20px;background:var(--bg2)"><div style="font-size:46px">👁</div>
      <div class="t" style="font-size:21px;margin-top:6px">Rest your eyes</div><div class="sub" style="margin-top:6px">Look at something 6 m away for 20 seconds</div>
      ${ring(100 * left / REST, 130, "var(--good)", `<div style="font-size:36px;font-weight:700">${left}</div>`)}
      <div class="row" style="gap:10px;margin-top:8px"><button class="btn soft" data-a="skip" style="flex:1">Skip</button><button class="btn" data-a="snooze" style="flex:1">Snooze 5 min</button></div></div>`;
    el.querySelector('[data-a="skip"]').onclick = close;
    el.querySelector('[data-a="snooze"]').onclick = () => { close(); used = EVERY - 5 * 60 * 1000; };
  };
  const t = setInterval(() => { left--; if (left <= 0) close(); else draw(); }, 1000);
  function close() { clearInterval(t); el.remove(); }
  draw();
  document.body.appendChild(el);
}
