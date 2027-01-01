// The retest on one recording: which alert, what may be shown now, the lock, the watch and the last reveal. lib/recover.js decides. Nothing here does.
import { bench } from "../v5/methods.js";
import { controlSeries, fixedBand } from "../v4/study.js";
import { fresh, ordinary, upTo } from "./data.js";
/** The study's name for the retest that ships: a fixed band around the neighbors, their brightness, no trained model and no map. */
export const METHOD = "v6 no models";
const num = (a) => a.map((x) => (x === null ? NaN : x)), DAY = 86400, WATCH = 7, series = (inp) => fixedBand(controlSeries(inp), 0.02);
const time = (v, k) => v.s.t[0] + k * v.s.step, iso = (t) => new Date(t * 1000).toISOString();

/** Every alert in the scan, in the order they were decided, and when each seemed to clear: three readings in a row at 95% of the neighbours, as in science/v5_partial.py. No label is read. */
function all(v) {
  if (v.alerts) return v.alerts;
  const { s, from, to, c } = v; if (!c.P) return (v.alerts = []);
  const clear = (a) => { let run = 0; for (let k = a + 1; k < s.t.length; k++) { run = s.y[k] !== null && s.ref[k] !== null && s.ref[k] > 0.05 && s.y[k] >= 0.95 * s.ref[k] ? run + 1 : 0; if (run === 3) return k + 1; } return null; };   // first reading after the third normal one
  const rows = (id, by, a) => a.filter((k) => k >= from).map((k) => ({ id: `${id}:${k}`, by, from: Math.max(from, k - 2), alert: k, clear: clear(k) }));
  return (v.alerts = [...rows("ordinary", "ordinary alarm", ordinary(upTo(s, to - 1))), ...rows("v6", "v6", v.seen(to - 1).alarms.map((x) => v.at(x.t)))].sort((a, b) => a.alert - b.alert));
}
/** The chosen alert. The earliest one unless the visitor picked another. */
export const alertOf = (v) => all(v).find((x) => x.id === v.state.alert) ?? all(v)[0] ?? null;
/** True until the last reveal: the label, the comparators' later answers and every later reading stay closed. */
export const pending = (v) => { const A = alertOf(v); return Boolean(A) && A.clear !== null && !v.state.final; };
/** Furthest reading of this device shown before the retest was locked, earlier passes included. */
export const ahead = ({ state: st, view, from }) => Math.max(view[st.far] ?? from, st.seen ?? 0);
/** First reading that may not be shown, exported or read by anything, target or neighbours. */
export const limit = (v) => (!v.state.done ? ahead(v) + 1 : pending(v) ? Math.max(alertOf(v).clear, v.state.cut ?? 0) : v.s.t.length);
/** Alerts already decided at the limit. A later one would say that the loss came back. */
export const alerts = (v) => all(v).filter((x) => x.alert < limit(v));
export const mode = (v) => { const A = alertOf(v); return A && A.clear !== null && ahead(v) >= A.clear ? "retrospective" : "in_order"; };
const shown = (v) => Math.max(ahead(v), limit(v) - 1);

/** The label as far as it may be read now. While a retest is open, nothing about its end, and nothing that starts later. */
export function labelOf(v) {
  const L = v.c.label, shut = "Hidden until the retest is finished"; if (!pending(v) || L.evidence === "none") return L;
  if (L.start === null || L.start >= time(v, limit(v))) return { type: null, evidence: "unknown", start: null, end: null, onset: "None", title: "Nothing is labelled up to this point", note: shut, uncertainty: shut, wait: shut };
  return { type: L.type, evidence: L.evidence, start: L.start, onset: L.onset, title: L.title, note: shut, uncertainty: L.uncertainty, wait: shut };
}
/** Arrays for the retest engines. edit(value, reading) replaces readings in the scramble test. */
function inputs(v, edit = (x) => x) {
  const { c, s } = v, { from, clear } = alertOf(v), a = Math.max(c.P_from, from - 12), b = Math.min(s.t.length, clear + (WATCH * DAY) / s.step + 24), cut = (x, o = 0) => num(x.slice(a - o, b - o)).map((y, i) => edit(y, a + i)), light = cut(s.light);
  return { a, c0: clear - a, inp: { t0: s.t[a], step: s.step, P: c.P.map((p) => cut(p, c.P_from)), y: cut(s.y), beam: light, beamLo: light, site: { ...c.where, tz: c.tz }, tz: c.tz, now: time(v, clear), from: s.t[from] } };
}
/** Selector "v5" is v6's own pick with no map, and its printed reason does not mention one. */
export function commit(v, edit) { const { a, inp } = inputs(v, edit), S = series(inp); return { ...v.E.recover.commitRetest(S, null, { selector: "v5" }), a, series: S }; }
/** What is known at reading `cut`. The page, the print, the record and the replay all come from here. */
export function stateOf(v, cut = v.state.cut, p = v.state.plan) { const r = v.E.recover.stateAt(p.series, p, cut - p.a); return { ...r, index: r.index + p.a, windows: r.windows.map((w) => ({ ...w, index: w.index + p.a })) }; }

export function lock(v) { const st = v.state; st.plan = commit(v); st.cut = alertOf(v).clear; st.final = false; }
/** Let time pass until something happens: a retest ends, the watch decides, or a day goes by. */
export function next(v) {
  const st = v.state, p = st.plan, end = v.E.recover.stateAt(p.series, p), c = st.cut - p.a;
  if (stateOf(v).phase === "watching") st.cut = p.a + Math.min(end.index, end.windows.find((w) => w.index > c)?.index ?? Infinity, c + DAY / v.s.step);
}
/** The last reveal: label, comparators and every later reading. Only after the watch has decided. */
export const finish = (v) => { if (v.state.plan && stateOf(v).phase === "decided") v.state.final = true; return v.state.final; };
/** Start the retest over, or on another alert that is already disclosed. What was shown stays on the record. */
export function again(v, id = v.state.alert) { if (id !== null && !alerts(v).some((x) => x.id === id)) return; Object.assign(v.state, { seen: shown(v), alert: id, plan: null, cut: null, final: false }); }
/** Forget the answer, not what was seen. */
export const restart = (v) => { v.state = fresh(shown(v)); };
/** Everything up to the end, for the demo and the checks. */
export function runAll(v) { if (!pending(v)) return; lock(v); while (stateOf(v).phase === "watching") next(v); finish(v); }

/** Two simple rules and the simplest one, each as it stood at the cut. A rule that decides later says so only after the last reveal. */
export function simple(v) {
  const { inp, c0 } = inputs(v), N = inp.y.length, n = v.state.final ? N : Math.min(N, v.state.cut - v.state.plan.a), H = c0 + (WATCH * DAY) / v.s.step, cut = (x) => x.slice(0, n), light = cut(inp.beam), at = (i) => inp.t0 + i * inp.step;
  const b = n > c0 ? bench({ ...inp, P: inp.P.map(cut), y: cut(inp.y), beam: light, beamLo: light }, null) : null;
  const run = (id, o) => { const x = b?.run(id, o); return !x || (x.action === "wait" && n < H) ? (n < N ? { action: "open", at: null } : { action: "incomplete", at: at(N) }) : { action: x.action === "close" ? "clear" : x.action, at: x.t }; };
  return [{ id: "accept at clearance", name: "Accept at the clearing", action: "clear", at: at(c0) }, { id: "W0", name: "W0: accept after 30 minutes of return and three more normal readings", ...run("W0") }, { id: "W5|loss", name: "W5: watch five days for any 10% loss", ...run("W5", { loss: true }) }];
}
export const SAYS = { clear: "Ready for a person to review", hold: "Keep open", wait: "Not settled", abstain: "Cannot judge", incomplete: "The readings end too soon", open: "Not decided by then" };

/** The retest part of a record, at the cut. */
export function retestRecord(v) {
  const st = v.state, A = alertOf(v), at = (k) => iso(time(v, k)); if (!A) return null;
  const row = (x) => ({ id: x.id, by: x.by, alarm_at: at(x.alert + 1) }), base = { alert: row(A), alerts_known: alerts(v).map(row), seemed_to_clear_at: A.clear === null ? null : at(A.clear) }; if (A.clear === null || !st.plan) return { ...base, locked: false };
  const r = stateOf(v), decided = r.phase === "decided";
  return { ...base, locked: true, method: METHOD, kind: r.kind, chosen_from: "readings before the clearing, then neighbors, sun and estimated brightness as they arrive", read_up_to: iso(r.through), phase: r.phase, windows: r.windows.map((w) => ({ from: iso(w.from), end: iso(w.end), why: w.why })), log: r.log.map((x) => ({ ...x, t: iso(x.t), ...(x.from && { from: iso(x.from) }) })),
    decision: { action: r.action, code: r.code, at: decided ? iso(r.at) : null, reason: r.reason }, simple_rules: simple(v).map(({ id, name, action, at: t }) => ({ id, name, action: action === "open" ? "not decided by then" : action, at: t === null ? null : iso(t) })) };
}
/** What a record says the visitor did. All reading indexes. */
export const visitorOf = (v) => { const st = v.state; return { marked_reading: st.mark === null ? null : v.view[st.mark], furthest_reading_seen_first: ahead(v), alert: alertOf(v)?.id ?? null, retest_locked: Boolean(st.plan), cut_reading: st.cut, final_reveal: st.final }; };
/** Put a visitor's answers from a record back. False when they cannot have happened on this recording. */
export function restore(v, w = {}) {
  const n = v.s.t.length, far = v.view.findLastIndex((k) => k <= w.furthest_reading_seen_first), mark = w.marked_reading === null ? null : v.view.indexOf(w.marked_reading), st = (v.state = { ...fresh(w.furthest_reading_seen_first), done: true, far, mark, alert: w.alert ?? null });
  if (!Number.isInteger(w.furthest_reading_seen_first) || w.furthest_reading_seen_first >= n || far < 0 || (mark !== null && (mark < 0 || mark > far)) || (alertOf(v)?.id ?? null) !== w.alert) return false;
  if (!w.retest_locked) return w.retest_locked === false && w.cut_reading === null && w.final_reveal === false;
  if (alertOf(v)?.clear == null || !Number.isInteger(w.cut_reading) || w.cut_reading < alertOf(v).clear || w.cut_reading > n) return false;
  lock(v); st.cut = w.cut_reading; const r = stateOf(v); if (r.phase === "decided" && r.index !== st.cut) return false; if (w.final_reveal) return finish(v); return w.final_reveal === false;
}
