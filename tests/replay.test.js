import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { buildRecord } from "../app/src/record.js";
import { CASES, finish } from "../app/src/cases.js";
import { guessRole, parse, peersOf, suggest, tidy, toCase } from "../app/src/lib/csv.js";
import { replay } from "../tools/replay.mjs";
import { open } from "./open.js";
import { SITES } from "../app/src/lib/sites.js";
const back = (r) => JSON.parse(JSON.stringify(r));

for (const id of ["md-shadow", "ca-cleared", "ga-miss"]) for (const m of ["si", "match"]) test(`${id} ${m}: an exported record is reproduced from the case file`, () => {
  const c = Object.assign(open(id), CASES.find((x) => x.id === id)); c.siteInfo = SITES[c.site]; c.lightKind = c.week.beam_model ? "model" : "brightness"; c.peers = c.week.peers; c.method = m; c.locked[m] = "2026-12-23T00:00:00.000Z";
  assert.deepEqual(replay(back(buildRecord(c))), []);
});
test("an edited record is caught", () => {
  const c = open("md-shadow"); c.siteInfo = SITES[c.site]; c.lightKind = "model"; c.peers = c.week.peers; c.locked.si = "x"; const r = back(buildRecord(c)); r.finding = "Recovery supported"; assert.deepEqual(replay(r), ["finding"]);
});
test("a record from an operator's file is reproduced from that file, and refused for another", () => {
  const buf = readFileSync(new URL("../app/data/samples/example.csv", import.meta.url)), t = parse(buf.toString("utf8")), roles = t.header.map(guessRole), model = JSON.parse(readFileSync(new URL("../app/data/model_b.json", import.meta.url)));
  const set = { unit: "kW", tz: "America/Los_Angeles", lat: 38.996, lon: -122.134, tilt: 25, azimuth: 180, roles, capacity: Object.fromEntries(t.header.filter((_, i) => roles[i] === "power").map((n) => [n, 37.2])) };
  const q = tidy(t, set), k = 5, p = peersOf(k, q.names.length), s = suggest(q, k, p), [d, series] = toCase(q, set, k, p, s.from, s.clear, model), sha = createHash("sha256").update(buf).digest("hex");
  const c = finish({ ...d, sha, anon: `upload-${sha.slice(0, 8)}`, settings: { ...set, circuit: q.names[k], neighbors: p.map((i) => q.names[i]), alert: s.from, cleared: s.clear } }, series); c.locked.si = "x";
  const r = back(buildRecord(c)); assert.deepEqual(replay(r, buf), []); assert.deepEqual(replay(r, Buffer.concat([buf, Buffer.from("\n")])), ["source.file_sha256"]);
});
