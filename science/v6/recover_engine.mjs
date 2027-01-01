// Runs the browser engines on the 420 prepared recovery alerts. Reads no label. Called by science/v6/recover_run.py.
// Alerts and grids: data/work/v5 (made by v5_partial.py, read only). California brightness is rebuilt from earlier days and other inverters only.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { bench } from "../../app/src/v5/methods.js";
import { HORIZON, lossSeen, retests, watch } from "../../app/src/v5/engine.js";
import { peersOf } from "../../app/src/lib/expected.js";
import { predictedLoss } from "../../app/src/lib/policy.js";
import { SITES } from "../../app/src/lib/sites.js";
import { appSeries, brightness, column, controlSeries, fixedBand, GEOM } from "../../app/src/v4/study.js";
import { disagreement, partial, pickRetest, swing } from "../../app/src/v6/lib/visibility.js";
import { commitRetest, stateAt } from "../../app/src/v6/lib/recover.js";
const root = new URL("../../", import.meta.url), json = (p) => JSON.parse(readFileSync(new URL(p, root))), ok = Number.isFinite, D = 288;
const f32 = (p) => { const b = readFileSync(new URL(`data/work/v5/${p}.f32`, root)); return new Float32Array(b.buffer, b.byteOffset, b.byteLength / 4); };
const model = json("app/data/model_b.json"), folds = json("results/v6_1/visibility/folds.json"), geom = { ...GEOM, md_canopy: { tilt: 5, azimuth: 180 } };

export function site(key) {
  const { meta, episodes } = json(`data/work/v5/${key}_episodes.json`);
  return { key, episodes, g: { A: f32(`${key}_grid`), units: meta.units, n: meta.n, t0: meta.t0 }, beam: f32(`${key}_beam`), beamLo: f32(`${key}_beam_lo`) };
}
/** back: intervals before the first low reading (12 as in v5; a week when a selector needs past days). light: "v5" as published, "past" = causal neighbour brightness. */
export function inputs(S, e, { back = 12, light }) {
  const { g, key } = S, st = SITES[key], a = Math.max(0, e.first_stop - back), b = Math.min(g.n, e.clear + 2016 + 24), peers = peersOf(e.unit, g.units), cut = (x) => Array.from(x.subarray(a, b)), T = (i) => g.t0 + i * 300, P = peers.map((j) => column(g, j, a, b)), c = Math.max(0, e.clear - 60 * D);
  const beam = light === "past" ? brightness({ Pwin: P, twin: Array.from({ length: b - a }, (_, i) => T(a + i)), Plook: peers.map((j) => column(g, j, c, e.clear)), tlook: Array.from({ length: e.clear - c }, (_, i) => T(c + i)), site: st, geom: geom[key] }) : cut(S.beam);
  return { a, inp: { t0: T(a), step: 300, P, y: column(g, e.unit, a, b), beam, beamLo: light === "past" ? beam : cut(S.beamLo), site: st, tz: st.tz, now: T(e.clear), from: T(e.first_stop) } };
}
export const band = (inp, w) => (w ? fixedBand(controlSeries(inp), w) : appSeries(inp, model));
/** Bright-light check: three normal readings in a row with neighbours at half power. */
function bright(s) { let n = 0; const c0 = s.t.findIndex((t) => t >= s.now); for (let i = c0; i < Math.min(s.t.length, c0 + 7 * D); i++) { n = s.good[i] && s.m[i] >= 0.5 && s.y[i] >= 0.95 * s.m[i] ? n + 1 : 0; if (n === 3) return { action: "clear", index: i + 1, code: "met" }; } return { action: "wait", index: Math.min(s.t.length, c0 + 7 * D), code: "not-normal" }; }

/** Plain waits and accepting at once, each with and without the 10% loss watch where it can matter. The walk ends at day 7, so W7 gets two more hours to see its three normal readings. */
export const WAITS = [1, 2, 3, 5, 7].flatMap((d) => [[d, false], [d, true]]).filter(([d, loss]) => !(d === 5 && loss));      // W5 with the loss watch is in V5
const accept = (B) => ({ action: "clear", index: B.F.c0, code: "at-clearing" }), wait = (B, d, loss) => watch(B.base, d === 7 ? { ...B.F, end: Math.min(B.base.t.length, B.F.c0 + HORIZON + 24) } : B.F, { wait: d }, { loss: loss ? lossSeen(B.base) : null });
export const V5 = [["W0"], ["match2_0.1"], ["W5", { loss: true }], ["fixed0.005"], ["fixed0.01"], ["fixed0.02"], ["learned"]];
const V6 = [["v6", {}], ["v6 fixed0.005", { w: 0.005 }], ["v6 fixed0.01", { w: 0.01 }], ["v6 fixed0.02", { w: 0.02 }], ["v6 no Model A", { proxy: true }], ["v6 no Model D", { map: false }], ["v6 no loss watch", { lossWatch: false }], ["v6 any window", { selector: "any" }], ["v6 no models", { w: 0.02, proxy: true, map: false }]];
const seed = (str) => { let h = 2166136261; for (const c of str) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return () => { h = (h + 0x6d2b79f5) | 0; let t = Math.imul(h ^ (h >>> 15), 1 | h); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };

/** What each committed window said, with the same verdict for every selector, and how well each explanation fits what was read. */
function look(s, p, ev) {
  const whole = { ...s, t: s.t.map(() => Infinity) }, all = retests(s, p, 2).all;
  return all.map((w) => { const L = [0, 0, 0, 0]; let n = 0; for (let i = w.from; i <= w.end; i++) if (p.q[i] && ok(s.y[i])) { n++; const sd = (s.hi[i] - s.lo[i]) / 2 / 1.645; predictedLoss(ev, whole, i).forEach((x, k) => { L[k] += ok(x) ? -0.5 * ((s.y[i] - (1 - x) * s.m[i]) / sd) ** 2 : NaN; }); } return [w.end, w.verdict, L.map((x) => (n && ok(x) ? +(x / n).toFixed(4) : null))]; });
}
/** Best-looking half hours of the whole week. Needs the future: a yardstick, not a method. */
function hindsight(s, score, usable) { const best = new Map(); score.forEach((v, i) => { if (ok(v) && usable[i] && s.day[i] === s.day[i - 5] && usable.slice(i - 5, i + 1).filter(Boolean).length >= 5 && !(best.get(s.day[i])?.v >= v)) best.set(s.day[i], { v, i }); }); return [...best.values()].sort((a, b) => b.v - a.v).map((x) => x.i); }

/** Selection at equal budgets: a week of earlier neighbours, the same band and verdict for every selector. */
function select(S, e, light, table) {
  const long = inputs(S, e, { light, back: 2016 }), s = band(long.inp), ev = partial(s), out = {}; if (!ev.length) return null;
  const go = (selector, o = {}) => look(s, pickRetest(s, ev, table, { selector, ...o }).plan, ev);
  for (const k of ["v6", "v5", "swing", "bright", "same_sun", "disagreement", "disagreement_all", "any"]) out[k] = go(k);
  out.random = Array.from({ length: 20 }, (_, k) => go("random", { rand: seed(e.id + k) }));
  const q = pickRetest(s, ev, null, { selector: "bright" }).plan, usable = s.t.map((t, i) => t >= s.now && t < s.now + 2016 * 300 && s.good0[i]), sc = { hindsight_swing: swing(s), hindsight_disagreement: disagreement(s, ev) };
  for (const k in sc) out[k] = hindsight(s, sc[k], usable).map((i) => look(s, { ...q, q: usable, windows: [i] }, ev)[0]);
  return out;
}

function main() {
  const decisions = [], looks = {}, diagnose = {}, repro = {}, detail = {};
  for (const key of ["md_canopy", "ca_2107"]) {
    const S = site(key), old = json("results/v5/partial_decisions.json")[key], light = key === "ca_2107" ? "past" : "v5"; repro[key] = {};
    for (const e of S.episodes) {
      const A = bench(inputs(S, e, { light: "v5" }).inp, model), { a, inp } = inputs(S, e, { light }), B = bench(inp, model), table = key === "ca_2107" ? folds[e.unit % 4] : null, base = B.base;
      for (const m of ["learned", "fixed0.02", "match2_0.1", "W5|loss", "fixed0.05", "W5"]) { const [n, l] = m.split("|"), r = A.run(n, { loss: !!l }), q = old.decisions[e.id][old.methods.indexOf(m)]; (repro[key][m] ??= [0, 0])[r.action[0] === q[0] && r.index + a === q[1] ? 0 : 1]++; }
      const put = (method, r) => { const at = new Date((base.t[0] + r.index * 300) * 1000).toISOString(); decisions.push({ episode_or_stream: e.id, method, decided_at: at, read_up_to: at, action: r.action === "close" ? "clear" : r.action === "wait" && r.index < B.F.c0 + HORIZON ? "incomplete" : r.action, reason: r.code, detail: { index: r.index + a, ...((r.kind ?? r.route) && { route: r.kind ?? r.route }), ...(r.windows !== undefined && { windows: r.windows }) } }); };
      for (const [n, o] of V5) put(n + (o?.loss ? "|loss" : ""), B.run(n, o)); put("accept at clearance", accept(B)); for (const [d, l] of WAITS) put(`W${d}${l ? "|loss" : ""}`, wait(B, d, l)); put("bright", bright(base));
      const stop = B.F.stop.slice(B.F.f0, B.F.c0).some(Boolean); put("v5_router", { ...B.run(stop ? "W5" : "learned"), route: stop ? "stop-watch" : "retest" });
      const px = key === "ca_2107" ? inp : inputs(S, e, { light: "past" }).inp;
      for (const [n, o] of V6) { const s = band(o.proxy ? px : inp, o.w), q = { selector: o.selector, lossWatch: o.lossWatch }, T = o.map === false ? null : table, r = stateAt(s, commitRetest(s, T, q)); put(n, { ...r, windows: r.windows.length }); if (n !== "v6") continue; const p = pickRetest(s, null, T, q); detail[e.id] = { stops_in_alert: stop, partial_sightings: p.plan.ev.length, vetoed: p.plan.vetoed, abstain: p.abstain?.reason ?? null }; }
      looks[e.id] = select(S, e, light, table);
    }
    if (key === "ca_2107") for (const e of json("data/work/v6_1/vis/diagnose.json")) diagnose[e.id] = select(S, e, light, folds[e.unit % 4]);
  }
  mkdirSync(new URL("data/work/v6_1/vis/", root), { recursive: true }); writeFileSync(new URL("data/work/v6_1/vis/engine.json", root), JSON.stringify({ decisions, looks, diagnose, repro, detail })); console.log(JSON.stringify(repro));
}
if (process.argv[1] === new URL(import.meta.url).pathname.replaceAll("%20", " ")) main();
