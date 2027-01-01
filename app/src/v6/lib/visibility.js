// Model D in the browser: would this loss show right now, and when is the next fair time to look? Mirror of science/v6/vis_table.py.
// A share is how often the frozen rule FIRED while a loss was known to be there. It is not a probability of repair. docs/V6_OBSERVABILITY.md
// A window is committed from neighbours, sun and light only, at the moment its half hour ends. The target is read after that.
import { canTest, evidence as sightings, matches, predictedLoss, windows as firstADay } from "../../lib/policy.js";
import { quantile } from "../../lib/expected.js";
import { starts } from "../../lib/decide.js";
import { controlSeries, fixedBand } from "../../v4/study.js";
import { HORIZON } from "../../v5/engine.js";

export const VERSION = "v6-observe-1", VETO = 0.5, DARK = 0.02, SUN = 15, FULL_STOP = 0.8, DAY = 288;
const ok = Number.isFinite;

/** Index of the bin holding x, -1 when unknown or outside. */
export const binOf = (x, edges) => { if (!ok(x) || x < edges[0] || x >= edges.at(-1)) return -1; let k = 0; while (x >= edges[k + 1]) k++; return k; };

/** The measured share for one cell. Unsupported cells keep their counts and give no number. light: 0-1 on the scale named in table.light_kind[type]. */
export function visibility(table, { type, light, output }) {
  const l = binOf(light, table.bins.light), o = binOf(ok(output) ? Math.max(output, 0) : NaN, table.bins.output), r = table.rows.find((x) => x.type === type && x.light_bin === l && x.output_bin === o);
  if (!r) return { share: null, lo: null, hi: null, n: 0, n_days: 0, n_devices: 0, supported: false };
  return { share: r.supported ? r.share : null, lo: r.supported ? r.lo : null, hi: r.supported ? r.hi : null, n: r.n_intervals, n_days: r.n_days, n_devices: r.n_devices, supported: r.supported };
}

/** The app's series from the v6 stream shape {t,y,ref,...}. A series already built by v4/study.js passes through. Without the separate neighbours there is no learned band, so a fixed one is used. */
export function toSeries(s, { site, tz = site?.tz, now, from, band = 0.02 }) {
  if (s.good0) return s;
  const inp = { t0: s.t[0], step: s.step, P: [s.ref, s.ref, s.ref], y: s.y, beam: s.light, beamLo: s.light, site, tz, now, from };
  return fixedBand(controlSeries(inp), band);
}

/** Neighbours dark or missing with the sun well up: a common cause or a logger. Nothing can be judged against them. */
export const dark = (s) => s.m.map((m, i) => s.el[i] > SUN && !(m >= DARK));

/** Sightings of a partial loss before `now`. Full stops are left out: they would make the loss look bigger, and so easier to rule out, than it is. */
export const partial = (s) => sightings(s, s.from, s.now).filter((x) => x.loss <= FULL_STOP);

/** Half hours whose last interval passes `trigger`, first of each local day. */
function firstOf(q, trigger, s) {
  const win = s.win ?? 6, need = s.need ?? 5, out = [], seen = new Set();
  for (let i = win - 1; i < q.length; i++) {
    if (!q[i] || !trigger[i] || seen.has(s.day[i]) || s.day[i] !== s.day[i - win + 1]) continue;
    let n = 0; for (let k = i - win + 1; k <= i; k++) n += q[k];
    if (n >= need) { seen.add(s.day[i]); out.push(i); }
  }
  return out;
}

/** True where a score reaches the 75th percentile of its own previous 7 days, today excluded. Never looks ahead. */
function high(score, s) {
  const start = new Map(), cut = new Map(); s.day.forEach((d, i) => start.has(d) || start.set(d, i));
  return score.map((v, i) => {
    const d = s.day[i], a = start.get(d);
    if (!cut.has(d)) { const p = score.slice(Math.max(0, a - 7 * DAY), a).filter((x, k) => ok(x) && s.good0[Math.max(0, a - 7 * DAY) + k]).sort((x, y) => x - y); cut.set(d, p.length < 20 ? Infinity : quantile(p, 0.75)); }
    return ok(v) && v >= cut.get(d);
  });
}

/** Neighbour power range over the last half hour. */
export const swing = (s) => s.m.map((m, i) => { const w = s.m.slice(Math.max(0, i - 6), i + 1); return w.length === 7 && w.every(ok) ? Math.max(...w) - Math.min(...w) : NaN; });

/** How far apart the explanations' predicted readings are, in half band widths. An explanation that predicts nothing here is left out, or with `all` the moment is skipped. */
export function disagreement(s, ev, all = false) {
  const whole = { ...s, t: s.t.map(() => Infinity) };   // what is known at `now`, asked of any moment
  return s.t.map((_, i) => { if (!s.good0[i] || !ev.length) return NaN; const L = predictedLoss(ev, whole, i).filter(ok); if (all && L.length < 4) return NaN; return ((Math.max(...L) - Math.min(...L)) * s.m[i]) / ((s.hi[i] - s.lo[i]) / 2); });
}

const WHY = { v6: "Every explanation would show here, and the measured map does not say otherwise.", v5: "Every explanation would show here.", any: "Neighbours have usable output.", bright: "Neighbours at half of rated power or more.", swing: "Neighbour power moved a lot in the last half hour.", same_sun: "Same sun position and power as a sighting.", random: "A clock slot drawn the day before.", disagreement: "The explanations predict different readings here.", disagreement_all: "All four explanations predict something here, and they differ." };

/**
 * Commit retest windows. evidence: sightings before the alert cleared, or null to find them. table: visibility.json, or null where it does not apply.
 * opts: objective "recover" (each window must be able to expose every plausible continuing loss) or "diagnose" (windows that separate the explanations);
 *       shares: one predicted share per interval in place of the table (study only); selector to override; site, now, from for a plain stream; rand for the random control.
 */
export function pickRetest(series, evidence, table, opts = {}) {
  const s = toSeries(series, opts), objective = opts.objective ?? "recover", selector = opts.selector ?? (objective === "diagnose" ? "disagreement" : "v6"), ev = evidence ?? partial(s), off = dark(s), needsEv = !["any", "bright", "swing", "random"].includes(selector);
  const usable = s.t.map((t, i) => t >= s.now && t < s.now + HORIZON * s.step && s.good0[i] && !off[i] && (!needsEv || ev.length > 0)), light = s.light ?? s.beam, type = ev.length && ev.map((x) => x.loss).sort((a, b) => a - b)[ev.length >> 1] > 0.25 ? "string_loss_multi" : "string_loss";
  let tests = s.t.map(() => [false, false, false, false]), vetoed = 0, q = usable, ends;
  if (selector === "v6" || selector === "v5") {
    tests = usable.map((u, i) => (u ? canTest(ev, s, i) : tests[i]));
    q = tests.map((t, i) => { if (!t.every(Boolean)) return false; if (!opts.shares && (selector === "v5" || !table)) return true; const v = opts.shares ? { supported: ok(opts.shares[i]), share: opts.shares[i] } : visibility(table, { type, light: light[i], output: s.m[i] }); if (v.supported && v.share < VETO) { vetoed++; return false; } return true; });
    ends = firstADay(q, s.day, s.win, s.need);
  } else if (selector === "same_sun") ends = firstADay((q = usable.map((u, i) => u && matches(ev, s, i))), s.day, s.win, s.need);
  else if (selector === "any") ends = firstADay((q = usable.map((u, i) => u && s.m[i] >= 0.2)), s.day, s.win, s.need);
  else if (selector === "bright") ends = firstADay((q = usable.map((u, i) => u && s.m[i] >= 0.5)), s.day, s.win, s.need);
  else if (selector === "random") {                       // yesterday's usable slots, one drawn, same clock time today
    const all = firstDays(s), rand = opts.rand ?? Math.random; ends = [];
    for (let k = 1; k < all.length; k++) { const c = []; for (let i = all[k - 1]; i < all[k]; i++) if (s.good0[i] && i + DAY < s.t.length && s.t[i + DAY - 5] >= s.now && s.t[i + DAY] < s.now + HORIZON * s.step) c.push(i + DAY); if (c.length) { const e = c[Math.floor(rand() * c.length)]; if (usable.slice(e - 5, e + 1).filter(Boolean).length >= 5) ends.push(e); } }
  } else ends = firstOf(usable, high(selector === "swing" ? swing(s) : disagreement(s, ev, selector === "disagreement_all"), s), s);
  const seenSun = s.t.map((t, i) => t >= s.now && t < s.now + HORIZON * s.step && s.el[i] > SUN), lost = off.filter((x, i) => x && seenSun[i]).length;
  const abstain = ends.length ? null : lost > 0.2 * seenSun.filter(Boolean).length ? { reason: "common_cause", detail: "The neighbours were dark or missing for much of the time the sun was up, so there is nothing to compare with." } : needsEv && !ev.length ? { reason: "no_evidence", detail: "No partial loss was seen before the alert cleared, so there is nothing to look for." } : { reason: "no_window", detail: "No half hour in seven days could have shown the loss." };
  return { objective, selector, windows: ends.map((e) => ({ from: s.t[starts(s, e)], end: s.t[e] + s.step, why: WHY[selector] })), abstain, plan: { ev, tests, q, windows: ends, method: "si", vetoed } };
}
const firstDays = (s) => s.day.flatMap((d, i) => (i === 0 || d !== s.day[i - 1] ? [i] : [])).concat(s.day.length);
