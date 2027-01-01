// Opens one measured v6 recording and keeps the visitor's place in it. `c.label` is the answer: only code that checks `state.done` may read it.
import { get } from "../cases.js";
import { engines } from "./engines.js";
const COLS = ["y", "ref", "spread", "light", "v", "i", "v_ref", "i_ref", "el"], open = new Map(), KEEP = 4;      // full detector results kept per recording, about 1 MB each
export const RULE = { drop: 0.1, seconds: 900, neighbours: 0.2 };     // the ordinary alarm in docs/V6_PROTOCOL.md

export const cases = async () => [...(await get("data/v6_1/cases/index.json")), ...(open.has("yours") ? [{ key: "yours", name: "Your file", about: open.get("yours").c.upload.name, clocks: false }] : [])];
export async function openCase(key) {
  if (!open.has(key)) open.set(key, make(await get(`data/v6_1/cases/${key}.json`), await engines()));
  const v = open.get(key); if (!whole(v.E)) v.E = await engines().catch(() => v.E);      // a file that failed is asked for again. The visitor's place stays
  return v;
}
const whole = (E) => { try { return Boolean(E.visibility && E.recover && E.table); } catch { return false; } };
export const keep = (v) => open.set(v.c.key, v);
export const has = (key) => open.has(key);
export const forget = (key) => open.delete(key);
/** The first k + 1 readings. Every engine call goes through here, so an engine cannot see what the page has not reached. */
export const upTo = (s, k) => ({ step: s.step, cal: s.cal, t: s.t.slice(0, k + 1), ...Object.fromEntries(COLS.map((n) => [n, s[n] && s[n].slice(0, k + 1)])) });

/** Ordinary alarm: 15 minutes in a row at least 10% under the neighbours while they make 20% or more. Returns reading indexes. A gap starts the count again. */
export function ordinary(s) {
  const need = Math.round(RULE.seconds / s.step), out = []; let run = 0;
  for (let k = 0; k < s.t.length; k++) { const y = s.y[k], r = s.ref[k]; run = y !== null && r !== null && r >= RULE.neighbours && y <= (1 - RULE.drop) * r ? run + 1 : 0; if (run === need) out.push(k); }
  return out;
}

export function make(c, E) {
  const t = Array.from({ length: c.n }, (_, i) => c.t0 + i * c.step), s = { t, step: c.step, cal: c.cal, ...Object.fromEntries(COLS.map((n) => [n, c[n]])) }, [from, to] = c.scan;
  // Farm days show 6:00 to 20:00 local clock time only. A fixed slot, not sunrise, so every day is equally wide. The clock changes with daylight saving time.
  const wall = new Intl.DateTimeFormat("en-US", { timeZone: c.tz ?? "UTC", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }), slot = (i) => { const [hr, m] = wall.format((c.t0 + i * c.step) * 1000).split(":"); return hr * 3600 + m * 60; }, view = t.map((_, i) => i).slice(from, to).filter((i) => !c.tz || (slot(i) >= 21600 && slot(i) < 72000));
  const f = (o) => new Intl.DateTimeFormat("en-US", { timeZone: c.tz ?? "UTC", ...o }), hm = f({ hour: "numeric", minute: "2-digit" }), md = f({ month: "short", day: "numeric" });
  const gone = (x) => { const q = Math.round(x - t[from]); return `${Math.floor(q / 60)}:${String(q % 60).padStart(2, "0")}`; }, clock = (x) => hm.format(x * 1000).replace(/\s/g, "\u00a0");
  const v = { c, s, E, view, from, to, slot, day: (x) => (c.tz ? md.format(x * 1000) : gone(x)), when: (x) => (c.tz ? `${md.format(x * 1000)}, ${clock(x)}` : `minute ${gone(x)}`), memo: new Map() };
  v.at = (x) => Math.max(0, Math.min(t.length - 1, Math.floor((x - c.t0) / c.step)));
  v.seen = (k) => { const d = v.memo.get(k) ?? E.detect.detect(upTo(s, k), E.spec); v.memo.delete(k); v.memo.set(k, d); if (v.memo.size > KEEP) v.memo.delete(v.memo.keys().next().value); return d; };
  v.state = fresh(); return v;
}
/** cur, far, mark are positions in `view`. far: furthest point reached before answering. alert: id of the chosen alert, null for the earliest. cut: first reading not revealed yet, null before the lock.
 *  final: the visitor asked for the label and everything after. seen: furthest reading shown in an earlier pass, so a second run is never called a first look. */
export const fresh = (seen = null) => ({ cur: 0, far: 0, done: false, mark: null, alert: null, plan: null, cut: null, final: false, seen });
export const span = (sec) => { const m = Math.round(sec / 60), hr = Math.floor(m / 60), d = Math.floor(hr / 24); return sec < 120 ? `${Math.round(sec)} seconds` : d ? `${d} day${d > 1 ? "s" : ""}${hr % 24 ? ` ${hr % 24} h` : ""}` : hr ? `${hr} h${m % 60 ? ` ${m % 60} min` : ""}` : `${m} minutes`; };
