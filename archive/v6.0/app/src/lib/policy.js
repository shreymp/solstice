// The retest policy. Mirror of science/policy.py, version 3 (docs/PROTOCOL.md Part 2c). Frozen: change neither alone.
import { sunGap } from "./solar.js";
import { median, quantile } from "./expected.js";
export const VERSION = "policy-3", SUN_NEAR = 5, NEED = 5, WIN = 6, OK_RATIO = 0.95, LEVEL_Q = 0.25, MATCH_NEAR = 2, MATCH_POWER = 0.1, HORIZON = 7 * 86400;
export const EXPLANATIONS = [
  { id: "H1", name: "A fixed share is missing", example: "a string or module is out", short: "Missing string" },
  { id: "H2", name: "Something blocks the direct beam", example: "a shadow from a building or tree", short: "Shadow" },
  { id: "H3", name: "The loss grows with output", example: "a resistive connection", short: "Resistance" },
  { id: "H4", name: "It stops only above a power level", example: "an inverter that trips in strong sun", short: "Trips in strong sun" },
];
const ok = Number.isFinite;

/** Intervals where the loss was visible for at least 15 minutes. s holds y, m, lo, beam, el, az, t, good on one grid. */
export function evidence(s, from, to) {
  const low = s.t.map((t, i) => t >= from && t < to && s.good[i] && s.m[i] >= 0.2 && s.y[i] / s.m[i] <= 0.9 && s.y[i] < s.lo[i]);
  const keep = [];
  for (let i = 0; i < low.length;) {
    if (!low[i]) { i++; continue; }
    let j = i; while (j < low.length && low[j]) j++;
    if (j - i >= (s.run ?? 3)) for (let k = i; k < j; k++) keep.push(k);
    i = j;
  }
  return keep.map((i) => ({ i, t: s.t[i], loss: 1 - s.y[i] / s.m[i], m: s.m[i], beam: s.beam[i], el: s.el[i], az: s.az[i] }));
}

// The alert's summary is the same for every later interval, so keep it instead of sorting again.
const sums = new WeakMap(), sum = (e) => ({ d: median(e.map((x) => x.loss)), slope: median(e.map((x) => x.loss / x.m)), level: quantile(e.map((x) => x.m).sort((a, b) => a - b), LEVEL_Q) });

/** Fraction each explanation says would still be missing at interval i. NaN means it cannot be predicted there. */
export function predictedLoss(ev, s, i) {
  const whole = ev.length && ev.at(-1).t < s.t[i], e = whole ? ev : ev.filter((x) => x.t < s.t[i]);
  if (!e.length) return [NaN, NaN, NaN, NaN];
  const { d, slope, level } = (whole && sums.get(ev)) || sum(e); if (whole && !sums.has(ev)) sums.set(ev, { d, slope, level });
  const near = e.filter((x) => ok(x.beam) && sunGap(s.el[i], s.az[i], x.el, x.az) <= SUN_NEAR);
  const h2 = near.length && ok(s.beamLo[i]) ? median(near.map((x) => x.loss * Math.min(1, Math.max(0, s.beamLo[i] / Math.max(x.beam, 0.05))))) : NaN;
  return [d, h2, Math.min(slope * s.m[i], d), s.m[i] >= level ? d : 0];
}

/** Which explanations interval i could test: the best healthy reading minus the predicted loss must fall below the band. */
export const canTest = (ev, s, i) => predictedLoss(ev, s, i).map((L) => (1 - L) * s.hi[i] < s.lo[i]);

/** The simple rule: loss seen before at almost the same sun position and neighbour power. No model. */
export const matches = (ev, s, i) => ev.some((x) => x.t < s.t[i] && Math.abs(s.m[i] / x.m - 1) <= MATCH_POWER && sunGap(s.el[i], s.az[i], x.el, x.az) <= MATCH_NEAR);

/** End index of the first qualifying half hour on each day. Reads no target value. */
export function windows(q, day, win = WIN, need = NEED) {
  const out = [], seen = new Set();
  for (let i = win - 1; i < q.length; i++) {
    if (!q[i] || seen.has(day[i]) || day[i] !== day[i - win + 1]) continue;
    let n = 0; for (let k = i - win + 1; k <= i; k++) n += q[k];
    if (n >= need) { seen.add(day[i]); out.push(i); }
  }
  return out;
}

/** Read the target, only now. */
export function judge(s, floor, q, end, win = WIN, need = NEED) {
  let up = 0, down = 0;
  for (let i = end - win + 1; i <= end; i++) if (q[i] && ok(s.y[i])) s.y[i] >= floor(i) ? up++ : down++;
  return up >= need ? "back" : down >= need ? "low" : "mixed";
}

/** The plan: windows chosen from evidence up to `now`, then neighbours, sun and light only. No target value after `now`. */
export function plan(s, evFrom, now, method = "si") {
  const ev = evidence(s, evFrom, now);
  const tests = s.t.map((t, i) => (t >= now && t < now + HORIZON && s.good0[i] && ev.length ? canTest(ev, s, i) : [false, false, false, false]));
  const q = s.t.map((t, i) => t >= now && t < now + HORIZON && s.good0[i] && ev.length > 0 && (method === "si" ? tests[i].every(Boolean) : matches(ev, s, i)));
  return { ev, tests, q, windows: windows(q, s.day, s.win, s.need), method };
}

/** The whole watch as the benchmark runs it: evidence keeps growing, and each retest is read in date order. */
export function watch(s, evFrom, start, method = "si", days = 2) {
  const ev = evidence(s, evFrom, start + HORIZON), log = [];
  const q = s.t.map((t, i) => t >= start && t < start + HORIZON && s.good[i] && (method === "si" ? canTest(ev, s, i).every(Boolean) : matches(ev, s, i)));
  const floor = method === "si" ? (i) => s.lo[i] : (i) => OK_RATIO * s.m[i];
  let good = 0, prev = null, close = null;
  for (const e of windows(q, s.day)) {
    const v = judge(s, floor, q, e); log.push({ end: e, verdict: v });
    if (prev !== null && method === "si" && ev.some((x) => x.t > s.t[prev] && x.t <= s.t[e])) good = 0;
    prev = e; good = v === "back" ? good + 1 : 0;
    if (good === days) { close = e; break; }
  }
  return { log, close };
}
