// v6 observation checks: committed windows never read the target, missing stays missing, a dark neighbourhood stops the verdict, and JavaScript equals Python.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { SITES } from "../app/src/lib/sites.js";
import { evidence } from "../app/src/lib/policy.js";
import { appSeries, controlSeries, fixedBand } from "../app/src/v4/study.js";
import { binOf, partial, pickRetest, visibility } from "../app/src/v6/lib/visibility.js";
import { commitRetest, stateAt } from "../app/src/v6/lib/recover.js";
const recover = (s, p, o = {}) => stateAt(s, commitRetest(s, null, o));
const read = (p) => JSON.parse(readFileSync(new URL(`../${p}`, import.meta.url))), model = read("app/data/model_b.json"), table = read("app/data/v6_1/visibility.json"), F = read("tests/fixtures_v6/vis_parity.json"), site = SITES.ca_2107, D = 288;
const real = (edit = (y) => y, P = F.P) => ({ t0: F.t0, step: 300, P, y: edit(F.y), beam: F.light, beamLo: F.light, site, tz: site.tz, now: F.now, from: F.from });
const SELECTORS = ["v6", "v5", "swing", "bright", "same_sun", "random", "disagreement", "disagreement_all", "any"], plain = (p) => ({ w: p.windows, e: p.plan.windows, a: p.abstain });
// The first 7 rows have less than 30 minutes of history in the cut file, so the band is compared after them.
const c0 = (F.now - F.t0) / 300, near = (a, b, what, tol = 1e-6) => a.forEach((x, i) => i < 7 || (b[i] === null ? assert.ok(!Number.isFinite(x), `${what} ${i}`) : assert.ok(Math.abs(x - b[i]) < tol, `${what} ${i}: ${x} ${b[i]}`)));

/** Nine clear June days. A sixth of the output is missing on day 0 from 10:00 to 15:00, then it clears. */
function synth({ after = (y) => y, peers = (P) => P, days = 10 } = {}) {
  const t0 = Date.UTC(2020, 5, 1, 7) / 1000, n = days * D, sun = (i) => { const k = i % D; return k >= 72 && k <= 232 ? Math.sin((Math.PI * (k - 72)) / 160) * 0.7 : 0; }, day = 120, back = 180;
  const P = peers(Array.from({ length: 8 }, (_, k) => Array.from({ length: n }, (_, i) => sun(i) * (1 + 0.003 * (k - 3.5))))), y = after(Array.from({ length: n }, (_, i) => sun(i) * (i >= day && i < back ? 5 / 6 : 1)), sun, back);
  return { t0, step: 300, P, y, beam: Array.from({ length: n }, () => 0.9), beamLo: Array.from({ length: n }, () => 0.9), site, tz: site.tz, now: t0 + back * 300, from: t0 + day * 300 };
}
const go = (inp, o = {}) => { const s = fixedBand(controlSeries(inp), 0.02), p = pickRetest(s, null, null, o); return { s, p, r: recover(s, p) }; };

test("JavaScript equals Python on a real alert: band, sightings, tests, windows, shares", () => {
  const s = appSeries(real(), model), E = F.expect; near(s.m, E.m, "m"); near(s.lo, E.lo, "lo", 3e-6); near(s.hi, E.hi, "hi", 3e-6);   // the frozen app/data/model_b.json stores rounded leaves
  assert.deepEqual(evidence(s, s.from, s.now).map((x) => x.i), E.evidence);
  const p = pickRetest(s, null, table); assert.deepEqual(p.plan.windows, E.windows); assert.ok(E.windows.length >= 2);
  E.usable.forEach((u, i) => u && assert.deepEqual(p.plan.tests[i], E.can[i], `tests ${i}`));
  E.light_bin.forEach((l, i) => { const v = s.m[i], L = F.light[i] ?? NaN; assert.equal(binOf(L, table.bins.light), l); assert.equal(binOf(v, table.bins.output), E.output_bin[i]); const x = visibility(table, { type: "string_loss", light: L, output: v }).share; E.share[i] === null ? assert.equal(x, null) : assert.ok(Math.abs(x - E.share[i]) < 1e-6); });
});
test("scrambling every target reading after clearing moves no window, for any selector", () => {
  const rand = () => { let k = 0; return () => (k = (k * 16807 + 11) % 2147483647) / 2147483647; }, junk = (y) => y.map((v, i) => (i < c0 ? v : [null, 0, 5, 0.3][(i * 7) % 4]));
  for (const selector of SELECTORS) { const [a, b] = [real(), real(junk)].map((x) => pickRetest(appSeries(x, model), null, table, { selector, rand: rand() })); assert.deepEqual(plain(a), plain(b), selector); }
});
test("a window depends only on what was known when it ended", () => {
  const cut = c0 + 2 * D, later = F.P.map((p, k) => p.map((v, i) => (i < cut ? v : i % 3 ? 0.02 * k : null)));
  for (const selector of SELECTORS.filter((x) => x !== "random")) { const [a, b] = [real(), real((y) => y, later)].map((x) => pickRetest(appSeries(x, model), null, table, { selector }).plan.windows.filter((e) => e < cut)); assert.deepEqual(a, b, selector); }
});
test("a missing target at the chosen time is an outcome: no replacement, no clear", () => {
  const a = go(synth()); assert.equal(a.r.action, "clear"); const { from, end } = a.p.windows[0], t0 = a.s.t[0], b = go(synth({ after: (y) => y.map((v, i) => (t0 + i * 300 >= from && t0 + i * 300 < end ? null : v)) }));
  assert.deepEqual(b.p.windows, a.p.windows); assert.equal(b.r.log.find((x) => x.kind === "retest").verdict, "missing"); assert.ok(b.r.index > a.r.index || b.r.action !== "clear");
  assert.notEqual(go(synth({ after: (y, _, c) => y.map((v, i) => (i >= c + 6 ? null : v)) })).r.action, "clear");
});
test("a loss that comes back holds the case, whether or not a window was looking", () => {
  const r = go(synth({ after: (y, sun, c) => y.map((v, i) => (i >= c + 6 && i < c + 12 ? sun(i) * 0.8 : v)) })).r; assert.equal(r.action, "hold"); assert.equal(r.code, "loss");
});
test("neighbours dark together: abstain, never clear", () => {
  const r = go(synth({ peers: (P) => P.map((p) => p.map((v, i) => (i >= 230 && i < 230 + 9 * D ? 0 : v))), after: (y) => y.map((v, i) => (i >= 230 ? 0 : v)) })); assert.equal(r.r.action, "abstain"); assert.equal(r.r.code, "common_cause"); assert.equal(r.p.abstain.reason, "common_cause"); assert.ok(!r.r.log.some((x) => x.action === "clear"));
});
test("only stops go to the stop watch, and a stop never makes a partial loss look bigger", () => {
  const only = go(synth({ after: (y, sun, c) => y.map((v, i) => (i >= 120 && i < c ? 0 : v)) })); assert.equal(only.r.kind, "stop_watch"); assert.equal(only.p.abstain.reason, "no_evidence"); assert.equal(only.r.action, "clear"); assert.equal(only.r.log.filter((x) => x.kind === "retest").length, 0);
  const both = go(synth({ after: (y) => y.map((v, i) => (i >= 130 && i < 140 ? 0 : v)) })); assert.equal(both.r.kind, "retest"); assert.ok(partial(both.s).every((x) => x.loss < 0.2));
});
test("an unsupported cell gives counts and no number", () => {
  const u = visibility(table, { type: "series_resistance", light: 0.95, output: 0.8 }); assert.equal(u.share, null); assert.equal(u.supported, false); assert.ok(u.n > 0);
  assert.deepEqual(visibility(table, { type: "series_resistance", light: 0.4, output: 0.3 }), { share: null, lo: null, hi: null, n: 0, n_days: 0, n_devices: 0, supported: false }); assert.equal(visibility(table, { type: "string_loss", light: NaN, output: 0.5 }).share, null);
});
test("the plain v6 stream shape works without separate neighbours", () => {
  const inp = synth(), s = controlSeries(inp), raw = { t: s.t, step: 300, y: inp.y, ref: s.m, light: inp.beam }, o = { site, now: inp.now, from: inp.from }; const p = pickRetest(raw, null, null, o); assert.deepEqual(p.windows, go(inp).p.windows); assert.equal(recover(raw, p, o).action, "clear");
});
