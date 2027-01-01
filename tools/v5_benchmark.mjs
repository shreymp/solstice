// v5 benchmark runner. usage: node tools/v5_benchmark.mjs ca_2107 [--def site] [--tag name] [--rules '{"stopLevel":0.05}'] [--only a,b]
// Runs the browser's own engine on every returned stop episode, split over CPU cores. Reads no label. Writes results/v5/decisions_<tag>.json
import { readFileSync, writeFileSync } from "node:fs";
import { availableParallelism } from "node:os";
import { isMainThread, parentPort, Worker, workerData } from "node:worker_threads";
import { episodeInputs } from "../app/src/v4/study.js";
import { RULES, VERSION } from "../app/src/v5/engine.js";
import { ADD, bench, EXPOSURE, PLAIN, SELECTORS } from "../app/src/v5/methods.js";
const root = new URL("../", import.meta.url), json = (p) => JSON.parse(readFileSync(new URL(p, root)));

export function openGrid(site, file) { const { meta, episodes } = json(file), b = readFileSync(new URL(`data/work/v4/${site}_grid.f32`, root)); return { g: { A: new Float32Array(b.buffer, b.byteOffset, b.byteLength / 4), units: meta.units, n: meta.n, t0: meta.t0 }, episodes }; }
/** Sixth-brightest other inverter at each interval: still a working reference when most neighbours have stopped too. */
export function siteReference(g, unit, a, n) { return Array.from({ length: n }, (_, k) => { const v = []; for (let j = 0; j < g.units; j++) { const x = g.A[(a + k) * g.units + j]; if (j !== unit && Number.isFinite(x)) v.push(x); } return v.length >= 6 ? v.sort((p, q) => q - p)[5] : NaN; }); }
export const pastOf = (episodes, ep, t0) => episodes.filter((e) => e.unit === ep.unit && e.first_stop < ep.first_stop).map((e) => ({ alert: t0 + (e.alert + 1) * 300, doc: e.doc_end === null ? NaN : t0 + e.doc_end * 300 }));
const VARIANTS = [["", {}], ["|nocheck", { check: false }], ["|one", { passes: 1 }], ["|loss", { loss: true }]];
const wants = (sel, v) => v === "" || (v === "|one" ? !/^match/.test(sel) : v === "|loss" ? /^match/.test(sel) : true);
export function names(only) {
  const all = [...PLAIN.flatMap((k) => [[`W${k}`, "", {}], [`W${k}`, "|nocheck", { check: false }]]), ...EXPOSURE.map((e) => [`E+e${e}`, "", {}]), ...SELECTORS.flatMap((s) => VARIANTS.filter(([v]) => wants(s, v)).flatMap(([v, o]) => ADD.filter(([a]) => v !== "|nocheck" || a === "" || a === "+e60").map(([a]) => [s + a, v, o])))];
  return only ? all.filter(([n, v]) => only.includes(n + v)) : all;
}

if (!isMainThread) {
  const { site, file, shard, of, def, rules, only } = workerData, { g, episodes } = openGrid(site, file), needModel = !only || only.some((x) => x.startsWith("learned")), model = needModel ? json("app/data/model_b.json") : null, list = names(only), out = [];
  episodes.filter((e) => e.restart !== null).forEach((ep, k) => {
    if (k % of !== shard) return;
    const inp = episodeInputs(g, ep, site), a = Math.max(0, ep.first_stop - 12), b = bench(inp, model, { rules: { ...RULES, ...rules }, wide: def === "site" ? siteReference(g, ep.unit, a, inp.y.length) : null, past: pastOf(episodes, ep, g.t0) });
    const E = b.run("E+e900", { check: false });
    out.push({ k, id: ep.id, off: a, level: b.F.level, rows: list.map(([n, , o]) => { const r = b.run(n, o); return [r.action[0], r.index + a, r.code, r.exposure.got, r.exposure.days]; }), cover: E.coverage });
  });
  parentPort.postMessage(out);
} else if (process.argv[1]?.endsWith("v5_benchmark.mjs")) {
  const arg = (k) => { const i = process.argv.indexOf("--" + k); return i > 0 ? process.argv[i + 1] : undefined; }, site = process.argv[2] ?? "ca_2107", def = arg("def") ?? "peers", tag = arg("tag") ?? site, only = arg("only")?.split(","), rules = JSON.parse(arg("rules") ?? "{}"), file = arg("episodes") ?? `results/v4/episodes_${site}.json`;
  const of = Number(arg("cores") ?? Math.max(1, Math.min(12, availableParallelism() - 4))), t0 = Date.now();
  const parts = await Promise.all(Array.from({ length: of }, (_, shard) => new Promise((yes, no) => { const w = new Worker(new URL(import.meta.url), { workerData: { site, file, shard, of, def, rules, only } }); w.on("message", yes); w.on("error", no); })));
  const rows = parts.flat().sort((p, q) => p.k - q.k).map(({ k, ...r }) => r);
  writeFileSync(new URL(`results/v5/decisions_${tag}.json`, root), JSON.stringify({ version: VERSION, site, definition: def, rules: { ...RULES, ...rules }, episodes: rows.length, methods: names(only).map(([n, v]) => n + v), columns: ["action", "index", "code", "exposure_min", "exposure_days"], decisions: rows }));
  console.log(tag, rows.length, "episodes", names(only).length, "methods", ((Date.now() - t0) / 1000).toFixed(0) + "s");
}
