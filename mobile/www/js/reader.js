// Reading: a study guide with its tabs (Notes, Mind Map, Equation Sheet, Assumptions, Quiz, Errata), any other HTML page (helper, grade explanation, preparation), and PDFs (pdf.js).
// A slide number in a guide opens the lecture slides as a sheet over the guide, at that page.
import * as data from "./data.js";
import { esc, icon, toast } from "./util.js";
import { header } from "./pages.js";

const MATHJAX_URL = new URL("lib/mathjax/tex-svg.js", location.href).href;
const BRIDGE = `<script>window.__saSend=function(m){try{parent.postMessage({sa:String(m)},"*")}catch(e){}};</script>`;

function prepare(html) {
  const mode = data.user.settings.mode === "device" ? "device" : data.user.settings.mode;
  let out = html.replace(/__SA_MODE__/g, mode).replace(/__SA_MATHJAX__/g, MATHJAX_URL);
  const m = /<head\b[^>]*>/i.exec(out);
  return m ? out.slice(0, m.index + m[0].length) + BRIDGE + out.slice(m.index + m[0].length) : BRIDGE + out;
}

function frameFor(html) {
  const f = document.createElement("iframe");
  f.className = "frame";
  f.setAttribute("sandbox", "allow-scripts allow-same-origin allow-popups allow-modals");
  f.srcdoc = prepare(html);
  return f;
}

function scrollTo(frame, section) {
  try {
    const doc = frame.contentDocument; if (!doc) return;
    if (!section) { frame.contentWindow.scrollTo(0, 0); return; }
    const el = doc.getElementById(section);
    if (el) { const d = el.closest("details"); if (d) d.open = true; el.scrollIntoView({ block: "start" }); }
  } catch (e) {}
}

function onMessages(handler) {
  const fn = e => { if (e.data && typeof e.data.sa === "string") handler(e.data.sa); };
  window.addEventListener("message", fn);
  return () => window.removeEventListener("message", fn);
}

function linkHandler(view, book) {
  return msg => {
    const [kind, ...rest] = msg.split(":");
    if (kind === "slide") {                                            // slide:<note id>:<lecture>:<page>
      const [, lec, page] = rest;
      const note = data.book(+rest[0]) || book, slides = (note && note.slides) || {};
      const deck = slides[lec] || slides[""] || Object.values(slides)[0];
      if (deck && data.book(deck)) openSheet(deck, +page || 1); else toast("Those slides are not on the phone. Tick Lecture Notes when you export.");
    } else if (kind === "note") {                                      // note:<lecture>:<section id>: another guide of the course
      const [lec, id] = rest;
      const target = data.booksOf(book.course_ids[0], b => b.kind === "Notes" && b.html && String(b.lecture).replace(/^0+/, "") === String(lec).replace(/^0+/, ""))[0];
      if (target) location.hash = `#/guide/${target.id}` + (id ? `/${id}` : ""); else toast("That guide is not on the phone.");
    } else if (kind === "doc") {                                       // doc:<link text>: another page of the course by its name
      const text = rest.join(":").toLowerCase();
      const target = data.booksOf(book.course_ids[0]).find(b => text.includes(b.title.toLowerCase()) || b.title.toLowerCase().includes(text));
      if (target) location.hash = `#/${target.html ? (target.kind === "Notes" ? "guide" : "page") : "pdf"}/${target.id}`; else toast("That page is not on the phone.");
    }
  };
}

// ---------------------------------------------------------------- a study guide with its tabs
export async function guide(view, bookId, section) {
  const b = data.book(bookId);
  if (!b) { view.innerHTML = `<div class="empty">This guide is not on the phone.</div>`; return; }
  const html = await data.fileText(b.file);
  const parts = b.parts && b.parts.length ? b.parts : [{ key: "notes", label: "Notes", section: null }];
  const lastKey = `tab:${b.id}`;
  let current = parts.find(p => p.section === section) || parts.find(p => p.label === localStorage.getItem(lastKey)) || parts[0];
  const course = data.course(b.course_ids[0]);
  view.className = "full";
  view.innerHTML = `<div class="pagehead">${header(b.name || b.title, (course ? course.name + " · " : "") + "Study guide", `<button class="iconbtn" id="slidesbtn" title="slides">${icon("library")}</button>`)}
    <div class="tabs">${parts.map((p, i) => `<button class="tab ${p === current ? "on" : ""}" data-i="${i}">${esc(p.label)}</button>`).join("")}</div></div>`;
  const frame = frameFor(html || "<p>The file is missing. Export again from the PC.</p>");
  view.appendChild(frame);
  frame.addEventListener("load", () => { if (section && section !== current.section) scrollTo(frame, section); else if (current.key !== "notes") scrollTo(frame, current.section); });
  view.querySelectorAll("[data-i]").forEach(t => t.addEventListener("click", () => {
    current = parts[+t.dataset.i]; localStorage.setItem(lastKey, current.label);
    view.querySelectorAll("[data-i]").forEach(x => x.classList.toggle("on", x === t));
    t.scrollIntoView({ inline: "center", block: "nearest" });
    scrollTo(frame, current.key === "notes" ? parts[0].section : current.section);
  }));
  let sx = null;                                                       // swipe across the tab strip area to change tabs
  view.querySelector(".pagehead").addEventListener("touchstart", e => { sx = e.touches[0].clientX; }, { passive: true });
  view.querySelector(".pagehead").addEventListener("touchend", e => {
    if (sx == null) return; const dx = e.changedTouches[0].clientX - sx; sx = null;
    if (Math.abs(dx) < 70) return;
    const i = parts.indexOf(current) + (dx < 0 ? 1 : -1);
    if (i >= 0 && i < parts.length) view.querySelector(`[data-i="${i}"]`).click();
  });
  view.querySelector("#slidesbtn").addEventListener("click", () => {
    const deck = (b.slides || {})[""] || Object.values(b.slides || {})[0];
    if (deck && data.book(deck)) openSheet(deck, 1);
    else {
      const any = data.booksOf(b.course_ids[0], x => !x.html && /Lecture|Slides/i.test(x.kind));
      if (any.length) openPicker(any); else toast("No slides of this course are on the phone.");
    }
  });
  const stop = onMessages(linkHandler(view, b));
  return () => { stop(); closeSheet(); };
}

// ---------------------------------------------------------------- any other HTML page
export async function page(view, bookId) {
  const b = data.book(bookId);
  if (!b) { view.innerHTML = `<div class="empty">This page is not on the phone.</div>`; return; }
  if (b.kind === "Notes") { location.replace(`#/guide/${bookId}`); return; }
  const html = await data.fileText(b.file);
  view.className = "full";
  view.innerHTML = `<div class="pagehead" style="padding-bottom:6px">${header(b.title, b.kind)}</div>`;
  const frame = frameFor(html || "<p>The file is missing.</p>");
  view.appendChild(frame);
  const paper = pairedPaper(b);
  if (paper) {
    const btn = document.createElement("button");
    btn.className = "iconbtn"; btn.innerHTML = icon("library"); btn.title = "paper";
    btn.addEventListener("click", () => openSheet(paper.id, 1));
    view.querySelector(".topbar").appendChild(btn);
  }
  const stop = onMessages(msg => {
    if (msg.startsWith("mark:") && paper) { const m = /@(\d+)/.exec(msg); openSheet(paper.id, m ? +m[1] : 1); return; }
    linkHandler(view, b)(msg);
  });
  return () => { stop(); closeSheet(); };
}

function pairedPaper(b) {
  // a helper goes with its problem file, a grade explanation with the graded paper (same number, same course)
  if (!/Helper|Explanation/.test(b.kind)) return null;
  const num = (/(\d+)/.exec(b.title.replace(/\(.*?\)/g, "")) || [])[1], word = /final/i.test(b.title) ? "final" : /midterm/i.test(b.title) ? "midterm" : null;
  const want = /Explanation/.test(b.kind) ? /Graded/ : /^(Homework|Exam)$/;
  const fits = x => !x.html && (want.test(x.kind) || /Homework|Exam/.test(x.kind)) && (word ? new RegExp(word, "i").test(x.title) : true) && (!num || new RegExp(`\\b${num}\\b`).test(x.title.replace(/\(.*?\)/g, "")));
  const list = data.booksOf(b.course_ids[0], fits);
  return list.find(x => want.test(x.kind)) || list[0] || null;
}

// ---------------------------------------------------------------- PDFs
let pdfjs = null;
async function lib() {
  if (!pdfjs) {
    pdfjs = await import("../lib/pdfjs/pdf.min.mjs");
    pdfjs.GlobalWorkerOptions.workerSrc = new URL("lib/pdfjs/pdf.worker.min.mjs", location.href).href;
  }
  return pdfjs;
}

class PdfView {
  constructor(host, bar, book) { this.host = host; this.bar = bar; this.book = book; this.scale = 1; this.pages = []; this.rendered = new Map(); }
  async open(startPage) {
    const blob = await data.fileBlob(this.book.file);
    if (!blob) { this.host.innerHTML = `<div class="empty">The file is missing. Export again from the PC.</div>`; return; }
    const L = await lib();
    this.doc = await L.getDocument({ data: new Uint8Array(await blob.arrayBuffer()), isEvalSupported: false }).promise;
    const first = await this.doc.getPage(1), vp = first.getViewport({ scale: 1 });
    this.base = (this.host.clientWidth - 16) / vp.width;
    this.ratio = vp.height / vp.width;
    this.layout();
    this.io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) this.render(+e.target.dataset.n); }), { root: this.host, rootMargin: "600px 0px" });
    this.pages.forEach(c => this.io.observe(c));
    this.host.addEventListener("scroll", () => this.track(), { passive: true });
    this.pinch();
    this.goto(startPage);
    this.drawBar();
  }
  layout() {
    const w = Math.round((this.host.clientWidth - 16) * this.scale), h = Math.round(w * this.ratio);
    if (!this.pages.length) {
      for (let n = 1; n <= this.doc.numPages; n++) { const c = document.createElement("canvas"); c.dataset.n = n; this.host.appendChild(c); this.pages.push(c); }
    }
    this.pages.forEach(c => { c.style.width = w + "px"; c.style.height = h + "px"; });
    this.rendered.clear();
  }
  async render(n) {
    const key = `${n}@${this.scale}`;
    if (this.rendered.get(n) === key) return;
    this.rendered.set(n, key);
    const page = await this.doc.getPage(n), c = this.pages[n - 1];
    const cssW = parseFloat(c.style.width), vp0 = page.getViewport({ scale: 1 }), dpr = Math.min(window.devicePixelRatio || 1, 2.5);
    const vp = page.getViewport({ scale: cssW / vp0.width * dpr });
    c.width = Math.round(vp.width); c.height = Math.round(vp.height); c.style.height = Math.round(vp.height / dpr) + "px";
    await page.render({ canvasContext: c.getContext("2d"), viewport: vp }).promise.catch(() => {});
  }
  current() {
    const top = this.host.scrollTop + 40;
    let n = 1; for (const c of this.pages) { if (c.offsetTop <= top) n = +c.dataset.n; else break; }
    return n;
  }
  track() { const n = this.current(); if (n !== this.page) { this.page = n; this.drawBar(); localStorage.setItem(`page:${this.book.id}`, n); } }
  goto(n) { n = Math.max(1, Math.min(this.doc.numPages, n)); const c = this.pages[n - 1]; this.host.scrollTop = c.offsetTop - 8; this.page = n; this.render(n); this.drawBar(); }
  zoom(f) {
    const n = this.current(); this.scale = Math.max(0.6, Math.min(4, this.scale * f)); this.layout();
    this.pages.forEach(c => { this.io.unobserve(c); this.io.observe(c); });
    this.goto(n);
  }
  pinch() {
    let d0 = null, s0 = 1;
    const dist = t => Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY);
    this.host.addEventListener("touchstart", e => { if (e.touches.length === 2) { d0 = dist(e.touches); s0 = 1; } }, { passive: true });
    this.host.addEventListener("touchmove", e => { if (d0 && e.touches.length === 2) { s0 = dist(e.touches) / d0; this.host.style.transform = `scale(${s0})`; this.host.style.transformOrigin = "center top"; } }, { passive: true });
    this.host.addEventListener("touchend", () => { if (d0) { this.host.style.transform = ""; const f = s0; d0 = null; if (Math.abs(f - 1) > 0.08) this.zoom(f); } });
  }
  async search(q) {
    q = q.trim().toLowerCase(); if (!q) return;
    const from = this.current();
    for (let k = 0; k < this.doc.numPages; k++) {
      const n = (from + k) % this.doc.numPages + 1;
      const tc = await (await this.doc.getPage(n)).getTextContent();
      if (tc.items.map(i => i.str).join(" ").toLowerCase().includes(q)) { this.goto(n); toast(`Found on page ${n}`); return; }
    }
    toast("Not found");
  }
  drawBar() {
    if (!this.doc) return;
    this.bar.querySelector(".pg").textContent = `Page ${this.page || 1} / ${this.doc.numPages} · ${Math.round(this.scale * 100)}%`;
  }
  destroy() { try { this.io && this.io.disconnect(); this.doc && this.doc.destroy(); } catch (e) {} }
}

function pdfChrome(book, closeBtn) {
  return `<div class="pdfwrap"></div>
    <div class="pdfbar"><button class="iconbtn" data-a="prev">${icon("prev")}</button><button class="iconbtn" data-a="out">${icon("minus")}</button>
      <span class="pg" style="font-weight:700;font-size:13.5px;flex:1;text-align:center"></span>
      <button class="iconbtn" data-a="in">${icon("plus")}</button><button class="iconbtn" data-a="find">${icon("search")}</button><button class="iconbtn" data-a="next">${icon("next")}</button></div>`;
}

function wire(root, v) {
  root.querySelectorAll("[data-a]").forEach(b => b.addEventListener("click", () => {
    const a = b.dataset.a;
    if (a === "prev") v.goto(v.current() - 1); else if (a === "next") v.goto(v.current() + 1);
    else if (a === "in") v.zoom(1.25); else if (a === "out") v.zoom(0.8);
    else if (a === "find") { const q = prompt("Find in this PDF"); if (q) v.search(q); }
  }));
}

export async function pdf(view, bookId, startPage) {
  const b = data.book(bookId);
  if (!b) { view.innerHTML = `<div class="empty">This file is not on the phone.</div>`; return; }
  view.className = "full";
  view.innerHTML = `<div class="pagehead" style="padding-bottom:6px">${header(b.name || b.title, b.kind + (b.pages ? ` · ${b.pages} pages` : ""))}</div>${pdfChrome(b)}`;
  const v = new PdfView(view.querySelector(".pdfwrap"), view.querySelector(".pdfbar"), b);
  wire(view, v);
  await v.open(startPage > 1 ? startPage : +(localStorage.getItem(`page:${b.id}`) || 1));
  return () => v.destroy();
}

// ---------------------------------------------------------------- the sheet over a guide
let sheet = null;
function closeSheet() { if (sheet) { sheet.view && sheet.view.destroy(); sheet.el.remove(); sheet.scrim.remove(); sheet = null; } }
document.addEventListener("sa-close-sheet", closeSheet);

export async function openSheet(bookId, pageNo) {
  closeSheet();
  const b = data.book(bookId);
  const scrim = document.createElement("div"); scrim.className = "scrim"; scrim.addEventListener("click", closeSheet);
  const el = document.createElement("div"); el.className = "sheet";
  el.innerHTML = `<div class="grab"></div><div class="row" style="padding:0 14px 8px"><div class="grow"><div class="t ell">${esc(b.title)}</div><div class="sub small">${esc(b.kind)}</div></div>
    <button class="iconbtn" data-close>${icon("close")}</button></div>${pdfChrome(b)}`;
  document.body.append(scrim, el);
  el.querySelector("[data-close]").addEventListener("click", closeSheet);
  let y0 = null;                                                       // drag the grab bar down to close
  const grab = el.querySelector(".grab");
  grab.addEventListener("touchstart", e => { y0 = e.touches[0].clientY; }, { passive: true });
  grab.addEventListener("touchmove", e => { if (y0 != null) el.style.transform = `translateY(${Math.max(0, e.touches[0].clientY - y0)}px)`; }, { passive: true });
  grab.addEventListener("touchend", e => { const dy = e.changedTouches[0].clientY - (y0 || 0); y0 = null; if (dy > 120) closeSheet(); else el.style.transform = ""; });
  const v = new PdfView(el.querySelector(".pdfwrap"), el.querySelector(".pdfbar"), b);
  sheet = { el, scrim, view: v };
  wire(el, v);
  await v.open(pageNo || 1);
}

function openPicker(list) {
  closeSheet();
  const scrim = document.createElement("div"); scrim.className = "scrim";
  const el = document.createElement("div"); el.className = "sheet"; el.style.top = "40%";
  el.innerHTML = `<div class="grab"></div><div style="padding:0 18px;overflow:auto"><div class="t" style="margin-bottom:6px">Open slides</div><div class="list" style="padding:0">${list.map(b => `<button class="li" data-id="${b.id}" style="width:100%;text-align:left"><span class="grow t ell" style="font-size:14px">${esc(b.name || b.title)}</span><span class="sub">›</span></button>`).join("")}</div></div>`;
  document.body.append(scrim, el);
  sheet = { el, scrim, view: null };
  scrim.addEventListener("click", closeSheet);
  el.querySelectorAll("[data-id]").forEach(x => x.addEventListener("click", () => openSheet(+x.dataset.id, 1)));
}
