// Recompute an exported record from its source and compare every field.
// usage: node tools/replay.mjs record.json [original.csv]
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { CASES, finish } from "../app/src/cases.js";
import { buildSeries } from "../app/src/lib/series.js";
import { parse, tidy, toCase } from "../app/src/lib/csv.js";
import { SITES } from "../app/src/lib/sites.js";
import { buildRecord } from "../app/src/record.js";
const app = (p) => JSON.parse(readFileSync(new URL(`../app/${p}`, import.meta.url), "utf8"));

/** Returns the names of the fields that differ. An empty list means the record was reproduced. */
export function replay(rec, csv) {
  const model = app("data/model_b.json"); let c;
  if (csv) {
    const sha = createHash("sha256").update(csv).digest("hex"); if (sha !== rec.source.file_sha256) return ["source.file_sha256"];
    const set = rec.settings, q = tidy(parse(csv.toString("utf8")), { ...set, lat: set.lat ?? NaN, lon: set.lon ?? NaN }), at = (n) => q.names.indexOf(n);
    const [d, s] = toCase(q, set, at(set.circuit), set.neighbors.map(at), set.alert, set.cleared, model);
    c = finish({ ...d, sha, anon: rec.case_id, settings: set }, s);
  } else {
    const d = app(rec.source.data.replace(/^app\//, "")), w = d.week, site = SITES[d.site];
    c = finish({ ...d, ...CASES.find((x) => x.id === d.id), siteInfo: site, evaluation: true, lightKind: w.beam_model ? "model" : "brightness", peers: w.peers }, buildSeries({ t0: w.t0, step: w.step, P: w.P, y: w.y, beam: w.beam_model ?? w.brightness, beamLo: w.beam_model_lo ?? w.brightness, site, tz: d.tz, model }));
  }
  c.method = rec.method.name.startsWith("SI") ? "si" : "match"; if (rec.locked_at) c.locked[c.method] = rec.locked_at;
  const now = JSON.parse(JSON.stringify(buildRecord(c)));
  return Object.keys({ ...rec, ...now }).filter((k) => JSON.stringify(rec[k]) !== JSON.stringify(now[k]));
}

if (process.argv[1] === new URL(import.meta.url).pathname || process.argv[1]?.endsWith("replay.mjs")) {
  const [, , file, csv] = process.argv; if (!file) { console.error("usage: node tools/replay.mjs record.json [original.csv]"); process.exit(2); }
  const rec = JSON.parse(readFileSync(file, "utf8")); if (rec.source.file_sha256 && !csv) { console.error("This record came from an operator's file. Give that CSV as the second argument."); process.exit(2); }
  const bad = replay(rec, csv && readFileSync(csv)); console.log(bad.length ? `NOT reproduced. Different: ${bad.join(", ")}` : `Reproduced: ${rec.finding}`); process.exit(bad.length ? 1 : 0);
}
