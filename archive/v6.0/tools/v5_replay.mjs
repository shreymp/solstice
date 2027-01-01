// Rebuild an exported v5 record from its case file and compare every field. usage: node tools/v5_replay.mjs record.json
import { readFileSync } from "node:fs";
import { DEMO, make } from "../app/src/v5/data.js";
import { buildV5 } from "../app/src/v5/record.js";
const app = (p) => JSON.parse(readFileSync(new URL(`../app/${p}`, import.meta.url), "utf8"));
export const CASE_KEYS = [...DEMO.map((d) => d.key), ...app("data/v5/queue.json").tickets.map((t) => t.key)];
export function openCase(key) {
  const model = app("data/model_b.json"); if (key !== "shadow") return make({ ...app(`data/v5/cases/${key}.json`) }, model);
  const d = app("data/cases/md-shadow.json"), w = d.week, q = w.step; return make({ key, id: "md-shadow", site: d.site, unit: d.circuit, kw: null, t0: w.t0, step: q, P: w.P, y: w.y, peers: w.peers, beam: w.beam_model, beamLo: w.beam_model_lo, now: Math.ceil(d.pause / q) * q, from: Math.floor((d.from ?? d.t[0]) / q) * q, past: null, stopped_with: null, stops_after: [], bright_hours_90d: null }, model);
}
/** Names of the fields that differ. Empty means reproduced. */
export function replay5(rec) {
  if (!CASE_KEYS.includes(rec.case_key)) return ["case_key"];
  const v = openCase(rec.case_key), upTo = Math.round((Date.parse(rec.evidence_until) / 1000 - v.s.t[0]) / v.s.step), now = JSON.parse(JSON.stringify(buildV5(v, upTo, rec.human_decision)));
  return Object.keys({ ...rec, ...now }).filter((k) => JSON.stringify(rec[k]) !== JSON.stringify(now[k]));
}
if (process.argv[1]?.endsWith("v5_replay.mjs")) {
  if (!process.argv[2]) { console.error("usage: node tools/v5_replay.mjs record.json"); process.exit(2); }
  const rec = JSON.parse(readFileSync(process.argv[2], "utf8")), bad = replay5(rec); console.log(bad.length ? `NOT reproduced. Different: ${bad.join(", ")}` : `Reproduced: ${rec.recommendation.title ?? "still watching"}`); process.exit(bad.length ? 1 : 0);
}
