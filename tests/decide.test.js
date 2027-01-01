import test from "node:test";
import assert from "node:assert/strict";
import { choose, decide } from "../app/src/lib/decide.js";
import { panelsFor } from "../app/src/views/investigate.js";
import { buildRecord } from "../app/src/record.js";
import { open } from "./open.js";
const want = { "md-shadow": ["recurred", "recurred"], "ca-stop": ["recurred", "recurred"], "ca-string": ["recurred", "recurred"], "ca-cleared": ["supported", "unverified"], "ca-nowindow": ["unverified", "unverified"], "ca-unknown": ["insufficient", "insufficient"], "ga-stop": ["recurred", "unverified"], "ga-miss": ["supported", "supported"] };
for (const [id, w] of Object.entries(want)) test(`${id} reaches the documented outcome`, () => {
  const c = open(id); assert.deepEqual([c.result("si").outcome, c.result("match").outcome], w);
});
test("a repair is never supported outside evaluation mode", () => {
  const c = open("ca-cleared"), r = decide(c.s, c.plan("si"), {}); assert.equal(r.outcome, "unverified"); assert.match(r.next, /person/);
});
test("missing target readings at the chosen time are an outcome, and the time does not move", () => {
  const c = open("md-shadow"), w = c.plan("si").windows, y = c.s.y.slice();
  for (let i = w[0] - 5; i <= w[0]; i++) y[i] = NaN;
  const p = choose({ ...c.s, y }), r = decide({ ...c.s, y }, p, {});
  assert.deepEqual(p.windows, w); assert.equal(r.reads[0].verdict, "missing"); assert.notEqual(r.outcome, "supported");
});
test("an alert with no visible loss is insufficient", () => {
  const c = open("md-shadow"), s = { ...c.s, y: c.s.m.slice() };
  assert.equal(decide(s, choose(s), {}).outcome, "insufficient");
});
test("a loss that never cleared is ongoing", () => { const c = open("md-shadow"); assert.equal(decide({ ...c.s, ongoing: true }, c.plan("si")).outcome, "ongoing"); });
test("no built-in chart axis is set by a hidden reading, and none is too short for one", () => {
  for (const id of Object.keys(want)) { const c = open(id), all = panelsFor(c, false), cut = { ...c, kw: c.kw.map((v, i) => (i > c.k ? 9e9 : v)), peer_kw: c.peer_kw.map((v, i) => (i > c.k ? 9e9 : v)) };
    assert.equal(panelsFor(cut, false)[1].max, all[1].max, id); assert.ok(Math.max(...c.kw, ...c.peer_kw) <= all[1].max * 1.02, id); }
});
test("the exported record of a known miss says so, but only after the readings are shown", () => {
  const c = Object.assign(open("ga-miss"), { siteInfo: {}, peers: [], later: "It stopped again" }); assert.equal(buildRecord(c).known_later, null); c.locked.si = "2026-12-23T00:00:00.000Z"; assert.equal(buildRecord(c).known_later, "It stopped again");
});
