// The shipped detector in the browser. Mirror of science/v6/detect_decide.py and detect_features.py, checked in tests/v6_detect.test.js.
// Causal: point k is built from rows up to k only. State and stage describe the last row given. Hypotheses rest on the readings that `evidence` dates.
import { median, quantile } from "../../lib/expected.js";
export const VERSION = "v6-detect-2";
const ok = Number.isFinite, DAY = 86400, BINS = [0, 0.1, 0.2, 0.4, 0.6, 0.8, 9];
const NAMES = { open_circuit: "Open circuit", short_circuit: "Shorted module", series_resistance: "Added series resistance", string_loss: "Part of the array missing", shading: "Shade", common_cause: "Something shared by the neighbours", sensor_or_logger: "Sensor or logger", unknown: "Unknown" };
const h = (id, score, why) => ({ id, name: NAMES[id], score, why }); // score ranks the evidence, it is not a probability
const column = (s, k) => Array.from({ length: s.t.length }, (_, i) => { const v = s[k]?.[i]; return v === null || v === undefined ? NaN : v; }); // missing is never zero
const spreadOf = (a) => { const s = [...a].sort((x, y) => x - y); return quantile(s, 0.75) - quantile(s, 0.25); };

/** Median ratio of the last 30 finished 24 h blocks that looked normal. A long loss never teaches the detector that the loss is normal. */
function pastBias(t, r, good, start, least) {
  const by = new Map(), out = []; let past = [], cur = null, bias = start;
  for (let k = 0; k < t.length; k++) {
    const b = Math.floor(t[k] / DAY);
    if (b !== cur) { const v = by.get(cur); if (v && v.length >= least) { const m = median(v); if (Math.abs(m - 1) <= 0.06) past.push(m); } cur = b; by.clear(); if (past.length >= 3) bias = median(past.slice(-30)); }
    out.push(bias); if (good[k]) { if (!by.has(b)) by.set(b, []); by.get(b).push(r[k]); }
  }
  return out;
}

/** Which readings a statement rests on. use: rows that could be judged. size: how many the score takes. */
function dated(s, y, use, size) {
  const n = s.t.length, last = use.at(-1), w = use.slice(-size).map((k) => s.t[k]); let m = n; while (m > 0 && !ok(y[m - 1])) m--;
  return { as_of: s.t[n - 1] ?? null, last_usable: s.t[last] ?? null, age_s: w.length ? s.t[n - 1] - s.t[last] : null, readings: w.length, span_s: w.length ? w.at(-1) - w[0] : null, longest_gap_s: w.length > 1 ? Math.max(...w.slice(1).map((t, i) => t - w[i])) : null, missing_since: m < n ? s.t[m] : null };
}

function finish(s, y, expected, lo, hi, score, states, alarms, hypotheses, stage, evidence, stops = []) {
  const c = (v) => (ok(v) ? v : null);
  return { points: s.t.map((t, i) => ({ t, expected: c(expected[i]), lo: c(lo[i]), hi: c(hi[i]), residual: c(y[i] - expected[i]), score: c(score[i]), state: states[i] })), alarms, hypotheses: hypotheses.sort((a, b) => b.score - a.score), state: states.at(-1) ?? "abstain", stage: { ...stage, damage_confirmed: false }, evidence, stops };
}

function neighbour(s, sp, point, has) {
  const n = s.t.length, [y, ref, spread, light, el] = ["y", "ref", "spread", "light", "el"].map((k) => column(s, k)), { window: K, threshold: thr } = sp.points[point];
  const score = Array(n).fill(NaN), pos = [], e = [], messy = [], states = [], off = [], stops = [], hot = []; let brightest = NaN;
  for (let k = 0; k < n; k++) {
    const r = ref[k] > 0 ? y[k] / ref[k] : NaN; if (ok(light[k])) brightest = ok(brightest) ? Math.max(brightest, light[k]) : light[k];
    off.push(r <= sp.stop && ref[k] >= sp.lo); messy.push(ref[k] > 0 && spread[k] / ref[k] > sp.spread);
    if (ok(r) && ref[k] >= sp.lo && ref[k] <= sp.hi && r > sp.stop && !messy[k]) { pos.push(k); e.push(Math.min(1, Math.max(-0.5, 1 - r))); if (e.length >= K) score[k] = median(e.slice(-K)); }
    const day = el[k] > 15 || light[k] > 0.3 * brightest, stopped = off[k] && off[k - 1] && off[k - 2];
    if (stopped && !(off[k - 3])) stops.push({ t: s.t[k] });
    states.push(!ok(y[k]) || !ok(ref[k]) ? "missing" : ref[k] < sp.lo ? (day && ref[k] < 0.02 ? (y[k] < 0.02 ? "common_cause" : "reference_suspect") : "dark") : stopped ? "stopped" : messy[k] ? "neighbours_disagree" : ref[k] > sp.hi ? "clipped"
      : !ok(score[k]) ? "warming_up" : score[k] >= thr ? "loss" : score[k] <= -thr ? "reference_suspect" : "watching");
    if (score[k] >= thr && (!hot.length || s.t[k] >= s.t[hot.at(-1)] + sp.latch_s)) hot.push(k);
  }
  const band = ref.map((m) => sp.band[Math.min(sp.band.length - 1, Math.max(0, BINS.findIndex((_, i) => (ok(m) ? m : 0) < (BINS[i + 1] ?? Infinity))))] ), lo = ref.map((m, i) => m * band[i][0]), hi = ref.map((m, i) => m * band[i][1]);
  const alarms = hot.map((k) => ({ t: s.t[k], reason: `typical shortfall ${(score[k] * 100).toFixed(0)}% over the last ${K} usable readings`, kind: "loss" })); const judged = n > 0 && pos.at(-1) === n - 1 && ok(score[n - 1]); let hyp = [], stage = { judged, abnormal_output: false, circuit_located: false, mechanism_suggested: false };
  if (hot.length) {
    let k0 = hot.at(-1); for (const j of [...hot].reverse()) { if (s.t[k0] - s.t[j] <= 2 * DAY) k0 = j; else break; } // first alarm of this spell
    const since = pos.filter((k) => k >= k0).length, now = score[pos.at(-1)], q = e.length >= 36 ? spreadOf(e.slice(-36)) : NaN, w = messy.filter((_, i) => ref[i] >= sp.lo).slice(-36), mess = w.filter(Boolean).length / w.length;
    hyp = [h("unknown", 0.4, has ? "The fault-naming rule was only checked on 10 second readings from one plant." : "Power readings alone cannot name an electrical fault."), h("sensor_or_logger", 0.1, "A meter that reads low would look the same.")];
    if (since < Math.max(K, 36)) hyp[0] = h("unknown", 0.9, "Too few readings since the alarm.");
    else if (now >= thr && q <= sp.steady) { const lv = pos.slice(-36).map((k) => ref[k]), pc = (x) => Math.floor(x * 100 + 0.5); hyp.push(h("string_loss", 0.6, `About the same share has been missing in the last 36 usable readings, with the neighbours at ${pc(Math.min(...lv))}% to ${pc(Math.max(...lv))}% of rated power.`)); }
    else if (now < thr / 2) hyp.push(h("shading", 0.5, "The loss faded, as shade does. A brief fault would too."));
    if (mess > 0.25) hyp.push(h("common_cause", 0.5, "The neighbours disagree with each other."));
    stage = { ...stage, abnormal_output: judged && now >= thr, circuit_located: judged && now >= thr && mess <= 0.25 };
  }
  return finish(s, y, ref, lo, hi, score, states, alarms, hyp, stage, dated(s, y, pos, K), stops);
}

/** 1 minus the median share over the last `w` rows, or NaN with under two thirds of them present. */
const drop = (r, k, w) => { const v = r.slice(Math.max(0, k - w + 1), k + 1).filter(ok); return v.length >= Math.floor((w * 2) / 3) ? 1 - median(v) : NaN; };

function electrical(s, sp) {
  const n = s.t.length, [y, ref, light, v, i, vr, ir] = ["y", "ref", "light", "v", "i", "v_ref", "i_ref"].map((k) => column(s, k)), thr = sp.threshold;
  const kind = s.t.map((_, k) => (![v, i, vr, ir, light].every((a) => ok(a[k])) ? 2 : light[k] < sp.strong_light ? 1 : ir[k] < 0.5 ? (i[k] < 0.5 ? 4 : 3) : 0)), good = kind.map((q) => q === 0);
  const share = (a, b) => a.map((x, k) => (good[k] && b[k] > 0 ? x / b[k] : NaN)), rv = share(v, vr), ri = share(i, ir), bv = pastBias(s.t, rv, rv.map(ok), s.cal?.v ?? 1, 60), bi = pastBias(s.t, ri, ri.map(ok), s.cal?.i ?? 1, 60), nv = rv.map((r, k) => r / bv[k]), ni = ri.map((r, k) => r / bi[k]);
  const dv = [], di = [], score = [], states = [], alarms = []; let armed = true, cool = 0, seen = null, last = null;
  for (let k = 0; k < n; k++) {
    dv.push(good[k] ? drop(nv, k, sp.window) : NaN); di.push(good[k] ? drop(ni, k, sp.window) : NaN); score.push(1 - (1 - dv[k]) * (1 - di[k])); const x = score[k];
    states.push(["", "weak_light", "missing", "reference_dead", "common_cause"][kind[k]] || (!ok(x) ? "warming_up" : x >= thr ? "loss" : x <= -thr ? "reference_suspect" : "watching"));
    if (!ok(x)) continue;
    if (x >= thr) { if (armed) { alarms.push({ t: s.t[k], reason: `power ${(x * 100).toFixed(0)}% under the other string`, kind: "loss" }); armed = false; last = s.t[k]; } cool = 0; seen = null; }
    else if (!armed) { cool += seen === null ? 0 : Math.min(s.t[k] - seen, sp.step); seen = s.t[k]; armed = cool >= sp.rearm_s; }      // only quiet time that was read counts
  }
  const expected = ref.map((m, k) => m * bv[k] * bi[k]), state = states.at(-1), V = dv.at(-1), I = di.at(-1), C = sp.cuts, stage = { judged: ok(score.at(-1)) || state === "common_cause", abnormal_output: false, circuit_located: false, mechanism_suggested: false }; let hyp = [];
  if (state === "common_cause") { hyp = [h("common_cause", 0.8, "Both strings stopped in strong light."), h("sensor_or_logger", 0.3, "A logger fault would look the same."), h("unknown", 0.2, "")]; stage.abnormal_output = true; }
  else if (state === "reference_dead" || state === "reference_suspect") hyp = [h("unknown", 0.8, "The comparison string is the one that changed, so this string cannot be judged."), h("sensor_or_logger", 0.3, "A logger fault on the comparison string would look the same.")];
  else if (state === "loss") {
    stage.abnormal_output = stage.circuit_located = true; const m = I >= C.open ? "open_circuit" : V >= C.short ? "short_circuit" : V >= C.resistance ? "series_resistance" : "none", early = s.t.at(-1) - last < sp.settle_s, out = h("unknown", 0.3, "Checked on one plant, in strong sun only.");
    if (early || m === "none") hyp = [h("unknown", 0.9, early ? "Too soon after the alarm to name it." : "The voltage and current do not fit a pattern we have seen.")];
    else if (m === "open_circuit") hyp = [h(m, 0.8, "Almost no current while the other string carries current."), h("sensor_or_logger", 0.3, "A dead current sensor would look the same."), out];
    else if (m === "short_circuit") hyp = [h(m, 0.6, "At least one module's worth of voltage is gone and the current is kept."), h("shading", 0.5, "A covered module gives the same readings. It did at La Réunion."), h("series_resistance", 0.35, "A large enough resistance would also do this."), out];
    else hyp = [h(m, 0.6, "A little voltage is gone, less than one module's worth, and the current is kept."), h("shading", 0.5, "Partial shade can do the same."), out];
    stage.mechanism_suggested = hyp[0].id !== "unknown";
  }
  return finish(s, y, expected, expected.map((x) => x * (1 - thr)), expected.map((x) => x * (1 + thr)), score, states, alarms, hyp, stage, dated(s, s.t.map((_, k) => (kind[k] === 2 ? NaN : 1)), s.t.map((_, k) => k).filter((k) => good[k]), sp.window));
}

/** series: the contract's columns, null for missing. A column that is an array is declared, even if empty: values never decide the kind of recording. Plus optional `el` and `cal` {v, i}. point: "fa0.01" (default) or "fa0.05". */
export function detect(series, spec, point = spec.neighbour.default) {
  const has = ["v", "i", "v_ref", "i_ref"].every((k) => Array.isArray(series[k]));
  return has && series.step === spec.electrical.step ? electrical(series, spec.electrical) : neighbour(series, spec.neighbour, point, has);
}
