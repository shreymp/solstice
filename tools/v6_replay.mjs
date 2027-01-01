// Rebuild an exported v6 record from its recording and compare every field. usage: node tools/v6_replay.mjs record.json [your.csv]
// The visitor's own answers are taken as given, but only if they could have happened: right types, inside the recording, in order, and at a step the page can reach.
// The digest finds accidental edits. It is not a signature: someone who rewrites a record can also rewrite its digest.
import { readFileSync } from "node:fs";
const file = (p) => readFileSync(new URL(`../app/${p}`, import.meta.url), "utf8"), web = globalThis.fetch;
globalThis.fetch = async (p, o) => (/^data\//.test(p) ? { ok: true, json: async () => JSON.parse(file(p)) } : web(p, o));
const { cases, fresh, make } = await import("../app/src/v6/data.js"), { engines } = await import("../app/src/v6/engines.js"), { buildV6, FORMAT, sha } = await import("../app/src/v6/record.js"), { alertOf, alerts, lock, next, restore, stateOf } = await import("../app/src/v6/plan.js"), { check, COLUMNS, daysOf, toRecording } = await import("../app/src/v6/upload.js"), { parse } = await import("../app/src/lib/csv.js");
const OLD = "cloudprobe-v6-record-1", int = Number.isInteger, fin = Number.isFinite, str = (x) => typeof x === "string" && x !== "", obj = (x) => x !== null && typeof x === "object" && !Array.isArray(x), json = JSON.stringify;
/** One line per rule that fails. rules: [field, passes, what is wanted]. */
const wrong = (at, rules) => rules.filter(([, fine]) => !fine).map(([k, , want]) => `${at}${k}: ${want}`);
const only = (x, keys) => json(Object.keys(x).sort()) === json([...keys].sort());

/** What is wrong with the shape of an upload block, before anything is computed from it. */
function badUpload(u) {
  if (!obj(u)) return ["upload: must be an object"];
  const s = u.settings, bad = wrong("upload.", [["name", str(u.name), "must be a file name"], ["sha256", /^[0-9a-f]{64}$/.test(u.sha256) && str(u.sha256), "must be 64 hex digits"], ["circuit", int(u.circuit) && u.circuit >= 0, "must be the index of a power column"], ["start", int(u.start), "must be a unix time in whole seconds"], ["settings", obj(s) && only(s, ["roles", "unit", "tz", "dates", "lat", "lon", "tilt", "azimuth", "capacity"]), "must hold roles, unit, tz, dates, lat, lon, tilt, azimuth and capacity, and nothing else"]]);
  return !obj(s) ? bad : [...bad, ...wrong("upload.settings.", [["roles", Array.isArray(s.roles) && s.roles.every((r) => str(r) && Object.hasOwn(COLUMNS, r)), `must be a list of ${Object.keys(COLUMNS).join(", ")}`], ["unit", ["kW", "W", "MW"].includes(s.unit), "must be kW, W or MW"], ["tz", str(s.tz), "must be a time zone name"], ["dates", [null, "mdy", "dmy"].includes(s.dates), "must be null, mdy or dmy"], ...["lat", "lon", "tilt", "azimuth"].map((k) => [k, fin(s[k]), "must be a number"]), ["capacity", obj(s.capacity) && Object.values(s.capacity).every((x) => fin(x) && x > 0), "must hold one positive number per circuit"]])];
}
/** The recording an upload block describes, or the reasons there is none. */
function fromCsv(u, csv) {
  const table = parse(csv), s = u.settings; if (s.roles.length !== table.header.length) return { bad: ["upload.settings.roles: must name one use for each column of the file"] };
  const { q, stops } = check(table, s); if (stops.length) return { bad: stops.map((t) => `upload.settings${/time zone/.test(t) ? ".tz" : /rated power/.test(t) ? ".capacity" : ""}: ${t}`) };
  const bad = wrong("upload.", [["settings.capacity", only(s.capacity, q.names), "must rate exactly the power columns"], ["circuit", u.circuit < q.names.length, "is past the last power column"], ["start", daysOf(q, s.tz).some((d) => d.t === u.start), "is not a day the page offers for this file"]]);
  return bad.length ? { bad } : { c: toRecording(q, s, u.circuit, u.start, u.name, u.sha256), bad };
}
/** Every cut the page can reach for one alert, in order. Leaves the last one on `v`. */
function walk(v, id) { v.state = { ...fresh(), done: true, alert: id }; if (alertOf(v)?.clear == null) return []; lock(v); const out = [v.state.cut]; for (;;) { next(v); if (v.state.cut === out.at(-1)) return out; out.push(v.state.cut); } }
/** What is wrong with the visitor's answers on this recording. Types first, then bounds, order and phase. */
function badVisitor(v, w) {
  if (!obj(w)) return ["visitor: must be an object"];
  const F = "furthest_reading_seen_first", { marked_reading: mark, [F]: far, alert, retest_locked: locked, cut_reading: cut, final_reveal: final } = w, keys = ["marked_reading", F, "alert", "retest_locked", "cut_reading", "final_reveal"], extra = Object.keys(w).filter((k) => !keys.includes(k)), last = v.view.at(-1);
  const types = wrong("visitor.", [["marked_reading", mark === null || int(mark), "must be null or a reading index"], [F, int(far), "must be a reading index"], ["alert", alert === null || str(alert), "must be null or the id of an alert"], ["retest_locked", typeof locked === "boolean", "must be true or false"], ["cut_reading", cut === null || int(cut), "must be null or a reading index"], ["final_reveal", typeof final === "boolean", "must be true or false"], ...extra.map((k) => [k, false, "is not part of this format"])]); if (types.length) return types;
  v.state = { ...fresh(), done: true, alert, final: true }; const chosen = alertOf(v), first = alerts(v), row = first.find((x) => x.id === alert), bad = wrong("visitor.", [
    ["marked_reading", mark === null || v.view.includes(mark), "is not a reading the scan shows"], ["marked_reading", mark === null || mark <= far, "is later than the furthest reading seen"], ["marked_reading", mark !== null || far >= last, "“nothing looks wrong” needs the whole scan to have been seen"],
    ["alert", alert === (chosen?.id ?? null), chosen ? "is not an alert of this recording" : "must be null, this recording has no alert"], ["alert", !row || row === first[0] || far >= row.alert, "had not been shown yet, so it could not be chosen"]]);
  if (!v.view.includes(far)) {   // Start over keeps what an earlier retest had shown. That can end in the evening or past the scan
    const ends = far >= v.from && far < v.s.t.length ? first.filter((x) => x.clear !== null).flatMap((x) => walk(v, x.id).map((k) => k - 1)).concat(v.s.t.length - 1) : []; if (!ends.includes(far)) bad.push(`visitor.${F}: is not a reading the scan shows, and no earlier retest on this recording stopped there`);
  }
  if (bad.length) return bad;
  if (!locked) return wrong("visitor.", [["cut_reading", cut === null, "must be null before the retest is locked"], ["final_reveal", !final, "needs a locked retest"]]);
  if (chosen?.clear == null) return ["visitor.retest_locked: needs an alert that seemed to clear"];
  const cuts = walk(v, alert); if (!cuts.includes(cut)) return ["visitor.cut_reading: must be the clearing, the end of a retest or a day known by then, or the moment the watch decided"];
  return final && (cut !== cuts.at(-1) || stateOf(v, cut).phase !== "decided") ? ["visitor.final_reveal: comes only after the watch has decided"] : [];
}

/** The archived code took any answers as given. These are the ones a format 1 page could not have produced. */
function badOld({ visitor: w, retest: r }) {
  if (!obj(w)) return ["visitor: must be an object"]; const { marked_reading: mark, furthest_reading_seen_first: far, retest_locked: locked, windows_revealed: n } = w, has = r?.windows?.length ?? 0;
  return wrong("visitor.", [["furthest_reading_seen_first", int(far), "must be a reading index"], ["marked_reading", mark === null || (int(mark) && mark <= far), "must be null or a reading already seen"], ["windows_revealed", int(n) && n >= 0 && n <= (locked ? has : 0), `must be 0 to ${locked ? has : 0}, the retests this record holds`]]);
}
/** Names used twice in one object. JSON.parse keeps the last one, so the text could say something the check never sees. */
export function repeated(text) {
  const open = [], out = []; for (const [, name, brace] of text.matchAll(/("(?:[^"\\]|\\.)*")(?=\s*:)|"(?:[^"\\]|\\.)*"|([{}])/g)) { if (brace === "{") open.push(new Set()); else if (brace) open.pop(); else if (name) { const k = JSON.parse(name); if (open.at(-1)?.has(k)) out.push(k); open.at(-1)?.add(k); } } return out;
}
let archive = null;
/** Format 1 goes to the code that wrote it. That file sets its own fetch and has its own command line, so both are put aside while it loads. */
async function replay1(rec, csv) {
  const mine = globalThis.fetch, argv = process.argv[1]; try { process.argv[1] = ""; archive ??= await import("../archive/v6.0/tools/v6_replay.mjs").then((m) => ({ replay6: m.replay6, fetch: globalThis.fetch })); process.argv[1] = argv; globalThis.fetch = archive.fetch; return [...(await archive.replay6(rec, csv)), ...badOld(rec)]; } finally { process.argv[1] = argv; globalThis.fetch = mine; }
}
/** Names of the fields that differ, with the reason where a value could not be right. Empty means reproduced. Never throws on a broken record. */
export async function replay6(rec, csv = null, E = null) {
  if (!obj(rec) || ![FORMAT, OLD].includes(rec.format)) return ["format"]; csv &&= csv.replace(/^\uFEFF/, "");   // a browser drops the byte order mark before it hashes the text
  try { return await (rec.format === OLD ? replay1(rec, csv) : replay2(rec, csv, E)); } catch (e) { return [`record: could not be rebuilt (${e.message})`]; }
}
async function replay2(rec, csv, E) {
  const { digest, ...body } = rec, bad = digest === (await sha(body)) ? [] : ["digest"]; let c;
  if ((rec.upload ?? null) !== null || rec.case_key === "yours") {
    const shape = badUpload(rec.upload); if (shape.length) return [...bad, ...shape]; if (csv === null) return [...bad, "upload (give the CSV as the second argument)"]; if ((await sha(csv)) !== rec.upload.sha256) return [...bad, "upload.sha256"];
    const made = fromCsv(rec.upload, csv); if (made.bad.length) return [...bad, ...made.bad]; c = made.c;
  } else { if (!(await cases()).some((x) => x.key === rec.case_key)) return [...bad, "case_key"]; c = JSON.parse(file(`data/v6_1/cases/${rec.case_key}.json`)); }
  const v = make(c, E ?? (await engines())), who = badVisitor(v, rec.visitor); if (who.length) return [...bad, ...who]; if (!restore(v, rec.visitor)) return [...bad, "visitor: these answers cannot have happened on this recording"];
  const now = JSON.parse(json(await buildV6(v))), flat = (o, at = "engines") => (obj(o) ? Object.entries(o).flatMap(([k, x]) => flat(x, `${at}.${k}`)) : [[at, o]]), was = new Map(flat(rec.engines)), have = new Map(flat(now.engines));
  const versions = [...new Set([...was.keys(), ...have.keys()])].filter((k) => json(was.get(k)) !== json(have.get(k))).map((k) => `${k}: the record used ${was.get(k) ?? "none"}, this copy has ${have.get(k) ?? "none"}`);
  return [...bad, ...versions, ...Object.keys({ ...body, ...now }).filter((k) => k !== "digest" && !(k === "engines" && versions.length) && json(rec[k]) !== json(now[k]))];
}
if (process.argv[1]?.endsWith("v6_replay.mjs")) {
  const [, , path, table] = process.argv, stop = (t) => { console.error(t); process.exit(2); }, read = (p) => { try { return readFileSync(p, "utf8"); } catch (e) { return stop(`${p} could not be opened (${e.code}).`); } };
  if (!path) stop("usage: node tools/v6_replay.mjs record.json [your.csv]"); let rec; const raw = read(path); try { rec = JSON.parse(raw); } catch { stop(`${path} is not a JSON file.`); }
  const twice = repeated(raw); if (twice.length) stop(`${path} names a field twice: ${twice.join(", ")}. It could show one thing and mean another, so it was not checked.`);
  const bad = await replay6(rec, table ? read(table) : null), old = rec?.format === OLD ? "\nThis is a format 1 record, rebuilt with the archived v6.0 code. Only the bounds of the visitor's answers were checked, not their order." : "";
  console.log(bad.length ? `NOT reproduced. Different: ${bad.join("; ")}` : `Reproduced: recording ${rec.case_key}, v6 alarm ${rec.detector.alarm_at ?? "none"}.${old}\nTaken as given: the visitor's own answers. The digest finds accidental edits. It is not a signature, so it does not show who made this record.`); process.exit(bad.length ? 1 : 0);
}
