// Challenge 2 and 6: the browser engine on whole recordings. usage: node science/v6/challenge_app.mjs streams   (after challenge_causal.py prepare)
import { readFileSync, writeFileSync } from "node:fs";
import { detect } from "../../app/src/v6/lib/detect.js";
const D = new URL("../../data/work/v6_1/challenge/streams/", import.meta.url), spec = JSON.parse(readFileSync(new URL("../../app/data/v6_1/detector.json", import.meta.url))), { cols, streams } = JSON.parse(readFileSync(new URL("meta.json", D)));
const load = (m) => { const b = readFileSync(new URL(`${m.name}.f64`, D)), x = new Float64Array(b.buffer, b.byteOffset, b.byteLength / 8); return { step: m.step, ...Object.fromEntries(cols.map((c, j) => [c, Array.from(x.subarray(j * m.n, (j + 1) * m.n), (v) => (Number.isNaN(v) ? null : v))])) }; };
const alarms = {}, causal = [];
for (const m of streams) {
  const r = detect(load(m), spec); if (!m.base) { alarms[m.name] = r.alarms.map((a) => a.t); continue; }
  const a = detect(load(streams.find((x) => x.name === m.base)), spec), T = a.points[m.cut].t, pts = (q) => JSON.stringify(q.points.slice(0, m.cut)).length + ":" + q.points.slice(0, m.cut).every((p, i) => Object.keys(p).every((k) => p[k] === a.points[i][k])), al = (q) => q.alarms.filter((x) => x.t < T);
  causal.push({ stream: m.name, cut_row: m.cut, points_before_cut_identical: pts(r) === pts(a), alarms_before_cut: al(a).length, alarms_identical: JSON.stringify(al(a)) === JSON.stringify(al(r)), stops_identical: JSON.stringify(a.stops.filter((x) => x.t < T)) === JSON.stringify(r.stops.filter((x) => x.t < T)) }); console.log(causal.at(-1));
}
writeFileSync(new URL("js.json", D), JSON.stringify({ alarms, causal }));
