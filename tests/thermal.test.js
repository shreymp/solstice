// The thermal check: the browser network matches the trained one, boxes land on the hot spot, and every pair of evidence has an answer.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { classify, combine, electricalOf, findHot, inspect, NAMES, resize } from "../app/src/lib/thermal.js";
const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), "utf8")), model = read("../app/data/thermal/model.json"), fixture = read("thermal_fixture.json");
const block = (w, h, base, spots) => Float64Array.from({ length: w * h }, (_, i) => { const x = i % w, y = Math.floor(i / w); return spots.find(([a, b, c, d]) => x >= a && x < c && y >= b && y < d)?.[4] ?? base + ((x * 7 + y * 3) % 5); });

test("the browser gives the trained network's scores", () => {
  for (const { pixels, p } of fixture) Object.values(classify(pixels, model)).forEach((v, i) => assert.ok(Math.abs(v - p[i]) < 1e-3, `${v} ${p[i]}`));
  assert.ok(model.classes.every((c) => NAMES[c]));
});
test("resizing keeps a photo that is already the right size, and averages a larger one", () => {
  assert.deepEqual([...resize([1, 2, 3, 4], 2, [0, 0, 2, 2], 2, 2)], [1, 2, 3, 4]); assert.deepEqual([...resize([1, 2, 3, 4], 2, [0, 0, 2, 2], 1, 1)], [2.5]);
});
test("a hot spot is boxed where it is, a speck and a flat block are not", () => {
  assert.deepEqual(findHot(block(60, 100, 80, [[10, 20, 22, 30, 200]]), 60, 100), [[10, 20, 22, 30]]);
  assert.deepEqual(findHot(block(60, 100, 80, [[5, 5, 6, 6, 250]]), 60, 100), []); assert.deepEqual(findHot(block(60, 100, 80, []), 60, 100), []);
});
test("a flat photo cannot be judged, and one module hotter than the rest is never called normal", () => {
  assert.equal(inspect(block(96, 80, 100, []), 96, 80, 4, 2, model).state, "uncertain");
  const r = inspect(block(96, 80, 90, [[24, 0, 48, 40, 200]]), 96, 80, 4, 2, model); assert.equal(r.modules.length, 8); assert.notEqual(r.modules[1].kind, "normal"); assert.equal(r.state, "abnormal");
});
test("a clear hot spot is marked even when the model passes the module, and one on the edge is not proof", () => {
  const passes = { ...model, w1: model.w1.map((r) => r.map(() => 0)), w2: model.w2.map((r) => r.map(() => 0)), b2: [9, 0, 0, 0, 0] }, kind = (spot) => inspect(block(60, 100, 80, [spot]), 60, 100, 1, 1, passes).modules[0].kind;
  assert.equal(kind([10, 20, 22, 30, 200]), "spot"); assert.equal(kind([0, 20, 12, 30, 200]), "normal");
});
test("weak marks alone leave the photo uncertain, a strong one makes it abnormal", () => {
  const flat = { ...model, w1: model.w1.map((r) => r.map(() => 0)), w2: model.w2.map((r) => r.map(() => 0)) }, see = (b2) => inspect(block(48, 80, 80, [[0, 0, 20, 20, 110]]), 48, 80, 1, 1, { ...flat, b2 });
  const weak = see([0, 1, 0, 0, 0]); assert.equal(weak.state, "uncertain"); assert.equal(weak.modules[0].kind, "cell"); assert.equal(see([0, 9, 0, 0, 0]).state, "abnormal"); assert.equal(see([9, 0, 0, 0, 0]).state, "normal");
});
test("the combined table", () => {
  assert.equal(combine("normal", "normal"), "No anomaly observed"); assert.equal(combine("abnormal", "normal"), "Investigate environmental or electrical causes"); assert.equal(combine("normal", "abnormal"), "Possible localized issue");
  assert.equal(combine("abnormal", "abnormal"), "Higher-priority inspection"); assert.equal(combine("uncertain", "abnormal"), "Additional measurements recommended");
  for (const e of ["normal", "abnormal", "uncertain"]) for (const t of ["normal", "abnormal", "uncertain"]) assert.ok(combine(e, t));
});
test("a detector that could not judge is uncertain, never normal", () => {
  const d = (state, abnormal_output = false) => electricalOf({ state, stage: { abnormal_output } });
  assert.deepEqual(["watching", "loss", "stopped", "reference_suspect", "missing", "dark", "warming_up", "clipped"].map((s) => d(s)), ["normal", "abnormal", "abnormal", ...Array(5).fill("uncertain")]); assert.equal(d("common_cause", true), "abnormal");
});
