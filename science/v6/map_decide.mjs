// Which retest windows and which decision follow from each way of guessing visibility. Reads no label. Called by science/v6/map_decide.py.
// Same alerts, same +-0.02 band, same past brightness, same seven days, one look a day, two passes, same loss watch. Only the veto differs, and no trained band is used.
import { readFileSync, writeFileSync } from "node:fs";
import { retests } from "../../app/src/v5/engine.js";
import { pickRetest, VETO } from "../../app/src/v6/lib/visibility.js";
import { commitRetest, stateAt } from "../../app/src/v6/lib/recover.js";
import { band, inputs, site } from "./recover_engine.mjs";
const dir = new URL("../../data/work/v6_1/vis/", import.meta.url), S = site("ca_2107"), out = [];
for (const { id, unit, first_stop, clear, arms } of JSON.parse(readFileSync(new URL("map_shares.json", dir)))) {
  const { a, inp } = inputs(S, { id, unit, first_stop, clear }, { light: "past" }), s = band(inp, 0.02), free = pickRetest(s, null, null).plan;
  for (const [arm, x] of [["no map", null], ...Object.entries(arms)]) {
    const shares = x?.map((v) => (v === null ? NaN : v)); if (shares && shares.length !== s.t.length) throw new Error(`${id}: ${shares.length} shares for ${s.t.length} readings`);
    const o = shares ? { shares } : {}, p = pickRetest(s, null, null, o).plan, r = stateAt(s, commitRetest(s, null, o)), could = shares ? shares.filter((v, i) => free.q[i] && Number.isFinite(v)) : [];
    out.push({ id, arm, action: r.action, code: r.code, index: r.index + a, windows: p.windows.map((i) => i + a), looks: retests(s, p, 2).all.map((w) => w.verdict), readings_a_window_could_use: free.q.filter(Boolean).length, of_these_with_a_share: could.length, lowest_share: could.length ? Math.min(...could) : null, vetoed: p.vetoed });
  }
}
writeFileSync(new URL("map_engine.json", dir), JSON.stringify({ veto_under: VETO, rows: out }));
