// CloudProbe v4 STUDY code. Experimental: nothing here is used by the frozen demo views, and nothing here changes policy-3 or Model B.
// It turns one stop episode from a site grid into the same series object the app builds, then runs the app's own selector
// (choose) and verdict function (decide) on it, next to a model-free control. See docs/V4_STUDY.md.
import { buildSeries, dayIn } from "../lib/series.js";
import { choose, decide } from "../lib/decide.js";
import { evidence, windows, MATCH_NEAR, MATCH_POWER } from "../lib/policy.js";
import { features, peersOf, quantile, MIN_EL, MIN_PEER, MIN_PEERS } from "../lib/expected.js";
import { clearPoa, position, sunGap } from "../lib/solar.js";
import { SITES } from "../lib/sites.js";

export const VERSION = "v4-study-1";
export const GEOM = { ca_2107: { tilt: 25, azimuth: 180 }, ga_9069: { tilt: 20, azimuth: 180 } };   // science/sites.py
export const STEP = 300, DAY = 288, HORIZON = 7 * DAY, LOOKBACK = 60 * DAY, EXTRA = 2 * 3600;
const ok = Number.isFinite;

/** Brightness 0-1 from NEIGHBOURS ONLY and PAST ONLY. The scale is the 95th percentile of the neighbours' clear-sky ratio over the
 *  60 days before `now`. The old benchmark scaled by the whole record and used a median that included the target. */
export function brightness({ Pwin, twin, Plook, tlook, site, geom }) {
  const k = (P, t) => {
    const f = features(P, STEP / 60);
    return t.map((x, i) => {
      const { el, az } = position(x + STEP / 2, site.lat, site.lon);
      return el > 20 && ok(f.m[i]) ? (f.m[i] * 1000) / Math.max(clearPoa(el, az, geom.tilt, geom.azimuth), 20) : NaN;
    });
  };
  const past = k(Plook, tlook).filter(ok).sort((a, b) => a - b);
  if (past.length < 500) return twin.map(() => NaN);   // not enough clear-sky history: light stays unknown, so no retest can be planned on it
  const scale = quantile(past, 0.95), f = features(Pwin, STEP / 60);
  return twin.map((x, i) => {
    const { el, az } = position(x + STEP / 2, site.lat, site.lon);
    const v = ok(f.m[i]) ? (f.m[i] * 1000) / Math.max(clearPoa(el, az, geom.tilt, geom.azimuth), 20) : NaN;
    return ok(v) ? Math.min(1, Math.max(0, v / scale)) : NaN;
  });
}

/** Slice a grid (Float32Array, units interleaved) into the arrays buildSeries wants. */
export const column = (g, j, a, b) => Array.from({ length: Math.max(0, b - a) }, (_, k) => g.A[(a + k) * g.units + j]);

/** The inputs for one episode. Only intervals before `clear` carry target readings that may select anything. */
export function episodeInputs(g, ep, siteKey) {
  const site = SITES[siteKey], geom = GEOM[siteKey], peers = peersOf(ep.unit, g.units);
  const a = Math.max(0, ep.first_stop - 12), b = Math.min(g.n, ep.end ?? ep.clear + HORIZON + EXTRA / STEP);   // ep.end only for tests that must stop where a built-in case stops
  const c0 = Math.max(0, ep.clear - LOOKBACK);
  const Pwin = peers.map((j) => column(g, j, a, b)), twin = Array.from({ length: b - a }, (_, i) => g.t0 + (a + i) * STEP);
  const Plook = peers.map((j) => column(g, j, c0, ep.clear)), tlook = Array.from({ length: ep.clear - c0 }, (_, i) => g.t0 + (c0 + i) * STEP);
  const beam = brightness({ Pwin, twin, Plook, tlook, site, geom });
  return { t0: twin[0], step: STEP, P: Pwin, y: column(g, ep.unit, a, b), beam, beamLo: beam, site, tz: site.tz, now: g.t0 + ep.clear * STEP, from: g.t0 + ep.first_stop * STEP };
}

/** The series the APP builds, with Model B's learned range. */
export function appSeries(inp, model) {
  const s = buildSeries({ ...inp, model });
  return Object.assign(s, { now: inp.now, from: inp.from });
}

/** A series with NO expected-output model in it, and this module never imports one. `lo` is +Infinity so the shared evidence test
 *  `y < lo` is always true: evidence is then only the fixed rule (10% low for 15 minutes with neighbours at 20%), and the floor of a
 *  retest is the fixed 0.95 x neighbours. tests/v4.test.js proves the answer does not change when the model file is garbage. */
export function controlSeries(inp) {
  const n = inp.y.length, t = Array.from({ length: n }, (_, i) => inp.t0 + i * STEP), P = inp.P.map((p) => p.map((v) => (v === null ? NaN : v)));
  const el = [], az = [];
  for (const x of t) { const p = position(x + STEP / 2, inp.site.lat, inp.site.lon); el.push(p.el); az.push(p.az); }
  const f = features(P, STEP / 60), d = dayIn(inp.tz), y = inp.y.map((v) => (v === null ? NaN : v));
  const good0 = f.m.map((m, i) => el[i] > MIN_EL && m > MIN_PEER && f.count[i] >= MIN_PEERS);
  return { t, step: STEP, y, m: f.m, lo: t.map(() => Infinity), hi: t.map(() => NaN), el, az, beam: inp.beam, beamLo: inp.beamLo, day: t.map(d), good0, good: good0.map((g, i) => g && ok(y[i])), count: f.count, now: inp.now, from: inp.from };
}

/** The same series with a constant band m +/- w in place of the learned range. Everything else identical. */
export const fixedBand = (s, w) => ({ ...s, lo: s.m.map((m, i) => (s.good0[i] ? m - w : NaN)), hi: s.m.map((m, i) => (s.good0[i] ? m + w : NaN)) });

/** The model-free simple rule with its two tolerances exposed, so a sweep can be tuned on development data. Same evidence, windows and
 *  verdict as the app's "match" path, but never a learned value. */
export function controlPlan(s, near = MATCH_NEAR, power = MATCH_POWER) {
  const ev = evidence(s, s.from, s.now);
  const q = s.t.map((t, i) => t >= s.now && t < s.now + HORIZON * STEP && s.good0[i] && ev.length > 0 && ev.some((x) => x.t < t && Math.abs(s.m[i] / x.m - 1) <= power && sunGap(s.el[i], s.az[i], x.el, x.az) <= near));
  return { ev, tests: [], q, windows: windows(q, s.day, s.win, s.need), method: "match" };
}

const TRACE = (s, r, p) => ({ outcome: r.outcome, why: r.why, windows: p.windows.map((e) => s.t[e] + STEP), reads: r.reads.map((x) => [s.t[x.end] + STEP, x.verdict, !!x.between]) });
/** One method, one series. `evaluation: true` is the simulated closure; `false` is what the app would say to a person. */
export function run(s, plan) {
  const sim = decide(s, plan, { evaluation: true }), app = decide(s, plan, { evaluation: false }), tr = TRACE(s, sim, plan);
  const closed = sim.outcome === "supported", end = sim.reads.at(-1)?.end;
  return { sim: sim.outcome, app: app.outcome, closed, close_t: closed ? s.t[end] + STEP : null, trace: tr };
}

export const METHODS = {
  /** The real app selector and verdict, learned range. */
  app: (inp, model) => { const s = appSeries(inp, model); return run(s, choose(s, "si")); },
  /** The four checks with a constant band m +/- w. */
  fixed: (w) => (inp, model) => { const s = fixedBand(appSeries(inp, model), w); return run(s, choose(s, "si")); },
  /** The frozen matching path with Model B filtering its evidence. Kept only as a reference. */
  ref: (inp, model) => { const s = appSeries(inp, model); return run(s, choose(s, "match")); },
  /** Model-free control. */
  free: (near, power) => (inp) => { const s = controlSeries(inp); return run(s, controlPlan(s, near, power)); },
};
