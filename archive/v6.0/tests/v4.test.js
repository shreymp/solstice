// v4 study checks: parity with the app, no look-ahead, a control with no model in it, clocks and gaps. docs/V4_STUDY.md
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { choose, decide } from "../app/src/lib/decide.js";
import { windows } from "../app/src/lib/policy.js";
import { dayIn, buildSeries } from "../app/src/lib/series.js";
import { SITES } from "../app/src/lib/sites.js";
import { controlPlan, controlSeries, episodeInputs, fixedBand, METHODS, run, STEP } from "../app/src/v4/study.js";
import { open } from "./open.js";
const IDS = ["md-shadow", "ca-stop", "ca-string", "ca-cleared", "ca-nowindow", "ca-unknown", "ga-stop", "ga-miss"];
const read = (p) => JSON.parse(readFileSync(new URL("../" + p, import.meta.url)));
const free = (s) => ({ ...s, lo: s.lo.map(() => Infinity) });   // the control never reads a learned range; Infinity makes the shared evidence test ignore it
const shape = (s, r, p) => ({ outcome: r.outcome, why: r.why, windows: p.windows.map((e) => s.t[e] + STEP), reads: r.reads.map((x) => [s.t[x.end] + STEP, x.verdict, !!x.between]) });
const later = (s, f) => s.y.map((v, i) => (s.t[i] >= s.now ? f(i, v) : v));

test("parity: the study harness and the app give the same windows, reason and outcome on every built-in case, matching the saved trace", () => {
  const saved = read("tests/v4_traces.json");
  for (const id of IDS) for (const m of ["si", "match"]) {
    const c = open(id), app = c.result(m), p = c.plan(m), mine = run(c.s, choose(c.s, m));
    assert.equal(mine.sim, app.outcome, `${id} ${m}`);
    assert.deepEqual(mine.trace, shape(c.s, app, p), `${id} ${m}`);
    assert.deepEqual(mine.trace, saved[`${id}:${m}`], `${id} ${m}: saved trace is out of date. Run: node tools/v4_trace.mjs`);
  }
});

test("the app's disposition and the simulated closure are separate fields", () => {
  const c = open("ca-cleared"), r = run(c.s, choose(c.s, "si"));
  assert.equal(r.sim, "supported"); assert.equal(r.app, "unverified"); assert.equal(r.closed, true);
});

test("no look-ahead: blanking, zeroing or normalising every later target reading leaves every chosen window unchanged", () => {
  for (const id of IDS) {
    const c = open(id), base = choose(c.s, "si"), baseM = choose(c.s, "match"), baseF = controlPlan(free(c.s));
    for (const f of [() => NaN, () => 0, (i) => c.s.m[i]]) {
      const s = { ...c.s, y: later(c.s, f) }; s.good = s.good.map((g, i) => (s.t[i] >= s.now ? g && Number.isFinite(s.y[i]) : g));
      assert.deepEqual(choose(s, "si").windows, base.windows, id); assert.deepEqual(choose(s, "si").tests, base.tests, id);
      assert.deepEqual(choose(s, "match").windows, baseM.windows, id); assert.deepEqual(controlPlan(free(s)).windows, baseF.windows, id);
    }
  }
});

test("data appended after a decision does not change that decision", () => {
  for (const id of IDS) for (const m of ["si", "match"]) {
    const c = open(id), p = choose(c.s, m), r = decide(c.s, p, { evaluation: true }), end = r.reads.at(-1)?.end; if (end === undefined) continue;
    for (const f of [() => NaN, () => 0, (i) => 2 * c.s.m[i]]) {
      const y = c.s.y.map((v, i) => (i > end ? f(i) : v)), s = { ...c.s, y, good: c.s.good.map((g, i) => (i > end ? false : g)) };
      assert.deepEqual(shape(s, decide(s, p, { evaluation: true }), p), shape(c.s, r, p), `${id} ${m}`);
    }
  }
});

test("a low reading between two passing retests cancels the first pass", () => {
  const c = open("ca-cleared"), r = decide(c.s, c.plan("si"), { evaluation: true });
  assert.equal(r.outcome, "supported"); assert.equal(r.reads.length, 2);
  const a = r.reads[0].end + 1, b = r.reads[1].from - 4; let k = -1;
  for (let i = a; i < b && k < 0; i++) if ([0, 1, 2, 3].every((j) => c.s.good[i + j] && c.s.m[i + j] >= 0.3)) k = i;
  assert.ok(k > 0, "needs a sunny stretch between the two passes");
  const y = c.s.y.slice(); for (let j = 0; j < 4; j++) y[k + j] = 0;
  const s = { ...c.s, y }, p = choose(s, "si"), r2 = decide(s, p, { evaluation: true });
  assert.equal(r2.outcome, "recurred"); assert.ok(r2.reads.at(-1).between || r2.reads.at(-1).verdict === "low");
});

test("missing target readings at the chosen time are unknown, not good, and are never replaced by another time", () => {
  const c = open("ca-cleared"), w = c.plan("si").windows, y = c.s.y.slice(); for (let i = w[0] - 5; i <= w[0]; i++) y[i] = NaN;
  const s = { ...c.s, y }, p = choose(s, "si"), r = run(s, p);
  assert.deepEqual(p.windows, w); assert.notEqual(r.sim, "supported");
});

test("the control has no expected-output model in it", () => {
  const src = readFileSync(new URL("../app/src/v4/study.js", import.meta.url), "utf8"), a = src.indexOf("export function controlSeries"), b = src.indexOf("export const fixedBand");
  assert.ok(a > 0 && b > a); const body = src.slice(a, b) + src.slice(src.indexOf("export function controlPlan"), src.indexOf("const TRACE"));
  assert.doesNotMatch(body, /model|expectedRange|runTrees/); assert.equal(METHODS.free(2, 0.1).length, 1, "the control takes the episode and nothing else");
});

test("the control's evidence is the fixed rule: every floor is infinite, so no learned value can filter it", () => {
  const c = open("md-shadow"), s = free(c.s), p = controlPlan(s);
  assert.ok(p.ev.length > 0); assert.ok(s.lo.every((v) => v === Infinity));
});

test("the fixed band changes the range and nothing else", () => {
  const c = open("ca-cleared"), f = fixedBand(c.s, 0.1);
  assert.deepEqual(f.m, c.s.m); assert.deepEqual(f.y, c.s.y); assert.deepEqual(f.good0, c.s.good0);
  f.lo.forEach((v, i) => { if (c.s.good0[i]) assert.ok(Math.abs(v - (c.s.m[i] - 0.1)) < 1e-12); else assert.ok(Number.isNaN(v)); });
});

function grid(n, units, t0, fn) { const A = new Float32Array(n * units); for (let i = 0; i < n; i++) for (let j = 0; j < units; j++) A[i * units + j] = fn(i, j); return { A, units, n, t0 }; }
const sunny = (i) => Math.max(0, Math.sin(((i % 288) / 288) * Math.PI)) * 0.7;

test("brightness scale uses neighbours and the past only", () => {
  const t0 = Date.UTC(2020, 5, 1) / 1000, n = 70 * 288 + 3000, ep = { unit: 3, first_stop: 65 * 288, clear: 65 * 288 + 100 };
  const base = grid(n, 8, t0, (i) => sunny(i) * (1 + 0.01 * ((i * 7) % 5))), a = episodeInputs(base, ep, "ca_2107");
  const g2 = grid(n, 8, t0, (i, j) => (j === 3 ? Math.random() : i >= ep.clear ? Math.random() : base.A[i * 8 + j])), b = episodeInputs(g2, ep, "ca_2107");
  const before = a.t0 + 0, cut = ep.clear - (ep.first_stop - 12);
  assert.ok(a.beam.slice(0, cut).every((v, i) => (Number.isNaN(v) && Number.isNaN(b.beam[i])) || v === b.beam[i]), "scrambling the target and all later readings moved an earlier brightness");
  assert.ok(a.beam.some(Number.isFinite), "no brightness at all"); assert.ok(before > 0);
});

test("a window with too little clear-sky history leaves light unknown instead of borrowing the future", () => {
  const t0 = Date.UTC(2020, 5, 1) / 1000, g = grid(5000, 8, t0, (i) => sunny(i)), inp = episodeInputs(g, { unit: 3, first_stop: 300, clear: 330 }, "ca_2107");
  assert.ok(inp.beam.every(Number.isNaN));
});

test("local days across both daylight-saving changes: one window per local day, 23 and 25 hour days handled", () => {
  const tz = "America/Los_Angeles", d = dayIn(tz);
  for (const [start, short] of [[Date.UTC(2019, 10, 2, 12), false], [Date.UTC(2020, 2, 7, 12), true]]) {
    const t = Array.from({ length: 4 * 288 }, (_, i) => start / 1000 + i * 300), day = t.map(d), count = {}; day.forEach((k) => (count[k] = (count[k] ?? 0) + 1));
    const sizes = Object.values(count); assert.ok(sizes.includes(short ? 276 : 300), JSON.stringify(count));
    const q = t.map(() => true), w = windows(q, day); assert.equal(new Set(w.map((e) => day[e])).size, w.length); assert.ok(w.length >= 3);
  }
});

// The benchmark's OWN path (grid slice -> episodeInputs -> series -> app selector and verdict) against the built-in cases, which the app opens from its own files.
import { existsSync } from "node:fs";
const GRIDS = { ca_2107: ["data/work/v4/ca_2107_grid.f32", 24], ga_9069: ["data/work/v4/ga_9069_grid.f32", 40] };
const gridOf = (site) => {
  const [rel, units] = GRIDS[site], f = new URL("../" + rel, import.meta.url); if (!existsSync(f)) return null;
  const b = readFileSync(f), A = new Float32Array(b.buffer, b.byteOffset, b.byteLength / 4), m = read(`results/v4/episodes_${site}.json`).meta;
  return { A, units, n: m.n, t0: m.t0 };
};
const BUILTIN = ["ca-stop", "ca-string", "ca-cleared", "ca-nowindow", "ga-stop", "ga-miss"];
test("benchmark path vs built-in cases: the grid holds the same readings the app opens", { skip: !existsSync(new URL("../data/work/v4/ca_2107_grid.f32", import.meta.url)) && "grid not built (science/v4_prepare.py)" }, () => {
  for (const id of BUILTIN) {
    const d = read(`app/data/cases/${id}.json`), w = d.week, g = gridOf(d.site), u = d.circuit - 1, off = (w.t0 - g.t0) / STEP;
    assert.ok(Number.isInteger(off) && off >= 0, id);
    let worst = 0, seen = 0;
    for (let i = 0; i < w.n; i++) { const v = w.y[i], x = g.A[(off + i) * g.units + u]; if (v === null || Number.isNaN(x)) { assert.equal(v === null, Number.isNaN(x), `${id} gap at ${i}`); continue; } worst = Math.max(worst, Math.abs(v - x)); seen++; }
    w.peers.forEach((pj, k) => { for (let i = 0; i < w.n; i += 7) { const v = w.P[k][i], x = g.A[(off + i) * g.units + (pj - 1)]; if (v !== null && !Number.isNaN(x)) worst = Math.max(worst, Math.abs(v - x)); } });
    assert.ok(seen > 1000 && worst < 2e-5, `${id}: ${seen} readings, worst gap ${worst}`);
  }
});
test("benchmark path vs built-in cases: same windows, reason and outcome as the app, using the case's own brightness; the change from causal brightness is recorded", { skip: !existsSync(new URL("../data/work/v4/ca_2107_grid.f32", import.meta.url)) && "grid not built" }, () => {
  const saved = read("tests/v4_traces.json"), model = read("app/data/model_b.json"), changed = [];
  for (const id of BUILTIN) {
    const c = open(id), d = read(`app/data/cases/${id}.json`), w = d.week, g = gridOf(d.site), u = d.circuit - 1, off = (w.t0 - g.t0) / STEP;
    const ep = { unit: u, first_stop: off + Math.round((c.s.from - w.t0) / STEP), clear: off + Math.round((c.s.now - w.t0) / STEP), end: off + w.n };
    const inp = episodeInputs(g, ep, d.site), stored = w.beam_model ?? w.brightness;
    const withStored = { ...inp, beam: inp.P[0].map((_, i) => stored[Math.round((inp.t0 + i * STEP - w.t0) / STEP)] ?? NaN) }; withStored.beamLo = withStored.beam;
    for (const [m, f] of [["si", METHODS.app], ["match", METHODS.ref]]) {
      const got = f(withStored, model).trace, want = saved[`${id}:${m}`];
      assert.deepEqual(got.windows, want.windows, `${id} ${m} windows`); assert.equal(got.outcome, want.outcome, `${id} ${m} outcome`); assert.equal(got.why, want.why, `${id} ${m} reason`); assert.deepEqual(got.reads, want.reads, `${id} ${m} reads`);
      const causal = f(inp, model).trace; if (JSON.stringify(causal.windows) !== JSON.stringify(want.windows) || causal.outcome !== want.outcome) changed.push(`${id}:${m} ${want.outcome}->${causal.outcome}`);
    }
  }
  console.log("changed by causal brightness:", changed.length ? changed.join("; ") : "none");
});
