// Commit a retest, then reveal it. The times are picked by lib/visibility.js from a copy in which this device's later readings are blank.
import { bench } from "../v5/methods.js";
import { controlSeries, fixedBand } from "../v4/study.js";
import { ordinary, upTo } from "./data.js";
/** The study's name for the retest that ships: a fixed band around the neighbors, their brightness, no trained model and no map. */
export const METHOD = "v6 no models";
const series = (inp) => fixedBand(controlSeries(inp), 0.02), num = (a) => a.map((x) => (x === null ? NaN : x)), DAY = 86400, WATCH = 7;

/** The alert, and the moment it seemed to clear: three readings in a row at 95% of the neighbours. No label is read. Same clock as science/v5_partial.py. */
export function alertOf(v) {
  if (v.alert !== undefined) return v.alert;
  const { s, from, to, c } = v, first = ordinary(upTo(s, to - 1)).find((k) => k >= from), a = first ?? v.seen(to - 1).alarms.map((x) => v.at(x.t)).find((k) => k >= from);
  if (!c.P || a === undefined) return (v.alert = null);
  let run = 0, now = null; for (let k = a + 1; k < s.t.length && now === null; k++) { run = s.y[k] !== null && s.ref[k] !== null && s.ref[k] > 0.05 && s.y[k] >= 0.95 * s.ref[k] ? run + 1 : 0; if (run === 3) now = k; }
  return (v.alert = { by: first === undefined ? "v6" : "ordinary alarm", from: Math.max(from, a - 2), alert: a, clear: now === null ? null : now + 1 });   // clear: first reading after the third normal one
}
/** Arrays for the retest engines. Target readings from index `hide` on are blank, or replaced by `swap(i)` in the scramble test. */
function inputs(v, hide, swap = () => NaN) {
  const { c, s } = v, { from, clear } = v.alert, a = Math.max(c.P_from, from - 12), b = Math.min(s.t.length, clear + (WATCH * DAY) / s.step + 24), cut = (x) => num(x.slice(a, b)), site = { ...c.where, tz: c.tz }, light = cut(s.light);
  return { a, inp: { t0: s.t[a], step: s.step, P: c.P.map((p) => num(p.slice(a - c.P_from, b - c.P_from))), y: cut(s.y).map((y, i) => (a + i >= hide ? swap(a + i) : y)), beam: light, beamLo: light, site, tz: c.tz, now: s.t[0] + clear * s.step, from: s.t[from] } };
}
/** Selector "v5" is v6's own pick with no map, and its printed reason does not mention one. */
export function commit(v, swap) {
  const { a, inp } = inputs(v, v.alert.clear, swap), { windows, abstain, plan, selector } = v.E.visibility.pickRetest(series(inp), null, null, { selector: "v5" });
  return { a, windows, abstain, plan, selector };
}
/** Read the hidden readings and walk the watch forward. Also two rules that need no model. */
export function reveal(v, p) {
  const { inp } = inputs(v, Infinity), r = v.E.recover.recover(series(inp), p, {}), b = bench(inp, v.E.model), run = (n, o) => { const x = b.run(n, o); return { action: x.action, at: x.t }; };
  return { ...r, simple: [["Accept it as soon as it looks normal", run("W0", { check: false })], ["Watch five days for any 10% loss", run("W5", { loss: true })]] };
}
/** The time up to which the visitor has revealed readings. -Infinity before the first reveal, Infinity after the last. */
export const reached = ({ state: st }) => (!st.plan || !st.shown ? -Infinity : st.shown >= st.plan.windows.length ? Infinity : st.plan.windows[st.shown - 1].end);
/** True while a retest could still be spoiled: the label's end must not be shown or exported yet. */
export function pending(v) { const A = alertOf(v), p = v.state.plan; return Boolean(A?.clear) && !(p && (p.abstain || reached(v) === Infinity || reveal(v, p).at <= reached(v))); }
export const SAYS = { clear: "Ready for a person to review", close: "Ready for a person to review", hold: "Keep open", wait: "Not settled", abstain: "Cannot judge" };

export function retestRecord(v) {
  const st = v.state, A = alertOf(v), iso = (t) => new Date(t * 1000).toISOString(); if (!A) return null;
  const at = (k) => iso(v.s.t[0] + k * v.s.step), base = { alert_by: A.by, alert_at: at(A.alert + 1), seemed_to_clear_at: A.clear === null ? null : at(A.clear) }; if (A.clear === null || !st.plan) return base;
  const p = st.plan, r = reveal(v, p), upto = reached(v), done = !pending(v);
  return { ...base, method: METHOD, locked: true, chosen_from: "neighbors, sun and estimated brightness only", windows: p.windows.map((w) => ({ from: iso(w.from), end: iso(w.end), why: w.why })), abstain: p.abstain, log: r.log.filter((x) => x.t <= upto || p.abstain).map((x) => ({ kind: x.kind, verdict: x.verdict ?? null, t: iso(x.t) })), decision: done ? { action: r.action, at: iso(r.at), reason: r.reason } : { action: "not revealed yet" }, simple_rules: done ? r.simple.map(([name, x]) => ({ name, action: x.action, at: iso(x.at) })) : null };
}
