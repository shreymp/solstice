// An exported v6 record rebuilds from the recording. An edited one does not. Later target values never move a locked retest.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { replay6 } from "../tools/v6_replay.mjs";
const { cases, make } = await import("../app/src/v6/data.js"), { engines } = await import("../app/src/v6/engines.js"), { buildV6, sha } = await import("../app/src/v6/record.js"), { alertOf, commit } = await import("../app/src/v6/plan.js"), { check, toRecording } = await import("../app/src/v6/upload.js"), { guessRole, parse } = await import("../app/src/lib/csv.js");
const app = (p) => readFileSync(new URL(`../app/${p}`, import.meta.url), "utf8"), list = await cases(), E = await engines(), copy = (x) => JSON.parse(JSON.stringify(x));
const open = (key, mark, shown = 0) => { const v = make(JSON.parse(app(`data/v6/cases/${key}.json`)), E); Object.assign(v.state, { done: true, far: v.view.length - 1, mark, shown }); if (alertOf(v)?.clear) v.state.plan = { ...commit(v), locked: true }; return v; };

for (const { key } of list) test(`recording ${key}: the record rebuilds, answered or not`, async () => { for (const [mark, shown] of [[40, 1], [null, 99]]) { const r = copy(await buildV6(open(key, mark, shown))); assert.ok(!/NaN|undefined/.test(JSON.stringify(r))); assert.deepEqual(await replay6(r), []); } });
test("edits are caught, even when the digest is rewritten", async () => {
  const r = copy(await buildV6(open("c", 700, 99))), edits = { detector: (x) => { x.detector.alarm_at = "2021-08-29T12:00:00.000Z"; }, ordinary_alarm: (x) => { x.ordinary_alarm.alarm_at = null; }, label: (x) => { x.label.title = "Nothing"; }, retest: (x) => { x.retest.windows[0].from = x.retest.windows[1].from; }, explanations: (x) => { x.explanations.ranked.reverse(); x.explanations.ranked[0].score = 9; }, engines: (x) => { x.engines.detector_sha256 = "0"; }, case_sha256: (x) => { x.case_sha256 = "0"; }, limitations: (x) => { x.limitations.pop(); }, lead_seconds: (x) => { x.lead_seconds = 86400; } };
  for (const [field, edit] of Object.entries(edits)) { const x = copy(r); edit(x); assert.ok((await replay6(x)).includes("digest"), field); const { digest, ...body } = x; x.digest = await sha(body); assert.ok((await replay6(x)).includes(field), `${field} slipped through`); }
  const y = copy(r); y.visitor.marked_reading += 1; assert.ok((await replay6(y)).includes("digest")); assert.deepEqual(await replay6({ format: "other" }), ["format"]);
});
test("scrambled later target values leave the locked retest unchanged", () => {
  const v = open("c", null), was = JSON.stringify(v.state.plan.windows); assert.ok(v.state.plan.windows.length >= 2);
  for (const later of [() => Math.random(), () => 0, () => null]) { const w = make(JSON.parse(app("data/v6/cases/c.json")), E); w.alert = v.alert; w.s.y = w.s.y.map((y, i) => (i >= v.alert.clear ? later() : y)); assert.equal(JSON.stringify(commit(w).windows), was); }
});
test("what is not revealed is not exported", async () => { const r = await buildV6(open("c", 700, 0)); assert.equal(r.retest.decision.action, "not revealed yet"); assert.equal(r.retest.simple_rules, null); assert.ok(!r.retest.log.some((x) => x.kind === "retest")); assert.equal(r.label.restored, undefined); assert.equal((await buildV6(open("c", 700, 99))).label.restored !== undefined, true); });
test("a record from your own file needs the same file", async () => {
  const text = app("data/v6/samples/sample.csv"), { header } = parse(text), roles = header.map(guessRole), set = { roles, unit: "kW", tz: "America/Los_Angeles", dates: null, lat: 38.9963, lon: -122.1341, tilt: 25, azimuth: 180, capacity: Object.fromEntries(header.slice(1).map((x) => [x, 37.2])) };
  const v = make(toRecording(check(text, set).q, set, 4, Date.UTC(2022, 5, 25, 7) / 1000, "sample.csv", await sha(text)), E); Object.assign(v.state, { done: true, far: v.view.length - 1 }); const r = copy(await buildV6(v));
  assert.deepEqual(await replay6(r, text), []); assert.deepEqual(await replay6(r, text.replace("0.0", "0.1")), ["upload.sha256"]); assert.equal((await replay6(r)).length, 1);
});
