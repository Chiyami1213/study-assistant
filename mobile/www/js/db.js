// Offline storage of the phone app (IndexedDB): the files of the last export ("files"), its manifest and the student's own state ("kv": quiz attempts made on the phone,
// work ticked done, saved quizzes, settings). Importing a new export replaces the files and the manifest; the student's own state is kept.
const NAME = "study-assistant", VERSION = 1;
let dbp = null;

function open() {
  if (!dbp) {
    dbp = new Promise((resolve, reject) => {
      const req = indexedDB.open(NAME, VERSION);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains("files")) db.createObjectStore("files");
        if (!db.objectStoreNames.contains("kv")) db.createObjectStore("kv");
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }
  return dbp;
}

function tx(store, mode, fn) {
  return open().then(db => new Promise((resolve, reject) => {
    const t = db.transaction(store, mode), s = t.objectStore(store);
    let out;
    Promise.resolve(fn(s)).then(v => { out = v; });
    t.oncomplete = () => resolve(out);
    t.onerror = () => reject(t.error);
    t.onabort = () => reject(t.error);
  }));
}

function req(r) { return new Promise((resolve, reject) => { r.onsuccess = () => resolve(r.result); r.onerror = () => reject(r.error); }); }

export const get = (key, store = "kv") => open().then(db => req(db.transaction(store).objectStore(store).get(key)));
export const put = (key, value, store = "kv") => tx(store, "readwrite", s => { s.put(value, key); });
export const del = (key, store = "kv") => tx(store, "readwrite", s => { s.delete(key); });
export const keys = (store = "files") => open().then(db => req(db.transaction(store).objectStore(store).getAllKeys()));

export function replaceFiles(entries) {
  // entries: [[name, Blob]]; everything else in "files" is removed first (a new export replaces the last one)
  return tx("files", "readwrite", s => { s.clear(); for (const [name, blob] of entries) s.put(blob, name); });
}

export async function usage() {
  try { const e = await navigator.storage.estimate(); return e.usage || 0; } catch (e) { return 0; }
}

export async function persist() {
  try { if (navigator.storage && navigator.storage.persist) return await navigator.storage.persist(); } catch (e) {}
  return false;
}
