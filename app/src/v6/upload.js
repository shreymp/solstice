// An operator's CSV as a v6 recording. Same reader as the earlier page (lib/csv.js), but the brightness scale uses past days only. Pure, so tools/v6_replay.mjs can rebuild it.
import { guessRole, parse, tidy, wallToUnix } from "../lib/csv.js";
import { median, peersOf, quantile } from "../lib/expected.js";
import { clearPoa, position } from "../lib/solar.js";
const S = 300, SCAN = 7, AFTER = 14, fin = Number.isFinite, blank = (a) => a.map((x) => (fin(x) ? Math.round(x * 1e5) / 1e5 : null));   // AFTER: seven days to clear, then seven to watch
const dates = (tz) => { const f = new Intl.DateTimeFormat("en-CA", { timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit" }); return (t) => f.format(t * 1000); };
/** First moment of a local day, `more` days after `name` (2022-06-25). Some zones skip midnight when the clocks change. */
const midnight = (name, more, tz) => { const [y, m, d] = name.split("-").map(Number), want = new Date(Date.UTC(y, m - 1, d + more)).toISOString().slice(0, 10), t = wallToUnix(y, m, d + more, 0, 0, 0, tz); return dates(tz)(t) === want ? t : wallToUnix(y, m, d + more, 1, 0, 0, tz); };

/** What each column could be. v6 reads time and power. Light only feeds one warning about curtailment. */
export const COLUMNS = { time: "Time", power: "Circuit power", global: "Total light", skip: "Not used" };
export const rolesOf = (header) => header.map(guessRole).map((r) => (r in COLUMNS ? r : "skip"));
/** "37.2" for every circuit, or exactly one number each. Any other count rates nobody, so check() stops. */
export function ratings(text, names) { const r = String(text).split(/[,;\s]+/).filter(Boolean).map((x) => (fin(+x) ? +x : NaN)), use = r.length === 1 || r.length === names.length; return Object.fromEntries(names.map((x, i) => [x, use ? r[r.length === 1 ? 0 : i] : NaN])); }

/** table: CSV text, or what parse() made of it. set: { roles[], unit, tz, dates, lat, lon, tilt, azimuth, capacity{} } -> { q, stops[], notes[] } */
export function check(table, set) {
  if (typeof table === "string") table = parse(table);
  if (set.tz) try { dates(set.tz); } catch { return { q: { names: table.header.filter((_, i) => set.roles[i] === "power") }, stops: [`“${set.tz}” is not a time zone this browser knows. Use a name like America/Chicago.`], notes: [] }; }
  const q = tidy(table, set), stops = q.flags.filter((f) => f.level === "stop").map((f) => f.text), notes = q.flags.filter((f) => f.level === "warn" || f.level === "note").map((f) => f.text);
  if (!stops.length && q.step === 900) stops.push("Readings come every 15 minutes. The v6 scan needs one-minute or five-minute readings.");
  if (!stops.length) {   // tidy() puts stamps between minutes on the nearest minute: say so
    const tc = set.roles.indexOf("time"), w = Math.PI / 30, sec = table.rows.slice(0, 500).map((r) => w * +((r[tc] ?? "").match(/:\d\d:(\d\d)/)?.[1] ?? 0)), sum = (f) => sec.reduce((a, x) => a + f(x), 0), off = Math.abs(Math.round(Math.atan2(sum(Math.sin), sum(Math.cos)) / w));
    if (off > 10) notes.push(`Times are stamped ${off} seconds off the minute. Every reading was put on the nearest whole minute, so times here can be off by that much.`);
  }
  if (!stops.length) {   // a logger's error code, such as 65535, is not power
    let odd = 0; q.N = q.N.map((a) => a.map((x) => (x > 1.5 ? (odd++, NaN) : x))); if (odd) notes.push(`${odd} readings are over 1.5 times the rated power. No circuit makes that, so they were left blank.`);
  }
  return { q, stops, notes };
}
/** Local days a visitor could look at, as { t, name }: the file holds the day's start and at least one reading between 6:00 and 20:00, the hours the scan shows. */
export function daysOf(q, tz) {
  const name = dates(tz), need = S / q.step; let day = null, last = "";
  const all = []; q.t.forEach((t, i) => { const d = name(t); if (d !== last) { last = d; const [y, m, a] = d.split("-").map(Number); all.push((day = { t: midnight(d, 0, tz), name: d, a: wallToUnix(y, m, a, 6, 0, 0, tz), b: wallToUnix(y, m, a, 20, 0, 0, tz), n: 0 })); } if (t >= day.a && t < day.b && q.N.some((c) => fin(c[i]))) day.n++; });
  return all.filter((d) => d.t > q.t[0] - S && d.n >= need).map(({ t, name }) => ({ t, name }));
}
/** circuit: index of the power column. start: unix time of the first day shown. Seven days are scanned. Earlier rows warm the engine. Later rows are there for the retest and are never part of the scan. */
export function toRecording(q, set, circuit, start, name, sha) {
  // A five-minute file keeps its own stamps. One-minute readings are averaged on the five-minute marks. Neither is moved in time.
  const f = S / q.step, t0 = f === 1 ? q.t[0] : Math.ceil(q.t[0] / S) * S, sh = (t0 - q.t[0]) / q.step, first = dates(set.tz)(start), stop = midnight(first, SCAN, set.tz), wanted = midnight(first, SCAN + AFTER, set.tz);
  const upTo = (t) => Math.min(Math.floor((q.t.length - sh) / f), Math.ceil((t - t0) / S)), n = upTo(wanted), scan = [Math.max(0, Math.ceil((start - t0) / S)), upTo(stop)];
  const five = (a) => Array.from({ length: n }, (_, i) => { const w = a.slice(sh + i * f, sh + (i + 1) * f).filter(fin); return w.length >= Math.ceil(f * 0.8) ? w.reduce((p, x) => p + x, 0) / w.length : NaN; });
  const peers = peersOf(circuit, q.names.length), P = peers.map((p) => five(q.N[p])), rows = Array.from({ length: n }, (_, i) => P.map((p) => p[i]).filter(fin).sort((x, y) => x - y));
  const ref = rows.map((r) => (r.length >= 3 ? median(r) : NaN)), spread = rows.map((r) => (r.length >= 3 ? quantile(r, 0.75) - quantile(r, 0.25) : NaN));
  // Brightness: neighbours over clear sky, scaled by the 95th percentile of the 60 days before. No scale until 500 readings exist. Matches common.causal_brightness.
  const sun = Array.from({ length: n }, (_, i) => position(t0 + i * S + S / 2, set.lat, set.lon)), raw = ref.map((r, i) => (r * 1000) / Math.max(20, clearPoa(sun[i].el, sun[i].az, set.tilt, set.azimuth))), light = new Array(n).fill(NaN), marks = [];
  const day = dates(set.tz); let was = ""; for (let i = 0; i < n; i++) { const d = day(t0 + i * S); if (d !== was) marks.push(i); was = d; }
  marks.forEach((a, j) => { const past = []; for (let i = marks[Math.max(0, j - 60)]; i < a; i++) if (sun[i].el > 20 && fin(raw[i])) past.push(raw[i]); if (past.length < 500) return; const top = quantile(past.sort((x, y) => x - y), 0.95); for (let i = a; i < (marks[j + 1] ?? n); i++) light[i] = fin(raw[i]) ? Math.max(0, Math.min(1, raw[i] / top)) : NaN; });
  return { key: "yours", unit: q.names[circuit], t0, n, scan, follow: { ends: t0 + n * S, wanted }, pair: "yours", site: "your site", noun: "circuit", tz: set.tz, step: S, source: name, licence: "Yours", url: null, resolution: `${q.step / 60}-minute readings${f > 1 ? ", averaged to 5" : ""}`, light_kind: "Brightness estimate, 0 to 1",
    method: `Against the median of ${peers.map((p) => q.names[p]).join(", ")}. Brightness is estimated from the neighbors, scaled by the days before.`, exclusions: ["Blank readings stay blank."], y: blank(five(q.N[circuit])), ref: blank(ref), spread: blank(spread), light: blank(light), el: blank(sun.map((x) => x.el)), v: null, i: null, v_ref: null, i_ref: null, P: P.map(blank), P_from: 0, where: { lat: set.lat, lon: set.lon },
    label: { type: null, evidence: "none", start: null, end: null, restored: null, onset: "None", title: "Your file has no label", note: "Nobody has said whether this circuit was healthy.", uncertainty: "The detector was built on other sites. It has not been tested on yours.", wait: "Unknown" }, upload: { name, sha256: sha, settings: set, circuit, start } };
}
