import { readFileSync } from "node:fs";
import { buildSeries } from "../app/src/lib/series.js";
import { finish } from "../app/src/cases.js";
import { SITES } from "../app/src/lib/sites.js";
const read = (p) => JSON.parse(readFileSync(new URL("../" + p, import.meta.url)));
const model = read("app/data/model_b.json");
export function open(id) {
  const d = read(`app/data/cases/${id}.json`), w = d.week, site = SITES[d.site];
  return finish({ ...d, evaluation: true }, buildSeries({ t0: w.t0, step: w.step, P: w.P, y: w.y, beam: w.beam_model ?? w.brightness, beamLo: w.beam_model_lo ?? w.brightness, site, tz: d.tz, model }));
}
