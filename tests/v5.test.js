// v5 checks: time order, stops around a decision, gaps, clocks, no model in the simple methods, records, and nothing frozen has moved. docs/V5_VALIDATION.md
import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { choose } from "../app/src/lib/decide.js";
import { SITES } from "../app/src/lib/sites.js";
import { history, HORIZON, progress, RULES } from "../app/src/v5/engine.js";
import { adopted, ADOPTED, bench, kindOf, SELECTORS } from "../app/src/v5/methods.js";
import { order, together } from "../app/src/v5/queue.js";
import { buildV5 } from "../app/src/v5/record.js";
import { CASE_KEYS, openCase, replay5 } from "../tools/v5_replay.mjs";
const root = new URL("../", import.meta.url), raw = (p) => readFileSync(new URL(p, root)), read = (p) => JSON.parse(raw(p)), sha = (p) => createHash("sha256").update(raw(p)).digest("hex"), D = 288, METHODS = ["W1", "W5", "E+e120", "match2_0.1", "fixed0.05", "learned", "learned+w1", "fixed0.15+e60"];
const model = read("app/data/model_b.json"), site = SITES.ca_2107;

/** Clear June days. The target follows its neighbours except where told. Alert: a one-hour stop from noon on day 0. */
function synth({ start = Date.UTC(2020, 5, 1, 7), days = 9, edit = (y) => y, peersEdit = (P) => P, past = null } = {}) {
  const t0 = start / 1000, n = days * D, sun = (i) => Math.max(0, Math.sin((Math.PI * ((i % D) - 72)) / 160)) * 0.8 * ((i % D) >= 72 && (i % D) <= 232 ? 1 : 0), P = peersEdit(Array.from({ length: 8 }, (_, k) => Array.from({ length: n }, (_, i) => sun(i) * (1 + 0.004 * (k - 3.5))))), y = Array.from({ length: n }, (_, i) => (i >= 144 && i < 156 ? 0 : sun(i)));
  const inp = { t0, step: 300, P, y: edit(y, sun), beam: Array.from({ length: n }, () => 0.9), site, tz: site.tz, now: t0 + 162 * 300, from: t0 + 144 * 300 }; inp.beamLo = inp.beam; return { inp, b: bench(inp, model, { past }), c0: 162 };
}
const zero = (a, n = 3) => (y) => y.map((v, i) => (i >= a && i < a + n ? 0 : v)), noon = (d) => d * D + 144;

test("a clean week: every kind of method closes, after its own evidence and not before", () => {
  const { b, c0 } = synth(); for (const m of METHODS) { const r = b.run(m); assert.equal(r.action, "close", m); assert.ok(r.index > c0 && r.index <= c0 + HORIZON, m); }
  assert.ok(b.run("W5").index >= c0 + 5 * D); assert.ok(b.run("W1").index < b.run("W5").index); const e = b.run("E+e120"); assert.ok(e.exposure.got >= 120 && e.exposure.days >= 2);
});
test("a stop before the first pass, between passes and just after the last pass each cancel the close, for every method", () => {
  const clean = synth().b, reads = clean.rt("learned", 2).all; assert.ok(reads.length >= 2 && reads[0].from > noon(0) + 40);
  for (const at of [noon(0) + 25, reads[0].end + 4]) { const { b } = synth({ edit: zero(at) }); for (const m of METHODS.filter((x) => clean.run(x).index > at + 3)) { const r = b.run(m); assert.equal(r.action, "hold", `${m} at ${at}`); assert.equal(r.index, at + 3, m); } }
  const w1 = clean.run("learned+w1").index, { b } = synth({ edit: zero(reads[1].end + 2) }); assert.ok(reads[1].end + 5 < w1); assert.equal(b.run("learned+w1").action, "hold"); assert.equal(b.run("learned").action, "close", "the plain retest had already closed");
});
test("the decision boundary: known at the decision cancels, two low readings wait, a stop that starts afterwards does not reach back", () => {
  const c = synth().b.run("W1").index;
  assert.deepEqual([synth({ edit: zero(c - 3) }).b.run("W1").action, synth({ edit: zero(c - 3) }).b.run("W1").index], ["hold", c]);
  const wait = synth({ edit: zero(c - 1) }).b.run("W1"); assert.equal(wait.action, "hold"); assert.equal(wait.index, c + 2, "one low reading at the decision defers it");
  const after = synth({ edit: zero(c) }).b.run("W1"); assert.deepEqual([after.action, after.index], ["close", c]);
});
test("the same stop at the same minute stops every method at the same time", () => {
  const at = noon(0) + 25, { b } = synth({ edit: zero(at) }); assert.deepEqual([...new Set(METHODS.map((m) => b.run(m).t))], [b.base.t[0] + (at + 3) * 300]);
});
test("one long outage is one stop, and a second needs normal readings in between", () => {
  const at = noon(1); const { b } = synth({ edit: zero(at, 40) }); assert.equal(b.F.stop.filter((x, i) => x && i >= b.F.c0).length, 1);
  const two = synth({ edit: (y) => zero(at + 10)(zero(at)(y)) }).b; assert.equal(two.F.stop.filter((x, i) => x && i >= two.F.c0).length, 2);
});
test("no documented return, no close: matching neighbours in weak light is not enough", () => {
  const low = synth({ edit: (y) => y.map((v, i) => (i >= 156 ? v * 0.7 : v)) }).b; for (const m of ["W1", "W5", "E+e120"]) assert.equal(low.run(m).action, "wait", m); assert.equal(low.F.doc, Infinity);
});
test("missing readings are never good news", () => {
  const gone = synth({ edit: (y) => y.map((v, i) => (i >= 170 ? null : v)) }).b; for (const m of METHODS) assert.notEqual(gone.run(m).action, "close", m);
  const holes = synth({ edit: (y) => y.map((v, i) => (i >= 170 && i < noon(1) + 20 && i % 3 ? null : v)) }).b, r = holes.run("W1"); assert.ok(r.index > synth().b.run("W1").index || r.action !== "close", "too many gaps must delay the close"); assert.ok(holes.run("W1").coverage.share >= RULES.coverage || r.action !== "close");
  const cut = synth({ edit: (y) => y.map((v, i) => (i === noon(1) + 1 ? null : i >= noon(1) && i < noon(1) + 4 ? 0 : v)) }).b; assert.ok(!cut.F.stop.some((x, i) => x && i >= cut.F.c0), "a gap breaks a stop run");
  const peers = synth({ peersEdit: (P) => P.map((p, k) => (k < 6 ? p.map((v, i) => (i >= 170 ? null : v)) : p)) }).b; assert.notEqual(peers.run("W5").action, "close", "no yardstick, no close");
});
test("exposure: only readings that were seen and normal count, over at least two local days", () => {
  const a = synth({ edit: (y) => y.map((v, i) => (i >= 163 && i % D > 140 && i % D < 170 ? null : v)) }).b.run("E+e900"), b = synth().b.run("E+e900"); assert.ok(a.action !== "close" || a.index > b.index); assert.ok(b.exposure.days >= 2);
  const s = synth().b, i = s.F.f0; assert.ok(Math.abs(s.F.level - s.base.m[i + 1]) < 0.02, "the level comes from the first three readings of the original stop");
});
test("both daylight-saving weeks: elapsed days are 24 hours and exposure days are local", () => {
  for (const start of [Date.UTC(2020, 9, 31, 7), Date.UTC(2020, 2, 6, 8)]) { const { b, c0 } = synth({ start }), r = b.run("W2"); assert.equal(r.action, "close"); assert.ok(r.index >= c0 + 2 * D && r.index < c0 + 2 * D + 20); assert.equal(b.base.t[r.index] - b.base.t[c0], (r.index - c0) * 300); assert.ok(b.run("E+e120").exposure.days >= 2); }
});
test("no look-ahead: later readings cannot change a decision already made, or anything written before it", () => {
  const { inp, b } = synth(); for (const m of METHODS) { const r = b.run(m, { trace: true }), c = r.index; for (const f of [() => null, () => 0, () => Math.random()]) { const x = bench({ ...inp, y: inp.y.map((v, i) => (i >= c ? f(i) : v)) }, model).run(m, { trace: true }); assert.deepEqual(x, r, m); } }
});
test("no look-ahead on the real cases either, and the page's progress reading obeys the same rule", () => {
  for (const key of CASE_KEYS) { const v = openCase(key), r = adopted(v.b, { trace: true }), c = r.index, y = v.c.y.map((q, i) => (i >= c ? Math.random() : q)), x = bench({ t0: v.c.t0, step: v.c.step, P: v.c.P, y, beam: v.c.beam.map((q) => q ?? NaN), beamLo: (v.c.beamLo ?? v.c.beam).map((q) => q ?? NaN), site: v.site, tz: v.site.tz, now: v.c.now, from: v.c.from }, model); assert.deepEqual(adopted(x, { trace: true }), r, key); assert.deepEqual(progress(x.base, x.F, c), progress(v.s, v.F, c), key); }
});
test("scrambling later readings cannot move a retest, for all 17 selectors on every real case", () => {
  for (const key of CASE_KEYS) { const v = openCase(key), i0 = v.F.c0, x = bench({ t0: v.c.t0, step: v.c.step, P: v.c.P, y: v.c.y.map((q, i) => (i >= i0 ? Math.random() * 1.2 : q)), beam: v.c.beam.map((q) => q ?? NaN), beamLo: (v.c.beamLo ?? v.c.beam).map((q) => q ?? NaN), site: v.site, tz: v.site.tz, now: v.c.now, from: v.c.from }, model); for (const m of SELECTORS) assert.deepEqual(x.planOf(m).windows, v.b.planOf(m).windows, `${key} ${m}`); }
});
test("the simple methods and the fixed range run with no model file at all", () => {
  const { inp } = synth(), a = bench(inp, null), b = bench(inp, model); for (const m of METHODS.filter((x) => !x.startsWith("learned"))) assert.deepEqual(a.run(m), b.run(m), m); assert.throws(() => a.run("learned"));
});
test("history counts only returns already finished, and missing history says so", () => {
  const now = 1e9, day = 86400, h = history([{ doc: now - 5 * day }, { doc: now }, { doc: now + 1 }, { doc: now - 31 * day }, { doc: NaN }], now); assert.deepEqual([h.recent, h.last, h.known], [2, now, true]); assert.deepEqual(history(null, now), { recent: 0, last: null, known: false });
  const past = [1, 2, 3].map((d) => ({ doc: Date.UTC(2020, 5, 1, 7) / 1000 - d * day })), { b } = synth({ past }); assert.equal(b.run("W1", { hold: 3 }).code, "history"); assert.equal(b.run("W1", { hold: 5 }).action, "close");
});
test("the loss type picks the method: a stop gets the watch, a shadow gets the retests", () => {
  assert.equal(kindOf(synth().b.F), "stop"); assert.equal(openCase("shadow").kind, "partial"); for (const k of ["march", "may", "miss"]) assert.equal(openCase(k).kind, "stop"); assert.deepEqual(ADOPTED, { stop: "W5", partial: "learned" });
});
test("the two planned California cases give the published times", () => {
  const la = (t) => new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles", month: "short", day: "numeric", hour: "numeric", minute: "2-digit", hour12: false }).format(t * 1000), a = openCase("march"), b = openCase("may");
  assert.equal(la(a.c.now), "Mar 21, 13:15"); assert.equal(la(adopted(a.b).t), "Mar 21, 14:00"); assert.deepEqual(a.b.rt("learned", 2).all.slice(0, 2).map((r) => la(a.s.t[r.end] + 300)), ["Mar 22, 11:40", "Mar 23, 11:55"]);
  assert.equal(la(b.c.now), "May 18, 18:25"); assert.equal(la(b.b.run("learned").t), "May 21, 17:25"); assert.equal(la(adopted(b.b).t), "May 24, 10:50");
});
const dec = "results/v5/decisions_ca_2107.json";
test("the browser's case files and the evaluator give the same decision for every method", { skip: !existsSync(new URL(dec, root)) && "evaluator output not built" }, () => {
  const R = read(dec), by = new Map(R.decisions.map((d) => [d.id, d])); for (const key of CASE_KEYS.filter((k) => k !== "shadow")) { const v = openCase(key), d = by.get(v.c.id); for (const m of ["W1", "W5", "learned", "learned+e60", "fixed0.15+e60", "match1_0.1", "E+e900", "match5_0.2+w2"]) { const r = v.b.run(m), x = d.rows[R.methods.indexOf(m)]; assert.deepEqual([r.action[0], r.index + d.off, r.code], x.slice(0, 3), `${key} ${m}`); } }
});
test("records: reproduced from the case file, silent about the future, and an edit is caught", () => {
  for (const key of CASE_KEYS) { const v = openCase(key), end = adopted(v.b).index, rec = JSON.parse(JSON.stringify(buildV5(v, end, { choice: "Keep it open", reason: "log not read" }))); assert.deepEqual(replay5(rec), [], key); assert.deepEqual(replay5({ ...rec, recommendation: { action: "close" } }), ["recommendation"]); if (end > v.F.c0 + 1) { const early = buildV5(v, end - 1); assert.equal(early.recommendation.action, "still watching"); assert.ok(early.ledger.every((x) => Date.parse(x.t) <= Date.parse(early.evidence_until))); } }
});
test("queue: every order sees the same tickets, ties go to the oldest, and shared stops are grouped by time", () => {
  const rows = [{ unit: 3, rate: 1, recent: 2, clear: 50, alert: 0 }, { unit: 1, rate: 1, recent: 5, clear: 40, alert: 800 }, { unit: 2, rate: 9, recent: 1, clear: 60, alert: 1600 }, { unit: 9, rate: 0, recent: 0, clear: 10, alert: 9000 }], u = (k) => order(rows, k).map((r) => r.unit);
  assert.deepEqual(u("rate"), [2, 1, 3, 9]); assert.deepEqual(u("count"), [1, 3, 2, 9]); assert.deepEqual(u("oldest"), [9, 1, 3, 2]); assert.deepEqual(together(rows).map((g) => g.map((r) => r.unit).sort()), [[1, 2, 3], [9]]);
});
test("the app shows the study's own numbers", () => { const S = read("app/data/v5/summary.json"); for (const k of ["scores", "partial", "sensitivity", "incidents", "queue", "audit"]) assert.deepEqual(S[k], read(`results/v5/${k}.json`), k); assert.equal(S.scores.reconcile.stop_time_mismatches, 0); assert.ok(Object.values(S.scores.reconcile.v4_close_mismatches).every((x) => x === 0)); });
test("equal workload: at every slot count all orders reviewed the same number of cases", () => { for (const b of Object.values(read("results/v5/queue.json").bases)) for (const k of ["1", "2", "3", "5"]) assert.equal(new Set(Object.values(b.orders).map((o) => o[k].reviewed)).size, 1); });
test("nothing frozen has moved, and the protocol is the one that was hashed", () => {
  const was = new Map(raw("results/v5/integrity_before.sha256").toString().trim().split("\n").map((l) => [l.slice(66).replace(/^\.\//, ""), l.slice(0, 64)])), may = new Set(["PROGRESS.md", "README.md", "package.json", "docs/AUTHORSHIP.md", "app/files/AUTHORSHIP.md", "app/index.html", "app/src/main.js"]);
  let n = 0; for (const [p, h] of was) { if (may.has(p) || p.startsWith("data/") || p.startsWith(".")) continue; assert.ok(existsSync(new URL(encodeURI(p), root)), p); assert.equal(sha(encodeURI(p)), h, p); n++; } assert.ok(n > 150, String(n)); const L = read("results/v5/protocol_lock.json"); assert.equal(sha(L.file), L.sha256);
});
