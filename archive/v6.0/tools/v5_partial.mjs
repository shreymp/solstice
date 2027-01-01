// Runs the v5 engine on the Maryland shadow and California string alerts prepared by science/v5_partial.py. Reads no label.
import { readFileSync, writeFileSync } from "node:fs";
import { bench } from "../app/src/v5/methods.js";
import { peersOf } from "../app/src/lib/expected.js";
import { SITES } from "../app/src/lib/sites.js";
import { column } from "../app/src/v4/study.js";
const root = new URL("../", import.meta.url), model = JSON.parse(readFileSync(new URL("app/data/model_b.json", root))), modelCA = JSON.parse(readFileSync(new URL("data/work/v5/model_b_only_ca.json", root))), out = {};
const f32 = (p) => { const b = readFileSync(new URL(`data/work/v5/${p}.f32`, root)); return new Float32Array(b.buffer, b.byteOffset, b.byteLength / 4); };
const plain = [1, 2, 3, 5], RUNS = [...plain.map((k) => [`W${k}`, {}]), ...plain.map((k) => [`W${k}`, { loss: true }]), ["match2_0.1", {}], ["match5_0.2", {}], ["fixed0.02", {}], ["fixed0.03", {}], ["fixed0.05", {}], ["fixed0.1", {}], ["fixed0.15", {}], ["fixed0.15+e60", {}], ["learned", {}], ["learned", { passes: 1 }], ["fixed0.05", { passes: 1 }], ["learned+e60", {}], ["learned", { ca: true }]];
for (const key of ["md_canopy", "ca_2107"]) {
  const { meta, episodes } = JSON.parse(readFileSync(new URL(`data/work/v5/${key}_episodes.json`, root))), g = { A: f32(`${key}_grid`), units: meta.units, n: meta.n, t0: meta.t0 }, beam = f32(`${key}_beam`), beamLo = f32(`${key}_beam_lo`), site = SITES[key], decisions = {};
  for (const e of episodes) {
    const a = Math.max(0, e.first_stop - 12), b = Math.min(g.n, e.clear + 2016 + 24), cut = (x) => Array.from(x.subarray(a, b));
    const inp = { t0: g.t0 + a * 300, step: 300, P: peersOf(e.unit, g.units).map((j) => column(g, j, a, b)), y: column(g, e.unit, a, b), beam: cut(beam), beamLo: cut(beamLo), site, tz: site.tz, now: g.t0 + e.clear * 300, from: g.t0 + e.first_stop * 300 };
    const B = bench(inp, model), C = bench(inp, modelCA); decisions[e.id] = RUNS.map(([n, o]) => { const r = (o.ca ? C : B).run(n, o); return [r.action[0], r.index + a, r.code]; });
  }
  out[key] = { methods: RUNS.map(([n, o]) => n + (o.loss ? "|loss" : "") + (o.passes ? "|one" : "") + (o.ca ? "|california-only model" : "")), decisions };
}
writeFileSync(new URL("results/v5/partial_decisions.json", root), JSON.stringify(out)); console.log(Object.entries(out).map(([k, v]) => k + " " + Object.keys(v.decisions).length).join(", "));
