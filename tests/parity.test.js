// The browser must give Python's answers on real weeks of data.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { buildSeries } from "../app/src/lib/series.js";
import { plan, watch, windows } from "../app/src/lib/policy.js";
import { SITES } from "../app/src/lib/sites.js";
const read = (p) => JSON.parse(readFileSync(new URL("../" + p, import.meta.url)));
const G = read("tests/golden.json"), model = read("app/data/model_b.json");

export function seriesOf(id) {
  const c = read(`app/data/cases/${id}.json`), w = c.week, s = SITES[c.site];
  return [c, buildSeries({ t0: w.t0, step: w.step, P: w.P, y: w.y, beam: w.beam_model ?? w.brightness, beamLo: w.beam_model_lo ?? w.brightness, site: s, tz: s.tz, model })];
}

for (const id of Object.keys(G)) {
  const g = G[id], [, s] = seriesOf(id);
  test(`${id}: sun position and expected range match Python`, () => {
    let worst = 0, n = 0;
    for (let i = 0; i < g.lo.length; i++) {
      assert.ok(Math.abs(s.el[i + 8] - g.el[i]) < 0.002);
      if (g.lo[i] === null || !Number.isFinite(s.lo[i + 8])) continue;
      worst = Math.max(worst, Math.abs(s.lo[i + 8] - g.lo[i]), Math.abs(s.hi[i + 8] - g.hi[i])); n++;
    }
    assert.ok(n > 500, `only ${n} intervals compared`);
    assert.ok(worst < 0.004, `worst gap ${worst}`);
  });
  test(`${id}: the same retests and the same verdicts`, () => {
    for (const [m, name] of [["si", "CloudProbe combined"], ["match", "simple matching"]]) {
      const w = watch(s, g.evidence_from, g.start, m);
      assert.deepEqual(w.log.map((x) => [s.t[x.end] + 300, x.verdict]), g.tests[name], `${id} ${name}`);
      assert.equal(w.close === null ? null : s.t[w.close] + 300, g.close[name]);
    }
  });
  test(`${id}: changing every later target reading leaves the plan unchanged`, () => {
    const a = plan(s, g.evidence_from, g.start), b = plan({ ...s, y: s.y.map((v, i) => (s.t[i] >= g.start ? Math.random() * 2 : v)), good: s.good.map((v, i) => (s.t[i] >= g.start ? Math.random() > 0.5 : v)) }, g.evidence_from, g.start);
    assert.deepEqual(a.windows, b.windows); assert.deepEqual(a.tests, b.tests);
  });
}
