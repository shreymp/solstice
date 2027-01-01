// Snapshots every number the slides show into video/data.js, using the app's own code, and stops if a claim in the script is no longer true.
// Run from the project folder: node video/extract.mjs [path to us-atlas/states-albers-10m.json]   (without the path, the saved map outline is kept)
import assert from "node:assert/strict";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
const root = new URL("../", import.meta.url), read = (p) => readFileSync(new URL(p, root), "utf8"), json = (p) => JSON.parse(read(p));
globalThis.fetch = async (p) => ({ ok: true, json: async () => json(`app/${p}`) });
const { openCase } = await import("../app/src/v6/data.js"), { loadCase } = await import("../app/src/cases.js"), { choose } = await import("../app/src/lib/decide.js"), { SITES } = await import("../app/src/lib/sites.js");
const r3 = (x) => (Number.isFinite(x) ? +x.toFixed(3) : null), pct = (x) => Math.round(100 * x);

// Brazil, recording A: when the fault went in, when it was flagged, when it was named.
const v = await openCase("a"), { c, s } = v, t0 = s.t[v.from], known = (k) => s.t[k] + s.step - t0;
const ks = Array.from({ length: v.to - v.from }, (_, i) => v.from + i), start = c.label.start;
const flag = v.at(v.seen(v.to - 1).alarms.find((a) => a.t + s.step > start).t), named = ks.find((k) => v.seen(k).hypotheses[0]?.name === "Added series resistance");
const brazil = { t: ks.map(known), y: ks.map((k) => r3(s.y[k])), ref: ks.map((k) => r3(s.ref[k])), start: start - t0, end: c.label.end - t0, flag: known(flag), named: known(named) };
assert.equal(brazil.flag - brazil.start, 99); assert.equal(v.when(t0 + brazil.start), "minute 10:01"); assert.equal(v.when(t0 + brazil.flag), "minute 11:40"); assert.equal(v.when(t0 + brazil.named), "minute 14:40");

// All 28 Brazil trials, and the California farm.
const ut = json("results/v6_1/challenge/utfpr.json").as_documented["8 percent"], sum = json("app/data/v6_1/summary.json"), rows = sum.questions.find((q) => q.id === "detect").table.rows, row = (n) => rows.find((r) => r[0].startsWith(n));
const kinds = Object.entries(ut.named).map(([k, o]) => ({ kind: k, n: Object.values(o).reduce((a, b) => a + b), right: o[k] }));
assert.deepEqual([ut.found, ut.of, ut.named_right], [28, 28, 27]); assert.equal(kinds.reduce((a, k) => a + k.n, 0), 28); assert.ok(Math.abs(ut.median_s - 95) <= 1);
assert.deepEqual([row("v6, strict")[1], row("v6, strict")[3], row("Ordinary")[1], row("Ordinary")[3]], ["19 of 19", "22 of 17,093", "19 of 19", "1,462 of 17,093"]);
const look = Object.fromEntries(sum.questions.find((q) => q.id === "timing").table.rows.map((r) => [r[0], r[1]])); assert.equal(look["v6 picks"], "90%"); assert.equal(look["Random time"], "18%");

// Maryland, March 9, 2018: the cloud, then the week after it.
const m = await loadCase("md-shadow"), w = m.s, plan = m.plan(), res = m.result(), hm = (t) => m.clock(t);
assert.deepEqual([pct(m.ratio[2]), pct(m.ratio[m.k]), pct(m.ratio[m.end])], [56, 101, 68]); assert.equal(res.outcome, "recurred"); assert.equal(plan.windows.length, 3);
const scrambled = choose({ ...w, y: w.y.map((y, i) => (w.t[i] >= w.now ? Math.random() * 2 : y)) }); assert.deepEqual(scrambled.windows, plan.windows);   // the times do not depend on the hidden readings
const first = res.reads[0], mean = (a) => a.slice(first.from, first.end + 1).reduce((x, y) => x + y), back = pct(mean(w.y) / mean(w.m)); assert.equal(back, 70); assert.equal(`${hm(w.t[first.from])} ${hm(w.t[first.end] + w.step)}`.replace(/\s/g, " "), "3:30 PM 4:00 PM");
const slot = (t) => (((t - w.t[0]) % 86400) + 86400) % 86400, day = w.t.map((_, i) => i).filter((i) => slot(w.t[i]) >= 7 * 3600 && slot(w.t[i]) < 18 * 3600 && w.t[i] < w.t[0] + 8 * 86400), idx = (t) => day.findIndex((i) => w.t[i] >= t);
const maryland = {
  cloud: { t: m.t.map((t) => hm(t).replace(/\s/g, " ")), ratio: m.ratio, kw: m.kw, peer: m.peer_kw, beam: m.light.beam, k: m.k },
  week: { y: day.map((i) => r3(w.y[i])), m: day.map((i) => r3(w.m[i])), days: day.map((i, j) => (j === 0 || w.day[i] !== w.day[day[j - 1]] ? [j, m.date(w.t[i])] : null)).filter(Boolean), now: idx(w.now), back,
    // Sun share: measured by NIST's tracking instrument, and estimated by Model A. Only where the neighbors make at least 8%, so dawn and dusk noise is out.
    beam: day.map((i) => (w.m[i] >= 0.08 ? r3(m.beamMeasured[i]) : null)), est: day.map((i) => (w.m[i] >= 0.08 ? r3(w.beam[i]) : null)),
    windows: plan.windows.map((e, j) => ({ from: j ? idx(w.t[e - 5]) : idx(w.t[first.from]), to: idx(w.t[e]) })) },
};

// A few rows of an ordinary monitoring file, near midday.
const csv = read("app/data/v6_1/samples/sample.csv").trim().split("\n"), at = csv.findIndex((l) => l.split(",").slice(1).every((x) => +x > 20));
const file = { head: csv[0].split(",").slice(0, 6), rows: csv.slice(at, at + 9).map((l) => l.split(",").slice(0, 6)) }; assert.ok(at > 0);

// United States outline (U.S. Census Bureau, through the us-atlas package), thinned. Albers projection, 975 by 610.
const out = new URL("data.js", import.meta.url); let map = existsSync(out) ? (await import(out)).default.map : null;
if (process.argv[2]) {
  const T = JSON.parse(readFileSync(process.argv[2], "utf8")), { scale: k, translate: b } = T.transform;
  const thin = (p, tol) => { if (p.length < 3) return p; const [a, z] = [p[0], p.at(-1)], dx = z[0] - a[0], dy = z[1] - a[1], L = Math.hypot(dx, dy); let far = 0, at = 0; for (let i = 1; i < p.length - 1; i++) { const d = L ? Math.abs(dy * (p[i][0] - a[0]) - dx * (p[i][1] - a[1])) / L : Math.hypot(p[i][0] - a[0], p[i][1] - a[1]); if (d > far) [far, at] = [d, i]; } return far > tol ? [...thin(p.slice(0, at + 1), tol).slice(0, -1), ...thin(p.slice(at), tol)] : [a, z]; };
  const arcs = T.arcs.map((a) => { let x = 0, y = 0; return thin(a.map(([dx, dy]) => [(x += dx) * k[0] + b[0], (y += dy) * k[1] + b[1]]), 0.7).map((p) => p.map((q) => +q.toFixed(1))); });
  const ring = (r) => r.flatMap((i, j) => { const p = i < 0 ? [...arcs[~i]].reverse() : arcs[i]; return j ? p.slice(1) : p; }), area = (p) => Math.abs(p.reduce((s, [x, y], i) => { const [u, q] = p[(i + 1) % p.length]; return s + x * q - u * y; }, 0) / 2);
  const land = T.objects.nation.geometries.flatMap((g) => (g.type === "Polygon" ? [g.arcs] : g.arcs)).map((p) => ring(p[0])).filter((p) => area(p) > 12);
  const uses = new Map(); for (const g of T.objects.states.geometries) for (const p of g.type === "Polygon" ? [g.arcs] : g.arcs) for (const r of p) for (const i of r) { const a = i < 0 ? ~i : i; uses.set(a, (uses.get(a) ?? 0) + 1); }
  map = { land, borders: arcs.filter((_, i) => uses.get(i) > 1) };
}
assert.ok(map, "First run needs the us-atlas file");
const rad = Math.PI / 180, n = (Math.sin(29.5 * rad) + Math.sin(45.5 * rad)) / 2, C = 1 + Math.sin(29.5 * rad) * (2 * n - Math.sin(29.5 * rad)), rho = (la) => Math.sqrt(C - 2 * n * Math.sin(la * rad)) / n, alb = (lo, la) => { const q = n * (lo + 96) * rad; return [rho(la) * Math.sin(q), -rho(la) * Math.cos(q)]; }, [cx, cy] = alb(-96.6, 38.7);
const project = (lo, la) => { const [x, y] = alb(lo, la); return [487.5 + 1300 * (x - cx), 305 - 1300 * (y - cy)].map((q) => +q.toFixed(1)); };
map.sites = [["ca_2107", "California"], ["md_canopy", "Maryland"], ["ga_9069", "Georgia"]].map(([id, name]) => ({ name, at: project(SITES[id].lon, SITES[id].lat) }));

writeFileSync(out, `// Written by video/extract.mjs. Do not edit.\nexport default ${JSON.stringify({ brazil, kinds, maryland, file, map })};\n`);
console.log("All script claims hold. flagged", brazil.flag - brazil.start, "s, named", brazil.named - brazil.start, "s, kinds", JSON.stringify(kinds), "| map", map.land.length, "pieces", map.land.flat().length, "points", JSON.stringify(map.sites), "| week", day.length, JSON.stringify(maryland.week.windows), JSON.stringify(maryland.week.days), "| csv", file.rows[0].join());
