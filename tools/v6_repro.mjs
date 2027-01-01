// v6 audit: runs the UNCHANGED v5 engine on the partial-loss alerts with other light estimates, other bands and simpler rivals. Reads no label.
// usage: node tools/v6_repro.mjs    needs data/work/v5 and data/work/v6_1/eval/free (science/v6/eval_audit.py prepare)
import { readFileSync, writeFileSync } from "node:fs";
import { ADOPTED, bench, kindOf } from "../app/src/v5/methods.js";
import { facts, lossSeen, retests, watch } from "../app/src/v5/engine.js";
import { peersOf } from "../app/src/lib/expected.js";
import { evidence, windows } from "../app/src/lib/policy.js";
import { SITES } from "../app/src/lib/sites.js";
import { appSeries, brightness, column, controlSeries, GEOM, LOOKBACK } from "../app/src/v4/study.js";

const root = new URL("../", import.meta.url), read = (p) => JSON.parse(readFileSync(new URL(p, root))), model = read("app/data/model_b.json");
const f32 = (p) => { const b = readFileSync(new URL(p, root)); return new Float32Array(b.buffer, b.byteOffset, b.byteLength / 4); };
const geom = { ca_2107: GEOM.ca_2107, md_canopy: { tilt: 5, azimuth: 180 } };                       // science/benchmark.py canopy_beam
// W6 and W7 with the loss check were added after the first scores: is the model needed at all, or only the seven days? Post hoc.
const BANDS = ["learned", "fixed0.005", "fixed0.01", "fixed0.02", "fixed0.03", "fixed0.05"], FREE = ["W0", "W1", "W2", "W3", "W5", "W0|loss", "W1|loss", "W2|loss", "W3|loss", "W5|loss", "W6|loss", "W7|loss", "match2_0.1", "match5_0.2"];
/** Retests at the first bright half hour of each day instead of the four checks: selection logic removed. */
const bright = (s, method) => { const q = s.t.map((t, i) => t >= s.now && s.good0[i] && s.m[i] >= 0.5); return { ev: evidence(s, s.from, s.now), tests: [], q, windows: windows(q, s.day), method }; };

const out = {};
for (const [set, dir] of [["v5 alerts", "data/work/v5"], ["alerts without any model", "data/work/v6_1/eval/free"]]) for (const key of ["md_canopy", "ca_2107"]) {
  const { meta, episodes } = read(`${dir}/${key}_episodes.json`), g = { A: f32(`${dir}/${key}_grid.f32`), units: meta.units, n: meta.n, t0: meta.t0 }, old = f32(`data/work/v5/${key}_beam.f32`), oldLo = f32(`data/work/v5/${key}_beam_lo.f32`), site = SITES[key], D = {};
  const oldName = key === "ca_2107" ? "full-record brightness" : "Model A";
  for (const e of episodes) {
    const a = Math.max(0, e.first_stop - 12), b = Math.min(g.n, e.clear + 2016 + 24), c0 = Math.max(0, e.clear - LOOKBACK), peers = peersOf(e.unit, g.units), cut = (x) => Array.from(x.subarray(a, b)), Pwin = peers.map((j) => column(g, j, a, b));
    const base = { t0: g.t0 + a * 300, step: 300, P: Pwin, y: column(g, e.unit, a, b), site, tz: site.tz, now: g.t0 + e.clear * 300, from: g.t0 + e.first_stop * 300 };
    const past = brightness({ Pwin, twin: Array.from({ length: b - a }, (_, i) => base.t0 + i * 300), Plook: peers.map((j) => column(g, j, c0, e.clear)), tlook: Array.from({ length: e.clear - c0 }, (_, i) => g.t0 + (c0 + i) * 300), site, geom: geom[key] });
    const row = {}, put = (n, r, rt) => { row[n] = [r.action, r.index + a, r.code, (rt?.all ?? []).filter((w) => w.end < r.index).map((w) => [w.end + a, w.verdict])]; };
    for (const [light, beam, lo] of [[oldName, cut(old), cut(oldLo)], ["past peer brightness", past, past]]) {
      const B = bench({ ...base, beam, beamLo: lo }, model); for (const n of BANDS) put(`${n} @ ${light}`, B.run(n), B.rt(n, 2));
      if (light !== oldName) continue;                                                             // the rest never uses light
      for (const n of FREE) put(n, B.run(n.replace("|loss", ""), { loss: n.endsWith("|loss") }));
      row.kind = kindOf(B.F); put("app router", B.run(ADOPTED[row.kind]));
      const app = appSeries({ ...base, beam, beamLo: lo }, model), c = controlSeries({ ...base, beam, beamLo: lo }), F = facts(c);
      const r1 = retests(c, bright(c, "match")), r2 = retests(app, bright(app, "si")); put("bright-light check", watch(c, F, { rt: r1 }), r1); put("learned, selection removed", watch(app, F, { rt: r2 }), r2);
      const st = F.stop.slice(F.f0, F.c0).map((v, i) => (v ? i + F.f0 + a : -1)).filter((i) => i >= 0), ev = evidence(c, c.from, c.now); row.mix = { stops: st, evidence: ev.length, evidence_full_stop: ev.filter((x) => x.loss > 0.95).length, loss: ev.length ? ev.map((x) => x.loss).sort((x, y) => x - y)[ev.length >> 1] : null };
    }
    D[e.id] = row;
  }
  (out[set] ??= {})[key] = D;
}
writeFileSync(new URL("data/work/v6_1/eval/repro_decisions.json", root), JSON.stringify(out)); console.log(Object.entries(out).map(([s, o]) => `${s}: ${Object.entries(o).map(([k, v]) => `${k} ${Object.keys(v).length}`)}`).join("; "));
