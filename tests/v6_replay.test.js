// An exported v6 record rebuilds from the recording. An edited one does not, and neither does one whose answers could not have happened. A broken one is explained, never a crash.
import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { fileURLToPath } from "node:url";
import { replay6 } from "../tools/v6_replay.mjs";
const { cases, make } = await import("../app/src/v6/data.js"), { engines } = await import("../app/src/v6/engines.js"), { buildV6, sha } = await import("../app/src/v6/record.js"), { again, alertOf, alerts, commit, finish, lock, next, runAll, stateOf } = await import("../app/src/v6/plan.js"), { check, ratings, rolesOf, toRecording } = await import("../app/src/v6/upload.js"), { parse } = await import("../app/src/lib/csv.js");
const app = (p) => readFileSync(new URL(`../app/${p}`, import.meta.url), "utf8"), list = await cases(), E = await engines(), copy = (x) => JSON.parse(JSON.stringify(x)), seal = async ({ digest, ...body }) => ({ ...body, digest: await sha(body) });
const open = (key, mark = null) => { const v = make(JSON.parse(app(`data/v6_1/cases/${key}.json`)), E); Object.assign(v.state, { done: true, far: mark ?? v.view.length - 1, mark }); return v; }, record = async (v) => copy(await buildV6(v)), done = (key, mark) => { const v = open(key, mark); runAll(v); return v; };
const said = async (r, field) => { const bad = await replay6(await seal(r)); assert.ok(bad.some((x) => x.startsWith(field)), `${field} not in ${JSON.stringify(bad)}`); assert.ok(!bad.includes("digest")); };

for (const { key } of list) test(`recording ${key}: the record rebuilds at every step`, async () => {
  for (const mark of [40, null]) { const v = open(key, mark), ok = async (step) => { const r = await record(v); assert.ok(!/NaN|undefined/.test(JSON.stringify(r))); assert.deepEqual(await replay6(r), [], `${key} ${step}`); }; await ok("answered"); if (alertOf(v)?.clear == null) continue; lock(v); await ok("locked"); while (stateOf(v).phase === "watching") { next(v); await ok(`cut ${v.state.cut}`); } finish(v); await ok("final"); const other = alerts(v).at(-1); again(v, other.id); await ok("another alert"); if (other.clear !== null) { runAll(v); await ok("another alert, final"); } }
});
test("edits are caught, even when the digest is rewritten", async () => {
  const r = await record(done("c", 700)), edits = { detector: (x) => { x.detector.alarm_at = "2021-08-29T12:00:00.000Z"; }, ordinary_alarm: (x) => { x.ordinary_alarm.alarm_at = null; }, label: (x) => { x.label.title = "Nothing"; }, retest: (x) => { x.retest.decision.action = "abstain"; }, explanations: (x) => { x.explanations.ranked.push({ id: "x" }); }, case_sha256: (x) => { x.case_sha256 = "0"; }, limitations: (x) => { x.limitations.pop(); }, lead_seconds: (x) => { x.lead_seconds = 86400; }, replay_mode: (x) => { x.replay_mode = x.replay_mode === "in_order" ? "retrospective" : "in_order"; }, visitor: (x) => { x.visitor.windows_revealed = 99; }, extra: (x) => { x.extra = 1; } };
  for (const [field, edit] of Object.entries(edits)) { const x = copy(r); edit(x); assert.ok((await replay6(x)).includes("digest"), field); await said(x, field); }
  const y = copy(r); y.visitor.marked_reading += 1; assert.ok((await replay6(y)).includes("digest"));
});
test("every engine and comparator version must be the one here", async () => {
  const r = await record(done("c", 700)); for (const k of ["detect", "visibility", "recover", "detector_sha256", "visibility_sha256"]) { const x = copy(r); x.engines[k] = "other"; await said(x, `engines.${k}: the record used other, this copy has `); } for (const k of Object.keys(r.engines.comparator)) { const x = copy(r); x.engines.comparator[k] = "other"; await said(x, `engines.comparator.${k}: the record used other`); }
  const x = copy(r); delete x.engines.comparator; await said(x, "engines.comparator");
});
test("the audit's impossible answers: 99 windows, no mark, far = 1", async () => {
  for (const key of ["c", "f"]) { const r = await record(done(key)), v = open(key); r.visitor.furthest_reading_seen_first = v.view[1]; await said(r, "visitor.marked_reading: “nothing looks wrong” needs the whole scan"); const old = copy(r); old.visitor = { marked_reading: null, furthest_reading_seen_first: v.view[1], retest_locked: true, windows_revealed: 99 }; await said(old, "visitor."); }
});
test("answers out of order, out of bounds or out of phase are named", async () => {
  const v = done("c", 700), r = await record(v), A = alertOf(v), n = v.c.n, W = { ...r.visitor }, put = async (w, field) => said({ ...r, visitor: { ...W, ...w } }, `visitor.${field}`);
  await put({ marked_reading: W.furthest_reading_seen_first + 1 }, "marked_reading"); await put({ marked_reading: v.view[0] - 1 }, "marked_reading"); await put({ furthest_reading_seen_first: n }, "furthest_reading_seen_first"); await put({ furthest_reading_seen_first: v.from - 5 }, "furthest_reading_seen_first");
  await put({ alert: "ordinary:1" }, "alert"); await put({ alert: null }, "alert"); await put({ retest_locked: false }, "cut_reading"); await put({ retest_locked: false, cut_reading: null }, "final_reveal"); await put({ cut_reading: null }, "cut_reading"); await put({ cut_reading: A.clear - 1 }, "cut_reading"); await put({ cut_reading: A.clear + 1, final_reveal: false }, "cut_reading"); await put({ cut_reading: n + 1 }, "cut_reading"); await put({ cut_reading: A.clear }, "final_reveal");
  const last = alerts(v).at(-1); if (last.id !== A.id) await put({ alert: last.id, retest_locked: false, cut_reading: null, final_reveal: false, marked_reading: v.view[0], furthest_reading_seen_first: v.view[1] }, "alert");
  for (const { key } of list) { const x = open(key); if (alertOf(x)?.clear != null) continue; const y = await record(x); y.visitor.retest_locked = true; y.visitor.cut_reading = 9; await said(y, "visitor.retest_locked"); }
});
test("a furthest reading past the scan must be one an earlier pass could show", async () => { const v = done("c", 700), far = v.c.n - 1; again(v); const r = await record(v); assert.equal(r.visitor.furthest_reading_seen_first, far); assert.deepEqual(await replay6(r), []); r.visitor.furthest_reading_seen_first = far - 1; await said(r, "visitor.furthest_reading_seen_first"); });

test("a retest that stopped in the evening, outside the hours the scan shows, still replays", async () => {
  const names = ["A", "B", "C", "D", "E"].map((x) => `Inverter ${x}`), header = ["Time", ...names], t0 = Date.UTC(2022, 5, 1, 7) / 1000, low = t0 + 9 * 86400 + 43200, back = t0 + 10 * 86400 + 73800, rows = [];
  for (let t = t0; t < t0 + 20 * 86400; t += 300) { const h = (((t - t0) % 86400) / 3600 - 14.5) / 8, p = 30 * Math.max(0, 1 - h * h); rows.push([new Date(t * 1000).toISOString().slice(0, 19) + "Z", ...names.map((_, k) => String(k === 0 && t >= low && t < back ? 0.7 * p : p))]); }
  const s = { roles: rolesOf(header), unit: "kW", tz: "America/Los_Angeles", dates: null, lat: 38.9963, lon: -122.1341, tilt: 25, azimuth: 180, capacity: ratings("37.2", names) }, text = [header, ...rows].map((r) => r.join(",")).join("\n"), v = make(toRecording(check(text, s).q, s, 0, t0 + 8 * 86400, "evening.csv", await sha(text)), E); Object.assign(v.state, { done: true, far: 3, mark: 3 });
  const clear = alertOf(v).clear; assert.ok(clear < v.to && !v.view.includes(clear - 1), "the made-up loss clears after 20:00"); lock(v); again(v); const r = await record(v); assert.equal(r.visitor.furthest_reading_seen_first, clear - 1); assert.deepEqual(await replay6(r, text), []);
});

const text = app("data/v6_1/samples/sample.csv"), roles = rolesOf(parse(text).header), set = { roles, unit: "kW", tz: "America/Los_Angeles", dates: null, lat: 38.9963, lon: -122.1341, tilt: 25, azimuth: 180, capacity: ratings("37.2", parse(text).header.slice(1)) }, start = Date.UTC(2022, 5, 25, 7) / 1000;
const mine = async (t = text) => { const v = make(toRecording(check(t, set).q, set, 4, start, "sample.csv", await sha(t)), E); Object.assign(v.state, { done: true, far: v.view.length - 1 }); return record(v); };
test("a record from your own file needs the same file", async () => { const r = await mine(); assert.deepEqual(await replay6(r, text), []); assert.deepEqual(await replay6(r, text.replace("0.0", "0.1")), ["upload.sha256"]); assert.equal((await replay6(r)).length, 1); assert.deepEqual(await replay6(r, `\uFEFF${text}`), [], "a browser drops the byte order mark that Excel writes"); });
const JUNK = [undefined, null, "", "x", -1, 1.5, 1e9, true, [], {}, [null], { a: 1 }];
test("a malformed record gets a reason for every field, never a crash", async () => {
  const r = await record(done("c", 700)); for (const x of [...JUNK, 7, "text"]) { const bad = await replay6(x); assert.ok(bad.length && bad.every((t) => typeof t === "string")); } assert.deepEqual(await replay6({ format: "other" }), ["format"]);
  for (const k of Object.keys(r)) for (const j of [undefined, null, { a: 1 }]) { if (JSON.stringify(j) === JSON.stringify(r[k])) continue; const x = copy(r); x[k] = j; assert.ok((await replay6(x)).length, `${k} = ${JSON.stringify(j)}`); }
  for (const k of Object.keys(r.visitor)) for (const j of JUNK) { if (JSON.stringify(j) === JSON.stringify(r.visitor[k])) continue; const x = copy(r); x.visitor[k] = j; const bad = await replay6(await seal(copy(x))); assert.ok(bad.some((t) => t.startsWith("visitor.")), `${k} = ${JSON.stringify(j)}: ${bad}`); }
});
test("a malformed upload gets a reason for every field, never a crash", async () => {
  const r = await mine(), go = async (edit) => { const x = copy(r); edit(x.upload); return replay6(await seal(copy(x)), text); };
  for (const k of Object.keys(r.upload)) for (const j of JUNK) { const bad = await go((u) => { u[k] = j; }); if (k === "name" && j === "x") continue; assert.ok(bad.some((t) => t.startsWith("upload")), `${k} = ${JSON.stringify(j)}: ${bad}`); }
  for (const k of Object.keys(set)) for (const j of JUNK) { if (JSON.stringify(j) === JSON.stringify(set[k])) continue; const bad = await go((u) => { u.settings[k] = j; }); assert.ok(bad.length, `${k} = ${JSON.stringify(j)}`); assert.ok(bad.every((t) => !/could not be rebuilt/.test(t)), `${k} = ${JSON.stringify(j)}: ${bad}`); }
  for (const [edit, want] of [[(u) => { u.circuit = 9; }, "upload.circuit"], [(u) => { u.start += 300; }, "upload.start"], [(u) => { u.settings.roles.pop(); }, "upload.settings.roles"], [(u) => { u.settings.note = "x"; }, "upload.settings"], [(u) => { u.settings.capacity["Inverter A kW"] = "37.2"; }, "upload.settings.capacity"], [(u) => { delete u.settings.capacity["Inverter A kW"]; }, "upload.settings.capacity"], [(u) => { u.settings.tz = "Mars/Olympus"; }, "upload.settings.tz"]]) { const bad = await go(edit); assert.ok(bad.some((t) => t.startsWith(want)), `${want}: ${bad}`); }
});
test("a format 1 record replays with the archived v6.0 code, and today's engines still work after it", async () => {
  const at = "../archive/v6.0/app/src/v6/", was = globalThis.fetch, root = new URL("../archive/v6.0/app/", import.meta.url); globalThis.fetch = async (p) => ({ ok: true, json: async () => JSON.parse(readFileSync(new URL(p, root), "utf8")) });
  const D = await import(`${at}data.js`), P = await import(`${at}plan.js`), R = await import(`${at}record.js`), v = D.make(JSON.parse(readFileSync(new URL("data/v6/cases/c.json", root), "utf8")), await (await import(`${at}engines.js`)).engines()); Object.assign(v.state, { done: true, far: v.view.length - 1, mark: 700 }); P.alertOf(v); v.state.plan = { ...P.commit(v), locked: true }; v.state.shown = v.state.plan.windows.length; const r = copy(await R.buildV6(v)); v.state.shown = 99; const many = copy(await R.buildV6(v)); globalThis.fetch = was;
  assert.ok((await replay6(many)).some((t) => t.startsWith("visitor.windows_revealed")), "the audit's record, 99 windows revealed");
  assert.equal(r.format, "cloudprobe-v6-record-1"); assert.deepEqual(await replay6(r), []); const x = copy(r); x.detector.alarm_at = null; assert.deepEqual(await replay6(x), ["digest", "detector"]); assert.ok((await replay6({ format: r.format })).length); assert.equal(globalThis.fetch, was); assert.deepEqual(await replay6(await record(open("a"))), []);
  const U = await import(`${at}upload.js`), own = D.make(U.toRecording(U.check(text, set).q, set, 4, start, "sample.csv", await sha(text)), v.E); Object.assign(own.state, { done: true, far: own.view.length - 1 }); const mine1 = copy(await R.buildV6(own)); assert.equal(mine1.format, r.format); assert.deepEqual(await replay6(mine1, text), []); assert.deepEqual(await replay6(mine1, text.replace("0.0", "0.1")), ["upload.sha256"]);
  const old = run(r); assert.equal(old.status, 0, old.stderr); assert.match(old.stdout, /archived v6\.0 code/); assert.match(old.stdout, /Only the bounds/);
});
const dir = mkdtempSync(`${tmpdir()}/v6replay-`), tool = fileURLToPath(new URL("../tools/v6_replay.mjs", import.meta.url)), run = (r, ...more) => { const p = `${dir}/r.json`; writeFileSync(p, typeof r === "string" ? r : JSON.stringify(r)); return spawnSync(process.execPath, [tool, p, ...more], { encoding: "utf8" }); };
test("the command says what it rebuilt, what it took as given, and that a digest is not a signature", async () => {
  const good = run(await record(done("c", 700))); assert.equal(good.status, 0, good.stderr); assert.match(good.stdout, /^Reproduced: recording c/); assert.match(good.stdout, /not a signature/); const bad = run({ format: "other" }); assert.equal(bad.status, 1); assert.match(bad.stdout, /NOT reproduced/);
  for (const p of [run("{ not json"), run("[]"), run(await mine(), `${dir}/none.csv`)]) { assert.notEqual(p.status, 0); assert.ok(!/ at .*\.m?js:\d+/.test(p.stderr), p.stderr); assert.ok((p.stdout + p.stderr).trim().length > 10); }
  writeFileSync(`${dir}/bom.csv`, `\uFEFF${text}`); const own = run(await mine(), `${dir}/bom.csv`); assert.equal(own.status, 0, own.stdout + own.stderr);
});
test("scrambled later values, this device's or its neighbors', leave the locked retest unchanged", () => {
  const v = open("c"), was = commit(v), key = (p) => JSON.stringify([p.kind, p.ev]); for (const later of [() => Math.random(), () => 0, () => NaN]) assert.equal(key(commit(v, (x, i) => (i >= alertOf(v).clear ? later() : x))), key(was));
});
test("what is not revealed is not exported", async () => { const v = open("c", 700); lock(v); const r = await record(v); assert.equal(r.retest.decision.at, null); assert.ok(r.retest.simple_rules.some((x) => x.action === "not decided by then")); assert.equal(r.label.restored, undefined); assert.notEqual((await record(done("c", 700))).label.restored, undefined); });

test("fresh review 13a: a record that says one thing twice is refused", async () => {
  const { repeated } = await import("../tools/v6_replay.mjs"), text = JSON.stringify(await record(done("c", 700)), null, 1); assert.deepEqual(repeated(text), []); assert.deepEqual(repeated('{"a":"x\\"a\\":1","b":[{"a":1},{"a":2}]}'), []);
  const forged = text.replace('"retest":', '"retest": {"decision": "forged"},\n "retest":'); assert.deepEqual(repeated(forged), ["retest"]);
  const dir = mkdtempSync(`${tmpdir()}/v6-`); writeFileSync(`${dir}/r.json`, forged); const run = spawnSync(process.execPath, [fileURLToPath(new URL("../tools/v6_replay.mjs", import.meta.url)), `${dir}/r.json`], { encoding: "utf8" }); assert.equal(run.status, 2); assert.match(run.stderr, /twice.*retest/);
});
