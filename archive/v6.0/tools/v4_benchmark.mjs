// v4 benchmark runner. usage: node tools/v4_benchmark.mjs ca_2107 [limit]
// Reads data/work/v4/<site>_grid.f32 and results/v4/episodes_<site>.json (made by science/v4_prepare.py), runs the app's own selector and
// verdict on every returned stop episode, and writes results/v4/decisions_<site>.json. Reads no label: repeats are counted later in Python.
import { readFileSync, writeFileSync } from "node:fs";
import { METHODS, episodeInputs, VERSION } from "../app/src/v4/study.js";
const root = new URL("../", import.meta.url), site = process.argv[2] ?? "ca_2107", limit = Number(process.argv[3] ?? Infinity);
const model = JSON.parse(readFileSync(new URL("app/data/model_b.json", root)));
const { meta, episodes } = JSON.parse(readFileSync(new URL(`results/v4/episodes_${site}.json`, root)));
const buf = readFileSync(new URL(`data/work/v4/${site}_grid.f32`, root)), g = { A: new Float32Array(buf.buffer, buf.byteOffset, buf.byteLength / 4), units: meta.units, n: meta.n, t0: meta.t0 };
if (g.A.length !== g.units * g.n) throw new Error("grid size does not match the episode file");
export const W = [0.05, 0.1, 0.15, 0.2], NEAR = [1, 2, 3, 5], POWER = [0.05, 0.1, 0.2];
const methods = { app: METHODS.app, ref: METHODS.ref, ...Object.fromEntries(W.map((w) => [`fixed${w}`, METHODS.fixed(w)])), ...Object.fromEntries(NEAR.flatMap((n) => POWER.map((p) => [`free${n}_${p}`, METHODS.free(n, p)]))) };
const out = [], t0 = Date.now();
for (const ep of episodes.filter((e) => e.restart !== null).slice(0, limit)) {
  const inp = episodeInputs(g, ep, site), r = { id: ep.id, now: inp.now };
  for (const [k, f] of Object.entries(methods)) { const x = f(inp, model); r[k] = { sim: x.sim, app: x.app, close_t: x.close_t, reads: x.trace.reads, why: x.trace.why }; }
  out.push(r); if (out.length % 200 === 0) console.error(out.length, ((Date.now() - t0) / 1000).toFixed(0) + "s");
}
writeFileSync(new URL(`results/v4/decisions_${site}.json`, root), JSON.stringify({ version: VERSION, site, episodes: out.length, methods: Object.keys(methods), decisions: out }));
console.log(site, out.length, "episodes", ((Date.now() - t0) / 1000).toFixed(0) + "s");
