// The performance trend: slow decline is found, steps, outages and short files are not mistaken for it, and bad files are refused.
import test from "node:test";
import assert from "node:assert/strict";
import { analyze, dateOf, fromTable, monthly, steps, unusual } from "../app/src/lib/trend.js";
import { parse } from "../app/src/lib/csv.js";
const noise = (i) => 0.01 * Math.sin(i * 12.9898) + 0.006 * Math.sin((2 * Math.PI * i) / 365.25), make = (days, f = () => 1) => Array.from({ length: days }, (_, i) => f(i) * (1 + noise(i))), S = "2019-01-01";

test("a planted 2% yearly decline is recovered and asks for a review", () => {
  const a = analyze(S, make(1461, (i) => 1 - (0.02 * i) / 365)); assert.ok(Math.abs(a.trend.slope + 2.08) < 0.25, a.trend.slope); assert.ok(["plan", "sooner"].includes(a.verdict)); assert.equal(a.jumps.length, 0);
  assert.equal(a.trend.next.length, 12); assert.ok(a.trend.next.every((b) => b.lo < b.v && b.v < b.hi)); assert.deepEqual(analyze(S, make(1461)).trend, analyze(S, make(1461)).trend);
});
test("a steady circuit is not flagged, with or without one short outage", () => {
  assert.equal(analyze(S, make(1461)).verdict, "none"); const a = analyze(S, make(1461, (i) => (i > 600 && i < 612 ? 0.3 : 1))); assert.equal(a.verdict, "none"); assert.equal(a.faults.spells.length, 1); assert.equal(a.jumps.length, 0);
});
test("a sudden loss is a step, not slow wear", () => {
  const a = analyze(S, make(1461, (i) => (i < 700 ? 1 : 0.83))); assert.equal(a.jumps.length, 1); assert.ok(Math.abs(a.jumps[0].i - 23) <= 1); assert.equal(a.verdict, "none"); assert.ok(Math.abs(a.trend.slope) < 0.5);
  assert.equal(analyze(S, make(1461, (i) => (i < 1300 ? 1 : 0.83))).verdict, "sooner"); const end = analyze(S, make(1461, (i) => (i < 1430 ? 1 : 0.8))); assert.equal(end.verdict, "sooner"); assert.equal(end.jumps.length, 0); assert.match(end.why.join(" "), /latest full month/);
});
test("too few months, and an empty circuit, give no trend", () => {
  for (const r of [make(200), Array(900).fill(null)]) { const a = analyze(S, r); assert.equal(a.verdict, "short"); assert.equal(a.trend, null); }
});
test("spells that come back more often ask for a review", () => {
  const a = analyze(S, make(1461, (i) => (i > 1100 && i % 60 < 4 ? 0.7 : 1))); assert.ok(a.faults.recent >= 5); assert.equal(a.faults.usual, 0); assert.equal(a.verdict, "sooner");
});
test("missing months are skipped, and one odd slope stands out", () => {
  const m = monthly(S, make(120).map((x, i) => (i < 31 ? null : x))); assert.ok(Number.isNaN(m[0].v)); assert.ok(m[1].v > 0.9); assert.deepEqual(steps([1, 1, 1, NaN, 1, 1, 1]), []);
  assert.equal(unusual(-3, [0, 0.1, -0.1, 0.2]).odd, true); assert.equal(unusual(0, [0, 0.1, -0.1, 0.2]).odd, false); assert.equal(unusual(0, [1, 2]), null);
});
test("a daily energy file becomes shares of the neighbors, whatever each circuit's size", () => {
  const sun = (i) => 5 + 3 * Math.sin(i / 58), csv = (f = (x) => x) => parse(["date,A,B,C,D", ...Array.from({ length: 800 }, (_, i) => [dateOf(S, i), ...[1, 2, 3, 10].map((k, c) => (k * sun(i) * (c === 2 ? 1 - (0.05 * i) / 365 : 1)).toFixed(4))].join(","))].map(f).join("\n")), d = fromTable(csv());
  assert.equal(d.start, S); assert.deepEqual(d.circuits.map((c) => analyze(d.start, c.r).verdict), ["none", "none", "sooner", "none"]);
  assert.throws(() => fromTable(csv((x) => x.split(",").slice(0, 4).join(","))), /at least four/); assert.throws(() => fromTable(csv((x, i) => (i === 5 ? x.replace(/^[^,]+/, "6/7/2019") : x))), /not a date/); assert.throws(() => fromTable(csv((x, i) => (i === 5 ? x.replace(/^[^,]+/, S) : x))), /more than once/);
  assert.throws(() => fromTable(csv((x, i) => (i ? x.replace(/,[^,]+$/, ",n/a") : x))), /No numbers were found under D/);
});
