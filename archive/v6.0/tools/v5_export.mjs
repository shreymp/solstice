// Writes the measured cases the v5 pages open: app/data/v5/cases/*.json and app/data/v5/queue.json. usage: node tools/v5_export.mjs
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { episodeInputs } from "../app/src/v4/study.js";
import { peersOf } from "../app/src/lib/expected.js";
import { bench } from "../app/src/v5/methods.js";
import { openGrid, pastOf, siteReference } from "./v5_benchmark.mjs";
const root = new URL("../", import.meta.url), json = (p) => JSON.parse(readFileSync(new URL(p, root))), { g, episodes } = openGrid("ca_2107", "results/v4/episodes_ca_2107.json"), model = json("app/data/model_b.json"), by = new Map(episodes.map((e) => [e.id, e]));
mkdirSync(new URL("app/data/v5/cases/", root), { recursive: true });
const r5 = (a) => a.map((v) => (Number.isFinite(v) ? Math.round(v * 1e5) / 1e5 : null)), T = (i) => g.t0 + i * 300, at = (i, j) => g.A[i * g.units + j];
const med = (i, u) => { const v = peersOf(u, g.units).map((j) => at(i, j)).filter(Number.isFinite).sort((a, b) => a - b), h = v.length >> 1; return v.length < 3 ? NaN : v.length % 2 ? v[h] : (v[h - 1] + v[h]) / 2; };
const low = (i, u) => i >= 0 && at(i, u) < 0.02 && med(i, u) >= 0.3, isStop = (i, u) => low(i, u) && low(i - 1, u) && low(i - 2, u) && !low(i - 3, u);
/** Other inverters whose stop began within 15 minutes of this one. */
const together = (first, u) => { const out = []; for (let j = 0; j < g.units; j++) if (j !== u) for (let i = first - 1; i <= first + 5; i++) if (isStop(i, j)) { out.push(j + 1); break; } return out; };
const bright = (u, a, b) => { let n = 0; for (let i = Math.max(0, a); i < b; i++) if (med(i, u) >= 0.3 && Number.isFinite(at(i, u))) n++; return n / 12; };

function write(key, id) {
  const ep = by.get(id), inp = episodeInputs(g, ep, "ca_2107"), a = (inp.t0 - g.t0) / 300, stops = [];
  for (let i = ep.clear; i < ep.clear + 14 * 288; i++) if (isStop(i, ep.unit)) stops.push({ t: T(i + 1), with: together(i - 2, ep.unit) });
  // Stops the neighbour yardstick cannot see, because most neighbours were down too. Judged against the sixth-brightest other inverter.
  const ref = siteReference(g, ep.unit, ep.clear, 8 * 288), dark = (k) => k >= 0 && at(ep.clear + k, ep.unit) < 0.02 && ref[k] >= 0.3, hidden = []; for (let k = 2; k < ref.length; k++) if (dark(k) && dark(k - 1) && dark(k - 2) && !dark(k - 3) && !low(ep.clear + k, ep.unit)) hidden.push(T(ep.clear + k + 1));
  const rec = { key, id, site: "ca_2107", unit: ep.unit + 1, kw: 37.2, t0: inp.t0, step: 300, peers: peersOf(ep.unit, g.units).map((j) => j + 1), P: inp.P.map(r5), y: r5(inp.y), beam: r5(inp.beam), now: inp.now, from: inp.from, past: pastOf(episodes, ep, g.t0).filter((e) => Number.isFinite(e.doc)), stopped_with: together(ep.first_stop, ep.unit), bright_hours_90d: Math.round(bright(ep.unit, ep.clear - 90 * 288, ep.clear)), stops_after: stops, hidden_stops: hidden, offset: a };
  writeFileSync(new URL(`app/data/v5/cases/${key}.json`, root), JSON.stringify(rec)); return rec;
}
const D = json("results/v5/decisions_ca_2107.json"), lab = readFileSync(new URL("results/v4/episodes_labeled_ca.csv", root), "utf8").trim().split("\n").map((l) => l.split(",")), iB = lab[0].indexOf("block"), test = new Set(lab.slice(1).filter((r) => r[iB] === "test").map((r) => r[0])), k = D.methods.indexOf("W5");
// Chosen by rule: the first of the 434, by date, that the five-day watch would close and that stopped again within seven days.
const miss = D.decisions.filter((d) => test.has(d.id) && d.rows[k][0] === "c").sort((p, q) => by.get(p.id).clear - by.get(q.id).clear).find((d) => { const u = by.get(d.id).unit, c = d.rows[k][1]; for (let i = c; i < c + 2016; i++) if (isStop(i, u)) return true; return false; });
write("march", "ca_2107:2:461220"); write("may", "ca_2107:0:477995"); write("miss", miss.id); console.log("miss", miss.id, new Date(T(by.get(miss.id).clear) * 1000).toISOString());

// One real Monday: 22 August 2022, 08:00 Pacific. The latest stop on every inverter with an alert that cleared in the seven days before.
const session = Date.UTC(2022, 7, 22, 15) / 1000, iT = (session - g.t0) / 300, open = episodes.filter((e) => e.clear !== null && test.has(e.id) && e.clear <= iT && e.clear > iT - 2016), rows = [];
for (const u of [...new Set(open.map((e) => e.unit))].sort((a, b) => a - b)) {
  const mine = open.filter((e) => e.unit === u).sort((p, q) => p.clear - q.clear), last = mine.at(-1), key = `queue-${u + 1}`, rec = write(key, last.id);
  rows.push({ key, id: last.id, unit: u + 1, opened: T(mine[0].alert + 1), stops_in_ticket: mine.length, alert: T(last.alert + 1), clear: rec.now, stopped_with: rec.stopped_with });
}
writeFileSync(new URL("app/data/v5/queue.json", root), JSON.stringify({ session, picked: "Of the Mondays in the study with at least six inverters open and two ready to close, this is one of two. It was picked because its tickets ended differently.", tickets: rows }, null, 1));
for (const r of ["march", "may", "miss", ...rows.map((x) => x.key)]) { const c = json(`app/data/v5/cases/${r}.json`), b = bench({ ...c, beamLo: c.beam, tz: "America/Los_Angeles", site: (await import("../app/src/lib/sites.js")).SITES.ca_2107, P: c.P, y: c.y }, model, { past: c.past }), show = (n) => { const x = b.run(n); return `${n} ${x.action}/${x.code} d${((x.t - c.now) / 86400).toFixed(2)}`; }; console.log(r, "inv", c.unit, "|", show("W5"), "|", show("learned"), "|", show("fixed0.15+e60"), "| hist", c.past.filter((p) => p.doc > c.now - 30 * 86400 && p.doc <= c.now).length, "bright", c.bright_hours_90d, "with", c.stopped_with.join(","), "| hidden", c.hidden_stops.map((t) => ((t - c.now) / 86400).toFixed(2)).slice(0, 6).join(" "), "| later stops", c.stops_after.map((s) => ((s.t - c.now) / 86400).toFixed(2)).slice(0, 5).join(" ")); }
