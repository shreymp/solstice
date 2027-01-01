// Audit item 4: the kind of recording is declared, never read from later values, and nothing current is claimed from a row that cannot be judged.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { detect } from "../app/src/v6/lib/detect.js";
const read = (p) => JSON.parse(readFileSync(new URL(`../${p}`, import.meta.url))), spec = read("app/data/v6_1/detector.json"), A = read("app/data/v6_1/cases/a.json"), F = read("tests/fixtures_v6/detect.json");
const E4 = ["v", "i", "v_ref", "i_ref"], ALL = ["y", "ref", "spread", "light", ...E4, "el"], cut = (s, n) => ({ ...s, t: s.t.slice(0, n), ...Object.fromEntries(ALL.filter((c) => s[c]).map((c) => [c, s[c].slice(0, n)])) });
const time = (c) => ({ ...c, t: Array.from({ length: c.y.length }, (_, k) => c.t0 + k * c.step) }), plain = (n, o = {}) => ({ step: 300, t: Array.from({ length: n }, (_, k) => 1.6e9 + 300 * k), y: Array(n).fill(0.38), ref: Array(n).fill(0.5), spread: Array(n).fill(0), light: Array(n).fill(1), v: null, i: null, v_ref: null, i_ref: null, el: Array(n).fill(55), ...o });

test("a value in the last row cannot change what earlier rows meant", () => {
  const s = time(A), n = s.t.length, blank = { ...s, ...Object.fromEntries(E4.map((c) => [c, s[c].map((v, k) => (k === n - 1 ? v : null))])) }, none = { ...s, ...Object.fromEntries(E4.map((c) => [c, s[c].map(() => null)])) };
  const a = detect(blank, spec).points.slice(0, n - 1), b = detect(none, spec).points.slice(0, n - 1); assert.deepEqual(a, b); assert.ok(a.every((p) => p.state === "missing"));
  for (const m of [1, 200, 900]) assert.deepEqual(detect(cut(blank, m), spec).points, a.slice(0, m));      // a prefix says the same as the whole file
});
test("a last row with no reading claims nothing current, and dates what it still knows", () => {
  const s = plain(200); s.y[199] = null; const r = detect(s, spec), e = r.evidence;
  assert.equal(r.state, "missing"); assert.equal(r.stage.judged, false); assert.equal(r.stage.abnormal_output, false); assert.equal(r.stage.circuit_located, false);
  assert.equal(e.as_of, s.t[199]); assert.equal(e.last_usable, s.t[198]); assert.equal(e.age_s, 300); assert.equal(e.missing_since, s.t[199]); assert.equal(e.span_s, 71 * 300); assert.equal(e.longest_gap_s, 300);
  const full = detect(plain(200), spec); assert.deepEqual([full.stage.judged, full.stage.abnormal_output, full.stage.circuit_located, full.evidence.age_s, full.evidence.missing_since], [true, true, true, 0, null]);
  assert.deepEqual(full.alarms, r.alarms);
});
test("night, a clipped inverter and disagreeing neighbors are not judged either, and an old alarm does not become a present fact", () => {
  for (const [o, state] of [[{ ref: 0.01, y: 0, el: -10, light: 0 }, "dark"], [{ ref: 0.9 }, "clipped"], [{ spread: 0.4 }, "neighbours_disagree"], [{ ref: null }, "missing"]]) {
    const s = plain(200); for (const [c, v] of Object.entries(o)) for (let k = 190; k < 200; k++) s[c][k] = v; const r = detect(s, spec);
    assert.equal(r.state, state); assert.ok(r.alarms.length); assert.deepEqual([r.stage.judged, r.stage.abnormal_output, r.stage.circuit_located, r.evidence.last_usable], [false, false, false, s.t[189]], state);
  }
});
test("a gap inside the evidence is reported, not hidden", () => {
  const s = plain(200); for (let k = 100; k < 180; k++) s.y[k] = null; const e = detect(s, spec).evidence; assert.equal(e.longest_gap_s, 81 * 300); assert.equal(e.span_s, 151 * 300); assert.equal(e.readings, 72);
  const none = detect(plain(40, { y: Array(40).fill(null) }), spec); assert.deepEqual([none.evidence.last_usable, none.evidence.age_s, none.stage.judged, none.evidence.missing_since], [null, null, false, 1.6e9]);
});
test("the share is called steady only over the output levels that were read", () => {
  const why = (r) => r.hypotheses.find((x) => x.id === "string_loss").why, flat = why(detect(plain(200), spec)); assert.ok(!/every output level/.test(flat)); assert.match(flat, /50% to 50% of rated power/);
  const s = plain(200); s.ref = s.ref.map((_, k) => 0.3 + 0.3 * Math.abs(Math.sin(k / 7))); s.y = s.ref.map((v) => v * 0.8); assert.match(why(detect(s, spec)), /30% to 60% of rated power/);
});
test("short evidence and the exact limit", () => {
  const thr = spec.neighbour.points["fa0.01"].threshold, at = (n, short) => detect(plain(n, { ref: Array(n).fill(0.5), y: Array(n).fill(0.5 * (1 - short)) }), spec);
  assert.equal(at(71, 0.24).alarms.length, 0); assert.equal(at(72, 0.24).alarms.length, 1); assert.equal(at(72, 0.24).hypotheses[0].id, "unknown"); assert.equal(at(72, thr - 1e-6).alarms.length, 0); assert.equal(at(72, thr + 1e-6).alarms.length, 1);
  const x = detect(plain(72, { ref: Array(72).fill(0.5), y: Array(72).fill(0.5 - 0.5 * 0.25) }), { ...spec, neighbour: { ...spec.neighbour, points: { "fa0.01": { window: 72, threshold: 0.25 } } } }); assert.equal(x.alarms.length, 1);      // equal counts as reached
});
test("losing a channel, or a dead comparison string, never leaves a fault name standing", () => {
  const s = F.utfpr_day16.series, n = s.t.findIndex((t) => t >= 1331663 + 500), base = detect(cut(s, n), spec); assert.equal(base.stage.circuit_located, true); assert.equal(base.stage.judged, true);
  for (const c of [...E4, "light"]) { const w = cut(s, n); w[c][n - 1] = null; const r = detect(w, spec); assert.equal(r.state, "missing", c); assert.deepEqual([r.stage.judged, r.stage.abnormal_output, r.stage.circuit_located, r.stage.mechanism_suggested], [false, false, false, false], c); assert.ok(!r.hypotheses.some((h) => /circuit|resistance/.test(h.id)), c); assert.equal(r.evidence.last_usable, s.t[n - 2]); }
  const w = cut(s, n); w.i_ref[n - 1] = 0; w.i[n - 1] = 8; const r = detect(w, spec); assert.equal(r.state, "reference_dead"); assert.equal(r.stage.circuit_located, false);
});
test("missing time is not quiet time: an electrical alarm re-arms only after two judged-quiet minutes", () => {
  const n = 400, on = (k) => (k >= 60 && k < 120) || k >= 186, col = (f) => Array.from({ length: n }, (_, k) => f(k)), quiet = (k) => k < 60 || (k >= 120 && k < 186);
  const s = { step: 10, t: col((k) => 1e6 + 10 * k), y: col((k) => (on(k) ? 0.35 : 0.7)), ref: col(() => 0.7), spread: null, light: col(() => 900), v: col(() => 300), v_ref: col(() => 300), i: col((k) => (on(k) ? 4 : 8)), i_ref: col(() => 8), el: null };
  assert.equal(detect(s, spec).alarms.length, 2);
  const g = { ...s, i: s.i.map((v, k) => (quiet(k) && k > 132 && k < 178 ? null : v)) }; assert.equal(detect(g, spec).alarms.length, 1, "six quiet minutes that nobody read are not two judged-quiet minutes");
});
