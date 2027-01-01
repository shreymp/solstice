// An operator's CSV as a v6 recording. Same reader as the earlier page (lib/csv.js), but the brightness scale uses past days only. Pure, so tools/v6_replay.mjs can rebuild it.
import { parse, tidy, wallToUnix } from "../lib/csv.js";
import { median, peersOf, quantile } from "../lib/expected.js";
import { clearPoa } from "../lib/solar.js";
const fin = Number.isFinite, blank = (a) => a.map((x) => (fin(x) ? Math.round(x * 1e5) / 1e5 : null));

/** set: { roles[], unit, tz, dates, lat, lon, tilt, azimuth, capacity{} } -> { q, stops[], notes[] } */
export function check(text, set) {
  const q = tidy(parse(text), set), stops = q.flags.filter((f) => f.level === "stop").map((f) => f.text), notes = q.flags.filter((f) => f.level === "warn" || f.level === "note").map((f) => f.text);
  if (!stops.length && q.step === 900) stops.push("Readings come every 15 minutes. The v6 scan needs one-minute or five-minute readings.");
  return { q, stops, notes };
}
/** First local midnights in the file, as { t, name }. */
export function daysOf(q, tz) {
  const f = new Intl.DateTimeFormat("en-CA", { timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit" }), out = [];
  for (const name of new Set(q.t.map((t) => f.format(t * 1000)))) { const t = wallToUnix(...name.split("-").map(Number), 0, 0, 0, tz); if (t >= q.t[0] && t < q.t.at(-1)) out.push({ t, name }); } return out;
}
/** circuit: index of the power column. start: unix time of the first day shown. Seven days are shown, all earlier rows only warm the engine. */
export function toRecording(q, set, circuit, start, name, sha) {
  const S = 300, f = S / q.step, t0 = Math.ceil(q.t[0] / S) * S, sh = Math.round((t0 - q.t[0]) / q.step), end = Math.min(q.t.at(-1) + q.step, start + 7 * 86400), n = Math.floor((end - t0) / S);
  const five = (a) => Array.from({ length: n }, (_, i) => { const w = a.slice(sh + i * f, sh + (i + 1) * f).filter(fin); return w.length >= Math.ceil(f * 0.8) ? w.reduce((p, x) => p + x, 0) / w.length : NaN; });
  const peers = peersOf(circuit, q.names.length), P = peers.map((p) => five(q.N[p])), rows = Array.from({ length: n }, (_, i) => P.map((p) => p[i]).filter(fin).sort((x, y) => x - y));
  const ref = rows.map((r) => (r.length >= 3 ? median(r) : NaN)), spread = rows.map((r) => (r.length >= 3 ? quantile(r, 0.75) - quantile(r, 0.25) : NaN));
  // Brightness: neighbours over clear sky, scaled by the 95th percentile of the 60 days before. No scale until 500 readings exist. Matches common.causal_brightness.
  const sun = Array.from({ length: n }, (_, i) => q.sun[sh + i * f]), raw = ref.map((r, i) => (r * 1000) / Math.max(20, clearPoa(sun[i].el, sun[i].az, set.tilt, set.azimuth))), light = new Array(n).fill(NaN), marks = [];
  const day = new Intl.DateTimeFormat("en-CA", { timeZone: set.tz }); let was = ""; for (let i = 0; i < n; i++) { const d = day.format((t0 + i * S) * 1000); if (d !== was) marks.push(i); was = d; }
  marks.forEach((a, j) => { const past = []; for (let i = marks[Math.max(0, j - 60)]; i < a; i++) if (sun[i].el > 20 && fin(raw[i])) past.push(raw[i]); if (past.length < 500) return; const top = quantile(past.sort((x, y) => x - y), 0.95); for (let i = a; i < (marks[j + 1] ?? n); i++) light[i] = fin(raw[i]) ? Math.max(0, Math.min(1, raw[i] / top)) : NaN; });
  return { key: "yours", unit: q.names[circuit], t0, n, scan: [Math.max(0, Math.round((start - t0) / S)), n], pair: "yours", site: "your site", noun: "circuit", tz: set.tz, step: S, source: name, licence: "Yours", url: null, resolution: `${q.step / 60}-minute readings${f > 1 ? ", averaged to 5" : ""}`, light_kind: "Brightness estimate, 0 to 1",
    method: `Against the median of ${peers.map((p) => q.names[p]).join(", ")}. Brightness is estimated from the neighbors, scaled by the days before.`, exclusions: ["Blank readings stay blank."], y: blank(five(q.N[circuit])), ref: blank(ref), spread: blank(spread), light: blank(light), el: blank(sun.map((x) => x.el)), v: null, i: null, v_ref: null, i_ref: null, P: P.map(blank), P_from: 0, where: { lat: set.lat, lon: set.lon },
    label: { type: null, evidence: "none", start: null, end: null, restored: null, onset: "None", title: "Your file has no label", note: "Nobody has said whether this circuit was healthy.", uncertainty: "The detector was built on other sites. It has not been tested on yours.", wait: "Unknown" }, upload: { name, sha256: sha, settings: set, circuit, start } };
}
