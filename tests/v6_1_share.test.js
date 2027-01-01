// The redacted export: what the detector and the retest said, and nothing that says whose array it is.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { replay6 } from "../tools/v6_replay.mjs";
const { redacted } = await import("../app/src/v6/share.js"), { make } = await import("../app/src/v6/data.js"), { engines } = await import("../app/src/v6/engines.js"), { buildV6, sha } = await import("../app/src/v6/record.js"), { alertOf, runAll } = await import("../app/src/v6/plan.js"), { check, ratings, rolesOf, toRecording } = await import("../app/src/v6/upload.js"), { parse } = await import("../app/src/lib/csv.js");
const app = (p) => readFileSync(new URL(`../app/${p}`, import.meta.url), "utf8"), E = await engines(), copy = (x) => JSON.parse(JSON.stringify(x)), hours = (a, b) => (Date.parse(a) - Date.parse(b)) / 1000;
// The sample under names nobody could mistake, with the loss ending on June 28 so that a retest happens.
const lines = app("data/v6_1/samples/sample.csv").trim().split("\n"), head = lines[0].split(",").map((x, i) => (i ? `Zebrafarm ${"QXWVKJHGF"[i - 1]}7 kW` : x)), body = lines.slice(1).map((l) => l.split(",")).map((r) => { if (r[0] >= "2022-06-28") r[5] = r[4]; return r; }), text = [head, ...body].map((r) => r.join(",")).join("\n");
const table = parse(text), set = { roles: rolesOf(table.header), unit: "kW", tz: "America/Los_Angeles", dates: null, lat: 38.9963, lon: -122.1341, tilt: 23.75, azimuth: 187.5, capacity: ratings("37.21, 37.22, 37.23, 37.24, 37.25, 37.26, 37.27, 37.28, 37.29", head.slice(1)) };
const mine = async () => { const v = make(toRecording(check(table, set).q, set, 4, Date.UTC(2022, 5, 22, 7) / 1000, "zebra secret.csv", await sha(text)), E); Object.assign(v.state, { done: true, far: v.view.length - 1 }); assert.ok(alertOf(v)?.clear, "the made-up file clears"); runAll(v); return copy(await buildV6(v)); };

test("no name, place, rating, setting, date or file hash is left", async () => {
  const r = await mine(); assert.deepEqual(await replay6(r, text), [], "the exact export still replays"); const out = JSON.stringify(redacted(r));
  const hide = ["zebra", "secret", "csv", "kW", "America", "Los_Angeles", "38.99", "122.13", "23.75", "187.5", "37.2", "2022", "06-2", "your site", String(r.upload.start), r.upload.sha256, r.case_sha256, r.digest, ...head.slice(1)]; for (const x of hide) assert.ok(JSON.stringify(r).toLowerCase().includes(x.toLowerCase()) || x === "06-2", `${x} was never in the record`); for (const x of hide) assert.ok(!out.toLowerCase().includes(x.toLowerCase()), `${x} is in the redacted export`);
});
test("what the methods said is kept, with times counted from the start of the scan", async () => {
  const r = await mine(), x = redacted(r), t0 = r.scan.from; assert.equal(x.format, "cloudprobe-v6-redacted-1"); assert.equal(x.replayable, false); assert.equal(x.own_file, true); assert.equal(x.detector.alarm_s, hours(r.detector.alarm_at, t0)); assert.equal(x.ordinary_alarm_s, hours(r.ordinary_alarm.alarm_at, t0)); assert.ok(x.ordinary_alarm_s > 0);
  assert.equal(x.retest.kind, r.retest.kind); assert.equal(x.retest.decision.action, r.retest.decision.action); assert.equal(x.retest.decision.at_s, hours(r.retest.decision.at, t0)); assert.equal(x.retest.simple_rules.length, r.retest.simple_rules.length); assert.deepEqual(x.engines, r.engines); assert.equal(x.visitor.final_reveal, true); assert.deepEqual(x.explanations.map((h) => h.id), r.explanations.ranked.map((h) => h.id));
});
test("a field added to the record later stays out until someone allows it", async () => {
  const plant = (o) => { if (o && typeof o === "object") { Object.values(o).forEach(plant); Array.isArray(o) ? o.push("PLANTED") : (o.later = "PLANTED"); } return o; }; assert.ok(!JSON.stringify(redacted(plant(await mine()))).includes("PLANTED"));
});
test("every shipped recording can be redacted, and nothing is changed in the record itself", async () => {
  for (const key of ["a", "b", "c", "d", "e", "f"]) for (const all of [false, true]) { const v = make(JSON.parse(app(`data/v6_1/cases/${key}.json`)), E); Object.assign(v.state, { done: true, far: v.view.length - 1 }); if (all) runAll(v); const r = copy(await buildV6(v)), was = JSON.stringify(r), x = redacted(r); assert.equal(JSON.stringify(r), was); assert.equal(x.own_file, false); assert.ok(!/NaN|undefined/.test(JSON.stringify(x))); assert.ok(!JSON.stringify(x).includes(v.c.source)); if (r.detector.alarm_at) assert.ok(Number.isFinite(x.detector.alarm_s), key); }
});
