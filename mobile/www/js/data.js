// The data of the app: the manifest of the last export from the PC, the files in it, and what the student did on the phone (quiz attempts, work ticked done, saved quizzes).
import * as db from "./db.js";
import { state, todayISO } from "./util.js";

export const FORMAT = "study-assistant-phone", RESULTS_FORMAT = "study-assistant-phone-results";
export const user = { attempts: [], done: [], changes: [], settings: { mode: "device", eyeRest: true } };
let M = null, byCourse = {}, byBook = {};

export async function load() {
  M = await db.get("manifest") || null;
  user.attempts = await db.get("attempts") || [];
  user.done = await db.get("done") || [];
  user.changes = await db.get("changes") || [];
  user.settings = Object.assign({ mode: "device", eyeRest: true }, await db.get("settings") || {});
  index();
  return M;
}

function index() {
  state.manifest = M;
  byCourse = {}; byBook = {};
  if (!M) return;
  for (const c of M.courses || []) byCourse[c.id] = c;
  for (const b of M.books || []) byBook[b.id] = b;
  state.zone = (M.schedule && M.schedule.zone) || state.zone;
  state.clock24 = (M.appearance && M.appearance.time_format) !== "12h";
}

export const manifest = () => M;
export const courses = () => (M ? M.courses : []);
export const course = id => byCourse[id];
export const book = id => byBook[id];
export const books = () => (M ? M.books : []);
export const booksOf = (courseId, pred = () => true) => books().filter(b => b.course_ids.includes(+courseId) && pred(b));
export const chapters = courseId => (M && M.quizzes[String(courseId)]) || [];
export const chapter = (courseId, bookId) => chapters(courseId).find(c => c.book_id === +bookId);
export const isActive = c => c.status === "Active";
export const activeCourses = () => { const a = courses().filter(isActive); return a.length ? a : courses(); };

export async function fileBlob(name) { return db.get(name, "files"); }
export async function fileText(name) { const b = await fileBlob(name); return b ? await b.text() : null; }

// ---------- tasks and terms changed on the phone: kept as a list of changes, laid over the PC's lists and sent with the results
// {kind: "task" | "term", op: "add" | "edit" | "delete" | "active", ref: PC id or "p-<uid>" for one added here, fields, at, sent}
const shown = c => !c.sent || !M || c.at > (M.exported_at_utc || "");          // a change already sent stays until an export made after it
export async function change(kind, op, ref, fields = {}) {
  const at = new Date().toISOString().slice(0, 19) + "Z";
  if (op === "add") ref = `p-${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
  const own = typeof ref === "string" && ref.startsWith("p-") ? user.changes.find(c => c.kind === kind && c.op === "add" && c.ref === ref && !c.sent) : null;
  if (own && op === "edit") Object.assign(own.fields, fields);                  // a change to something added here and not sent yet: change that entry
  else if (own && op === "delete") user.changes = user.changes.filter(c => !(c.kind === kind && c.ref === ref && !c.sent));
  else user.changes.push({ kind, op, ref, fields, at, sent: false });
  await db.put("changes", user.changes);
  return ref;
}
export const unsentChanges = () => user.changes.filter(c => !c.sent);
function overlay(kind, base) {
  let list = base.map(x => ({ ...x }));
  for (const c of user.changes.filter(c => c.kind === kind && shown(c))) {
    if (c.op === "add" && !list.some(x => x.id === c.ref)) list.push({ ...c.fields, id: c.ref, phone: true });
    else if (c.op === "edit") list = list.map(x => (x.id === c.ref ? { ...x, ...c.fields, edited: true } : x));
    else if (c.op === "delete") list = list.filter(x => x.id !== c.ref);
    else if (c.op === "active") list = list.map(x => ({ ...x, active: x.id === c.ref }));
  }
  return list;
}
export const tasks = () => overlay("task", (M && M.tasks) || []).map(t => (isDone("Task", t.id) ? { ...t, state: "done" } : t));
export const task = id => tasks().find(t => String(t.id) === String(id));
export const terms = () => overlay("term", (M && M.terms) || []).sort((a, b) => (a.start || "").localeCompare(b.start || ""));
export function viewedTerm() {                       // the term the phone shows: the one picked here, else the PC's active term
  const list = terms(), pick = user.settings.viewTerm;
  return list.find(t => String(t.id) === String(pick)) || list.find(t => t.active) || (M && M.term && M.term.start ? M.term : null);
}

export async function saveSettings(patch) { Object.assign(user.settings, patch); await db.put("settings", user.settings); }

// ---------- quiz scores: the PC's (in the manifest) with the attempts made on the phone since laid over them
function pending(a) { return !a.sent || (M && a.taken_at > (M.exported_at_utc || "")); }

export function quizStats(courseId) {
  const base = JSON.parse(JSON.stringify((M && M.attempts[String(courseId)]) || {}));
  for (const a of user.attempts) {
    if (a.course_id !== +courseId || !pending(a)) continue;
    const s = base[a.book_id] || (base[a.book_id] = { attempts: 0, best: 0, parts: {} });
    const p = s.parts[a.part] || (s.parts[a.part] = { attempts: 0, best: 0 });
    p.attempts++; s.attempts++;
    p.best = Math.max(p.best, a.total ? Math.round(100 * (a.correct - a.assisted) / a.total) : 0);
    Object.assign(p, { last_correct: a.correct, last_total: a.total, last_assisted: a.assisted, last_at: a.taken_at });
  }
  for (const s of Object.values(base)) {
    const ps = Object.values(s.parts);
    s.last_correct = ps.reduce((t, p) => t + (p.last_correct || 0), 0);
    s.last_total = ps.reduce((t, p) => t + (p.last_total || 0), 0);
    s.last_assisted = ps.reduce((t, p) => t + (p.last_assisted || 0), 0);
  }
  return base;
}

export function partPct(p) { return p && p.last_total ? Math.round(100 * (p.last_correct - (p.last_assisted || 0)) / p.last_total) : null; }
export function bookPct(s) { return s && s.last_total ? Math.round(100 * (s.last_correct - (s.last_assisted || 0)) / s.last_total) : null; }

export async function addAttempt(a) {
  user.attempts.push({ ...a, uid: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`, taken_at: new Date().toISOString().slice(0, 19) + "Z", sent: false });
  await db.put("attempts", user.attempts);
}

export const unsent = () => user.attempts.filter(a => !a.sent);
export const undoneSent = () => user.done.filter(d => !d.sent);

// ---------- work ticked done on Home
export const isDone = (kind, id) => user.done.some(d => d.kind === kind && d.id === id);
export async function setDone(kind, id, on) {
  user.done = user.done.filter(d => !(d.kind === kind && d.id === id));
  if (on) user.done.push({ kind, id, at: new Date().toISOString(), sent: false });
  await db.put("done", user.done);
}

// ---------- saved (unfinished) quizzes
export const savedKey = (c, b, p) => `saved:${c}:${b}:${p}`;
export const getSaved = (c, b, p) => db.get(savedKey(c, b, p));
export const putSaved = (c, b, p, run) => db.put(savedKey(c, b, p), run);
export const dropSaved = (c, b, p) => db.del(savedKey(c, b, p));

// ---------- importing an export from the PC (a zip read entry by entry: a stored PDF is sliced from the picked file, never read into memory)
async function zipEntries(file) {
  const tailLen = Math.min(file.size, 65557);
  const tail = new DataView(await file.slice(file.size - tailLen).arrayBuffer());
  let eocd = -1;
  for (let i = tailLen - 22; i >= 0; i--) if (tail.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  if (eocd < 0) throw new Error("This is not a zip file.");
  let count = tail.getUint16(eocd + 10, true), cdSize = tail.getUint32(eocd + 12, true), cdOff = tail.getUint32(eocd + 16, true);
  if (cdOff === 0xffffffff || count === 0xffff) {                                   // a ZIP64 export (over 4 GB or very many files)
    const loc = eocd - 20;
    if (loc < 0 || tail.getUint32(loc, true) !== 0x07064b50) throw new Error("This zip is too large to read.");
    const z64off = Number(tail.getBigUint64(loc + 8, true));
    const z = new DataView(await file.slice(z64off, z64off + 56).arrayBuffer());
    count = Number(z.getBigUint64(32, true)); cdSize = Number(z.getBigUint64(40, true)); cdOff = Number(z.getBigUint64(48, true));
  }
  const cd = new DataView(await file.slice(cdOff, cdOff + cdSize).arrayBuffer());
  const dec = new TextDecoder();
  const out = [];
  let p = 0;
  for (let n = 0; n < count; n++) {
    if (cd.getUint32(p, true) !== 0x02014b50) throw new Error("The zip is damaged.");
    const method = cd.getUint16(p + 10, true);
    let csize = cd.getUint32(p + 20, true), usize = cd.getUint32(p + 24, true);
    const nameLen = cd.getUint16(p + 28, true), extraLen = cd.getUint16(p + 30, true), commentLen = cd.getUint16(p + 32, true);
    let local = cd.getUint32(p + 42, true);
    const name = dec.decode(new Uint8Array(cd.buffer, cd.byteOffset + p + 46, nameLen));
    let e = p + 46 + nameLen;                                                         // ZIP64 sizes and offset in the extra field
    const end = e + extraLen;
    while (e + 4 <= end) {
      const id = cd.getUint16(e, true), len = cd.getUint16(e + 2, true);
      if (id === 1) {
        let q = e + 4;
        if (usize === 0xffffffff) { usize = Number(cd.getBigUint64(q, true)); q += 8; }
        if (csize === 0xffffffff) { csize = Number(cd.getBigUint64(q, true)); q += 8; }
        if (local === 0xffffffff) { local = Number(cd.getBigUint64(q, true)); q += 8; }
      }
      e += 4 + len;
    }
    out.push({ name, method, csize, usize, local });
    p = end + commentLen;
  }
  return out;
}

async function entryBlob(file, e) {
  const h = new DataView(await file.slice(e.local, e.local + 30).arrayBuffer());
  const start = e.local + 30 + h.getUint16(26, true) + h.getUint16(28, true);
  const raw = file.slice(start, start + e.csize);
  if (e.method === 0) return raw;
  if (e.method === 8) return new Blob([window.fflate.inflateSync(new Uint8Array(await raw.arrayBuffer()), { out: new Uint8Array(e.usize) })]);
  throw new Error(`A file in the zip is packed in a way the app cannot read (${e.name}).`);
}

const typeOf = name => name.endsWith(".pdf") ? "application/pdf" : name.endsWith(".html") || name.endsWith(".htm") ? "text/html" : "application/octet-stream";

export async function importZip(file, progress = () => {}) {
  const entries = await zipEntries(file);
  const me = entries.find(e => e.name === "manifest.json");
  if (!me) throw new Error("This zip has no manifest: make it with Export for Phone on the PC (Settings, Backup, Phone).");
  const manifest = JSON.parse(await (await entryBlob(file, me)).text());
  if (manifest.format !== FORMAT) throw new Error("This zip is not an export for the phone.");
  if (manifest.version > 1) throw new Error("This export is from a newer Study Assistant. Update the phone app.");
  manifest.exported_at_utc = new Date(manifest.exported_at).toISOString().slice(0, 19) + "Z";
  const files = [];
  const wanted = entries.filter(e => e.name.startsWith("files/"));
  for (let i = 0; i < wanted.length; i++) {
    progress(i / wanted.length, wanted[i].name);
    const blob = await entryBlob(file, wanted[i]);
    files.push([wanted[i].name, new Blob([blob], { type: typeOf(wanted[i].name) })]);
  }
  progress(1, "Saving");
  await db.persist();
  await db.replaceFiles(files);
  await db.put("manifest", manifest);
  await db.put("lastSync", new Date().toISOString());
  M = manifest; index();
  user.changes = user.changes.filter(shown); await db.put("changes", user.changes);
  return { files: files.length };
}

// ---------- sending results back to the PC
export function resultsFile() {
  const attempts = unsent().map(a => ({ course_id: a.course_id, book_id: a.book_id, part: a.part, correct: a.correct, total: a.total, assisted: a.assisted || 0,
    notes_used: a.notes_used || 0, hints_used: a.hints_used || 0, taken_at: a.taken_at, answers: a.answers || null }));
  const done = undoneSent().map(d => ({ kind: d.kind, id: d.id, at: d.at }));
  const changes = unsentChanges().map(c => ({ kind: c.kind, op: c.op, ref: c.ref, fields: c.fields, at: c.at }));
  return { format: RESULTS_FORMAT, version: 1, made_at: new Date().toISOString(), from_export: M ? M.exported_at : null, attempts, done, changes };
}

export async function markSent() {
  for (const a of user.attempts) a.sent = true;
  for (const d of user.done) d.sent = true;
  for (const c of user.changes) c.sent = true;
  await db.put("attempts", user.attempts);
  await db.put("done", user.done);
  await db.put("changes", user.changes);
  await db.put("lastSent", new Date().toISOString());
}

export const lastSync = () => db.get("lastSync");
export const lastSent = () => db.get("lastSent");
export { todayISO };

// ---------- sync over Wi-Fi or a USB cable: the PC's Connect Phone window answers at http://<address>:8766 (datafiles/phone_link.py)
function pcBase(address) {
  let a = String(address || "").trim().replace(/\/+$/, "");
  if (!/^https?:\/\//.test(a)) a = "http://" + a;
  if (!/:\d+$/.test(a.replace(/^https?:\/\//, ""))) a += ":8766";
  return a;
}
async function pcCall(address, code, path, init = {}) {
  let r;
  try { r = await fetch(pcBase(address) + path, { ...init, headers: { ...(init.headers || {}), "X-Code": String(code).replace(/\s/g, "") } }); }
  catch (e) { throw new Error("The PC did not answer. Open Connect Phone on the PC (Settings, Backup, Phone) and check the address and that both are on the same Wi-Fi."); }
  if (!r.ok) { let msg = `The PC answered ${r.status}.`; try { msg = (await r.json()).error || msg; } catch (e) {} throw new Error(msg); }
  return r;
}
export async function pcHello(address, code) { return (await pcCall(address, code, "/hello")).json(); }
export async function pcDownload(address, code, progress = () => {}) {
  const r = await pcCall(address, code, "/export");
  const total = +r.headers.get("Content-Length") || 0, parts = [];
  let got = 0;
  if (r.body && r.body.getReader) {
    const reader = r.body.getReader();
    for (;;) { const { done, value } = await reader.read(); if (done) break; parts.push(value); got += value.length; progress(total ? got / total : 0, got); }
  } else parts.push(new Uint8Array(await r.arrayBuffer()));
  return new Blob(parts, { type: "application/zip" });
}
export async function pcSendResults(address, code) {
  const r = await pcCall(address, code, "/results", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(resultsFile()) });
  const out = await r.json();
  await markSent();
  return out.summary;
}
