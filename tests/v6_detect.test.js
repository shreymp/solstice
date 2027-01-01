// v6 detector: same answers as Python on real recordings, no look-ahead, and it abstains when it should. docs/V6_DETECTION.md
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, statSync } from "node:fs";
import { detect, VERSION } from "../app/src/v6/lib/detect.js";
const url = (p) => new URL(`../${p}`, import.meta.url), read = (p) => JSON.parse(readFileSync(url(p))), spec = read("app/data/v6_1/detector.json"), F = read("tests/fixtures_v6/detect.json");
const COLS = ["y", "ref", "spread", "light", "v", "i", "v_ref", "i_ref", "el"], edit = (s, f) => ({ ...s, ...Object.fromEntries(COLS.filter((c) => s[c]).map((c) => [c, s[c].map((v, k) => f(v, k, c))])) }), cutAt = (s, n) => ({ ...s, t: s.t.slice(0, n), ...Object.fromEntries(COLS.filter((c) => s[c]).map((c) => [c, s[c].slice(0, n)])) }), names = (r) => r.hypotheses.map((x) => x.id), ELECTRICAL = ["open_circuit", "short_circuit", "series_resistance", "shunt_loss"];

test("the browser matches Python on six real recordings within 1e-6", () => {
  assert.equal(VERSION, spec.version); assert.ok(statSync(url("app/data/v6_1/detector.json")).size < 1e6);
  for (const [key, { series, out }] of Object.entries(F)) {
    const r = detect(series, spec); assert.deepEqual([r.alarms, r.hypotheses, r.state, r.stage, r.stops], [out.alarms, out.hypotheses, out.state, out.stage, out.stops], key);
    r.points.forEach((p, k) => { for (const c of ["expected", "lo", "hi", "residual", "score"]) { const a = p[c], b = out.points[c][k]; assert.ok(a === null || b === null ? a === b : Math.abs(a - b) < 1e-6, `${key} ${c} ${k}: ${a} ${b}`); } assert.equal(p.state, out.points.state[k], `${key} state ${k}`); });
  }
});
test("no look-ahead: rewriting every later value leaves earlier points and alarms alone", () => {
  for (const { series } of Object.values(F)) { const n = series.t.length >> 1, a = detect(series, spec), b = detect(edit(series, (v, k) => (k >= n ? Math.random() : v)), spec), T = series.t[n], early = (r) => [r.points.slice(0, n), r.alarms.filter((x) => x.t < T)]; assert.deepEqual(early(b), early(a)); }
});
test("a lost string is found, and named a missing share, never an electrical fault", () => {
  const { series } = F.ca_loss, day = series.t.findIndex((t) => t >= Date.UTC(2021, 3, 18) / 1000), r = detect(cutAt(series, day), spec); assert.ok(r.alarms.length); assert.ok(r.alarms[0].t >= Date.UTC(2021, 3, 15, 7) / 1000 && r.alarms[0].t < Date.UTC(2021, 3, 17) / 1000); assert.equal(names(r)[0], "string_loss"); assert.ok(!names(r).some((x) => ELECTRICAL.includes(x))); assert.equal(r.stage.damage_confirmed, false);
  assert.equal(detect(F.ca_healthy.series, spec).alarms.length, 0);
});
test("missing readings give no score and no alarm", () => {
  for (const { series } of Object.values(F)) { const r = detect(edit(series, () => null), spec); assert.equal(r.alarms.length, 0); assert.ok(r.points.every((p) => p.score === null)); }
  const holes = detect(edit(F.ca_healthy.series, (v, k, c) => (c === "y" && k % 3 === 0 ? null : v)), spec); assert.equal(holes.alarms.length, 0);
});
test("a site-wide stop is not blamed on this device", () => {
  const { series } = F.ca_healthy, noon = 300, all = edit(series, (v, k, c) => (k >= noon && (c === "y" || c === "ref") ? 0 : v)); const r = detect(all, spec); assert.equal(r.alarms.length, 0); assert.ok(r.points.slice(noon).some((p) => p.state === "common_cause"));
  const both = detect(edit(F.utfpr_past_days.series, (v, k, c) => (k >= 800 && ["y", "ref", "v", "i", "v_ref", "i_ref"].includes(c) ? 0 : v)), spec), t = F.utfpr_past_days.series.t[800]; assert.ok(!both.alarms.some((a) => a.t >= t)); assert.equal(both.state, "common_cause"); assert.equal(names(both)[0], "common_cause");
});
test("documented trials: resistance, open and short are named after the settling time, 'too soon' before it", () => {
  const s = F.utfpr_day16.series, at = (t) => detect(cutAt(s, s.t.findIndex((x) => x >= t)), spec); assert.deepEqual([[1330781, 581], [1331663, 599], [1332871, 591]].map(([a, d]) => names(at(a + d - 60))[0]), ["series_resistance", "open_circuit", "short_circuit"]);
  assert.equal(names(at(1330781 + 180))[0], "unknown"); assert.equal(at(1330781 - 60).alarms.length, 0);
});
test("when the other string is opened, this string is not blamed", () => {
  const { series } = F.utfpr_reference_open, r = detect(series, spec); assert.ok(!r.alarms.some((a) => a.t >= 1157236 && a.t < 1157836)); const mid = detect(cutAt(series, series.t.findIndex((t) => t >= 1157700)), spec); assert.equal(mid.state, "reference_dead"); assert.equal(names(mid)[0], "unknown"); assert.equal(mid.stage.circuit_located, false);
  const flip = detect(cutAt(F.utfpr_string1.series, F.utfpr_string1.series.t.findIndex((t) => t >= 1158445 + 400)), spec); assert.equal(flip.state, "reference_suspect"); assert.ok(!flip.alarms.some((a) => a.t >= 1158445));
});
test("another cadence or a missing channel gives no electrical fault name", () => {
  const s = F.utfpr_day16.series; for (const x of [{ ...s, step: 60 }, { ...s, i_ref: null }, { ...s, v: null }]) assert.ok(!names(detect(x, spec)).some((k) => ELECTRICAL.includes(k)));
});
