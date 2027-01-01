// v6 recovery watch, one state machine. Page, print, export, replay and study all ask stateAt(). EXPERIMENTAL. docs/V6_1_CONTRACT.md
// It is v5's dated walk with v6 windows, a loss check that never sleeps, and an honest "cannot judge".
// At a cut it holds a copy of the series that ends there, so it cannot read later. "clear" means a person may review closing. It never says a repair happened.
import { facts, HORIZON, lossSeen, REASONS, retests, RULES, watch } from "../../v5/engine.js";
import { dark, partial, pickRetest, SUN, toSeries } from "./visibility.js";

export const VERSION = "v6-recover-3", STOP_DAYS = 5, STOP_READS = 6;      // a stop watch lasts five days and needs half an hour of strong light read on each of five days
const ACTION = { close: "clear", hold: "hold", wait: "wait" }, MAX_DARK = 0.2, ZEROS = 3, ZERO_REF = 0.1, DAY = 288, ok = Number.isFinite;
const SAY = { ...REASONS, met: ["Ready for a person to review", REASONS.met[1]],
  zeros: ["It kept dropping to zero", "After the alert seemed to clear, output was near zero for 15 minutes in all while the neighbours made at least 10%. Good readings in between do not cancel it."],
  no_evidence: ["Cannot judge", "From this alert to the clearing, the retest did not find a partial loss it could measure, or 15 minutes of a full stop while the neighbours made at least 30%. So it has nothing to look for later. The alert itself may rest on earlier readings or dimmer light."],
  common_cause: ["Cannot judge", "The neighbours were dark or missing for more than a fifth of the time the sun was up. A shared outage or a logger gap looks the same from here"],
  incomplete: ["The readings end too soon", "They stop before the watch could finish. Nothing was decided."],
  coverage: ["Too little strong light was read", "A full stop can come back in strong light. Fewer than five days of it were read, so quiet days prove nothing."] };
/** Decision index at which the alert seemed to clear. It can be one past the last reading. */
const first = (s) => Math.max(0, Math.ceil((s.now - s.t[0]) / s.step));
/** The series as it stood when `n` readings were in. */
const until = (s, n) => { const N = s.t.length; return Object.fromEntries(Object.entries(s).map(([k, x]) => [k, typeof x === "object" && x?.length === N ? x.slice(0, n) : x])); };

/** What kind of case is this? From readings before the clearing only. opts: selector, lossWatch, passes and shares exist for the study; site, tz, now, from for a plain stream. */
export function commitRetest(series, table = null, opts = {}) {
  const s = until(toSeries(series, opts), first(toSeries(series, opts))), ev = partial(s), f0 = s.t.findIndex((t) => t >= s.from), stopped = f0 >= 0 && facts(s).stop.slice(f0).some(Boolean);
  const kind = ev.length ? "retest" : stopped ? "stop_watch" : "cannot_judge"; return { kind, reason: kind === "cannot_judge" ? "no_evidence" : null, ev, table, opts };
}
/** First decision index with strong light read on five days. Infinity until then. No strong light at all is not coverage. */
function covered(s, c0) {
  const read = new Map(); let days = 0;
  for (let i = c0; i < s.t.length; i++) if (s.el[i] > 5 && s.m[i] >= RULES.stopPeer && ok(s.y[i])) { const n = (read.get(s.day[i]) ?? 0) + 1; read.set(s.day[i], n); if (n === STOP_READS && ++days === STOP_DAYS) return i + 1; }
  return Infinity;
}
/** First decision index at which three readings since the clearing were near zero, in a row or not, while the neighbours worked. The limit is the detector's own 10%. */
function zeros(s, c0) { let k = 0; for (let i = c0; i < s.t.length; i++) if (ok(s.y[i]) && s.y[i] < RULES.stopLevel && s.m[i] >= ZERO_REF && ++k === ZEROS) return i + 1; return Infinity; }
/** The state once the readings before index `cut` are in. Nothing at or after it is read, target or neighbours. */
export function stateAt(series, plan, cut = Infinity) {
  const all = toSeries(series, plan.opts), n = all.t.length, c0 = first(all), to = Math.max(Math.min(cut, n, c0 + HORIZON), Math.min(c0, n)), at = (i) => all.t[0] + i * all.step; let windows = [], log = c0 <= n ? [{ t: at(c0), kind: "seemed_to_clear" }] : [];
  const say = (phase, action, code, index) => ({ kind: plan.kind, phase, action, code, at: at(index), index, reason: code ? `${SAY[code][0]}. ${SAY[code][1]}` : null, windows, log: phase === "decided" ? [...log, { t: at(index), kind: "decision", action, code }] : log, through: at(to) });
  if (plan.kind === "cannot_judge") return say("decided", "abstain", plan.reason, c0);
  if (to <= c0) return n <= c0 ? say("decided", "incomplete", "incomplete", n) : say("watching", "wait", null, c0);
  const s = until(all, to), o = plan.opts, F = facts(s), loss = o.lossWatch === false ? null : lossSeen({ ...s, lo: s.lo.map(() => Infinity) }), full = covered(s, c0); let ask = { wait: Math.max(STOP_DAYS, (full - c0) / DAY) };
  if (plan.kind === "retest") { const p = pickRetest(s, plan.ev, plan.table, { ...o, ...(o.shares && { shares: o.shares.slice(0, to) }) }); windows = p.windows.map((w, k) => ({ ...w, index: p.plan.windows[k] + 1 })); ask = { rt: retests(s, p.plan, o.passes ?? 2) }; }
  const r = watch(s, F, ask, { loss, trace: true }); log = [...log, ...r.ledger.slice(1, -1)].sort((x, y) => x.t - y.t); let up = 0, out = 0;
  const z = zeros(s, c0); if (z < r.index || (z === r.index && r.action !== "hold")) { log = log.filter((x) => x.t <= at(z)); windows = windows.filter((w) => w.index <= z); return say("decided", "hold", "zeros", z); }
  if (r.action === "hold") return say("decided", "hold", r.code, r.index);
  if (r.action === "wait" && to < c0 + HORIZON) return to < n ? say("watching", "wait", null, to) : say("decided", "incomplete", "incomplete", n);
  dark(s).forEach((x, i) => { if (i >= F.f0 && i < r.index && s.el[i] > SUN) { up++; out += x; } });
  if (out > MAX_DARK * up) return say("decided", "abstain", "common_cause", r.index);
  return say("decided", ACTION[r.action], r.action === "wait" && plan.kind === "stop_watch" && !ok(full) ? "coverage" : r.code, r.index);
}
