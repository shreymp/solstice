// Challenge 4 and 2: the recovery engine under attack. usage: node science/v6/challenge_recover.mjs   -> results/v6_1/challenge/recovery.json
//  a  every alert, "v6 no models": change the target AND the neighbours after a cut (random values, 30% missing). Nothing decided before the cut may move, and the state at the cut must be the same.
//  b  the watch 1 to 14 days long, and the 10% loss check switched off after its first n days. Uses patched copies of the engine files, because the horizon is a constant.
//  c  alerts built without Model B or Model A (made by eval_audit.py prepare), which "v6 no models" was never run on.
//  d  is "held" the label again? The label's own test against the moment of the hold.
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
const root = new URL("../../", import.meta.url), W = new URL("data/work/v6_1/challenge/", root), json = (p) => JSON.parse(readFileSync(new URL(p, root))), DAY = 288, KEYS = ["md_canopy", "ca_2107"];
/** The project's engine with another horizon, as its own folder of modules. */
async function engine(days) {
  const d = new URL(`h${days}/`, W); rmSync(d, { recursive: true, force: true }); mkdirSync(new URL("science/v6/", d), { recursive: true }); cpSync(new URL("app/src/", root), new URL("app/src/", d), { recursive: true }); writeFileSync(new URL("package.json", d), '{"type":"module"}');
  const fix = (p, a, b) => { const s = readFileSync(new URL(p, p.startsWith("science") ? root : d), "utf8"); if (!s.includes(a)) throw new Error(`${p}: ${a} not found`); writeFileSync(new URL(p, d), s.replaceAll(a, b)); };
  fix("app/src/v5/engine.js", "HORIZON = 7 * DAY", `HORIZON = ${days} * DAY`); fix("app/src/lib/policy.js", "HORIZON = 7 * 86400", `HORIZON = ${days} * 86400`); fix("app/src/v4/study.js", "HORIZON = 7 * DAY", `HORIZON = ${days} * DAY`); fix("science/v6/recover_engine.mjs", "e.clear + 2016 + 24", `e.clear + ${days * DAY} + 24`);
  const e = readFileSync(new URL("science/v6/recover_engine.mjs", d), "utf8").replace('const root = new URL("../../", import.meta.url)', `const root = new URL(${JSON.stringify(root.href)})`); writeFileSync(new URL("science/v6/recover_engine.mjs", d), e);
  const [E, V, R, S] = await Promise.all(["science/v6/recover_engine.mjs", "app/src/v6/lib/visibility.js", "app/src/v6/lib/recover.js", "app/src/v4/study.js"].map((p) => import(new URL(p, d)))); return { ...E, ...V, ...R, ...S };
}
const labels = json("results/v5/partial_labels.json"), saved = new Map(json("results/v6_1/recovery/decisions.json").decisions.filter((r) => r.method === "v6 no models").map((r) => [r.episode_or_stream, r]));
const table = () => ({}), add = (T, kind, act) => { ((T[kind] ??= { n: 0 })[act] = (T[kind][act] ?? 0) + 1); T[kind].n++; };
/** "v6 no models": fixed band of 0.02, neighbour brightness, no map. swap(i, j, v) may replace a reading; lossDays ends the 10% check early. */
function decide(E, S, e, { swap = null, lossDays = null } = {}) {
  const { a, inp } = E.inputs(S, e, { light: "past" }); if (swap) { inp.y = inp.y.map((v, i) => swap(a + i, 0, v)); inp.P = inp.P.map((p, j) => p.map((v, i) => swap(a + i, j + 1, v))); }
  const light = swap ? relight(E, S, e, inp) : inp, s = E.fixedBand(E.controlSeries(light), 0.02), p = E.pickRetest(s, null, null, {}), plan = E.commitRetest(s);
  const r = lossDays === null ? E.stateAt(s, plan) : late(E, s, plan, lossDays); return { a, r, p, s, plan };
}
/** Brightness again from the changed neighbours: past scale unchanged, present values changed. */
function relight(E, S, e, inp) {
  const { g, key } = S, c = Math.max(0, e.clear - 60 * DAY), peers = E.peers(e.unit, g.units), T = (i) => g.t0 + i * 300, n = inp.y.length, a = (inp.t0 - g.t0) / 300;
  const beam = E.brightness({ Pwin: inp.P, twin: Array.from({ length: n }, (_, i) => T(a + i)), Plook: peers.map((j) => E.column(g, j, c, e.clear)), tlook: Array.from({ length: e.clear - c }, (_, i) => T(c + i)), site: inp.site, geom: { ...E.GEOM, md_canopy: { tilt: 5, azimuth: 180 } }[key] }); return { ...inp, beam, beamLo: beam };
}
/** The loss check off after n days: hide the late sightings by running the state machine twice. A hold for "loss" after the limit is replaced by the run without the check. */
function late(E, s, plan, n) { const r = E.stateAt(s, plan); if (r.code !== "loss") return r; const c0 = s.t.findIndex((t) => t >= s.now); return r.index - c0 <= n * DAY ? r : E.stateAt(s, E.commitRetest(s, null, { lossWatch: false })); }

const OUT = {}, seven = await engine(7), { peersOf } = await import("../../app/src/lib/expected.js"); seven.peers = peersOf; const sites = Object.fromEntries(KEYS.map((k) => [k, seven.site(k)]));
// ---- a
let same = 0, total = 0, moved = [], win = [0, 0], winLater = [0, 0], logs = [0, 0], repro = 0, still = 0; let seed = 1; const rnd = () => { seed = (seed * 48271) % 2147483647; return seed / 2147483647; };
for (const key of KEYS) for (const e of sites[key].episodes) {
  const b = decide(seven, sites[key], e), old = saved.get(e.id); repro += (old.action === b.r.action && old.detail.index === b.r.index + b.a);
  for (const part of [0.15, 0.4, 0.75]) {
    const cut = e.clear + Math.round(part * 7 * DAY), T = b.s.t[0] + (cut - b.a) * 300, x = decide(seven, sites[key], e, { swap: (i, j, v) => (i < cut ? v : rnd() < 0.3 ? NaN : rnd()) });
    const at = (q) => JSON.stringify(seven.stateAt(q.s, q.plan, cut - q.a)); still += at(b) === at(x); const before = (r) => JSON.stringify(r.log.filter((l) => l.t <= T)), w = (p) => JSON.stringify(p.windows.filter((q) => q.end <= T)), wl = (p) => JSON.stringify(p.windows.filter((q) => q.end > T)); logs[+(before(b.r) === before(x.r))]++; win[+(w(b.p) === w(x.p))]++; winLater[+(wl(b.p) === wl(x.p))]++;
    if (b.r.index + b.a <= cut) { total++; if (b.r.action === x.r.action && b.r.index === x.r.index && b.r.reason === x.r.reason) same++; else moved.push([e.id, part, b.r.action, b.r.index + b.a, x.r.action, x.r.index + x.a]); }
  }
}
OUT.a_future_changed = { rebuilt_decisions_equal_to_saved: [repro, 420], decisions_made_before_the_cut_unchanged: [same, total], moved, state_at_the_cut_unchanged: [still, logs[0] + logs[1]], log_before_cut_unchanged: [logs[1], logs[0] + logs[1]], windows_ending_before_cut_unchanged: [win[1], win[0] + win[1]], windows_ending_after_cut_unchanged_when_neighbours_change: [winLater[1], winLater[0] + winLater[1]] }; console.log(OUT.a_future_changed);
// ---- b
OUT.b_watch_length = {}; OUT.b_loss_check_days = {};
for (const d of [2, 3, 4, 5, 6, 7, 8, 9, 10, 14]) { const E = await engine(d); for (const key of KEYS) { const S = E.site(key), T = table(), N = table(); for (const e of S.episodes) { const { a, inp } = E.inputs(S, e, { light: "past" }), s = E.fixedBand(E.controlSeries(inp), 0.02), k = labels[key][e.id].kind; add(T, k, E.stateAt(s, E.commitRetest(s)).action); add(N, k, E.stateAt(s, E.commitRetest(s, null, { lossWatch: false })).action); } (OUT.b_watch_length[d] ??= {})[key] = { with_loss_check: T, without_loss_check: N }; } console.log(d, JSON.stringify(OUT.b_watch_length[d])); }
for (const d of [0, 1, 2, 3, 4, 5, 6, 7]) for (const key of KEYS) { const T = table(); for (const e of sites[key].episodes) add(T, labels[key][e.id].kind, decide(seven, sites[key], e, { lossDays: d }).r.action); (OUT.b_loss_check_days[d] ??= {})[key] = T; }
console.log(JSON.stringify(OUT.b_loss_check_days, null, 0));
// ---- c
const free = json("data/work/v6_1/eval/free/partial_labels.json"); OUT.c_alerts_without_any_model = {};
for (const key of KEYS) { const { episodes } = json(`data/work/v6_1/eval/free/${key}_episodes.json`), T = table(); for (const e of episodes) add(T, free[key][e.id].kind, decide(seven, sites[key], e).r.action); OUT.c_alerts_without_any_model[key] = T; } console.log(JSON.stringify(OUT.c_alerts_without_any_model));
// ---- d
{ const c = {}, S = sites.md_canopy; for (const e of S.episodes) if (labels.md_canopy[e.id].kind === "persistent") { const x = decide(seven, S, e), code = x.r.code; c[code] = (c[code] ?? 0) + 1; } OUT.d_why_348_were_held = c; console.log(c); }
writeFileSync(new URL("results/v6_1/challenge/recovery.json", root), JSON.stringify(OUT, null, 1));
