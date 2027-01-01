import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dateOrder, guessRole, parse, parseTime, peersOf, suggest, tidy, toCase } from "../app/src/lib/csv.js";
import { finish } from "../app/src/cases.js";
import { buildRecord } from "../app/src/record.js";
import { panelsFor } from "../app/src/views/investigate.js";
const model = JSON.parse(readFileSync(new URL("../app/data/model_b.json", import.meta.url)));
const text = (f) => readFileSync(new URL(`../app/data/samples/${f}`, import.meta.url), "utf8");
export const base = { unit: "kW", tz: "America/Los_Angeles", lat: 38.996, lon: -122.134, tilt: 25, azimuth: 180 };
const load = (f, more = {}) => { const t = parse(text(f)), roles = t.header.map(guessRole), capacity = Object.fromEntries(t.header.filter((_, i) => roles[i] === "power").map((n) => [n, 37.2])); return [t, { ...base, roles, capacity, ...more }]; };

test("time zones: offsets, daylight saving, impossible times", () => {
  assert.equal(parseTime("2020-07-27 09:15", "America/Los_Angeles"), Date.UTC(2020, 6, 27, 16, 15) / 1000);
  assert.equal(parseTime("2020-01-27 09:15", "America/Los_Angeles"), Date.UTC(2020, 0, 27, 17, 15) / 1000);
  assert.equal(parseTime("2020-07-27T09:15:00-05:00", null), Date.UTC(2020, 6, 27, 14, 15) / 1000);
  assert.equal(parseTime("7/27/2020 9:15 PM", "Etc/GMT+5"), Date.UTC(2020, 6, 28, 2, 15) / 1000);
  for (const x of ["2020-03-08 02:30", "2020-02-30 10:00", "27/07/2020 09:15", "yesterday", ""]) assert.ok(Number.isNaN(parseTime(x, "America/Los_Angeles")), x);
});
test("quoted cells and semicolons", () => { assert.deepEqual(parse('a;"b;c"\n1;"2 ""x"""\n').rows, [["1", '2 "x"']]); });
test("the valid example reaches the documented finding", () => {
  const [t, set] = load("example.csv"), q = tidy(t, set); assert.deepEqual(q.flags.filter((f) => f.level === "stop"), []);
  const k = q.names.indexOf("Inverter F"), p = peersOf(k, q.names.length), s = suggest(q, k, p); assert.ok(s?.clear);
  const c = finish(...toCase(q, set, k, p, s.from, s.clear, model)); assert.equal(c.result("si").outcome, "recurred");
});
test("gaps stay gaps and zeros stay zeros", () => {
  const [t, set] = load("example.csv"); t.rows[150] = [t.rows[150][0], ...t.rows[150].slice(1).map(() => "")]; t.rows[151] = [t.rows[151][0], ...t.rows[151].slice(1).map(() => "0")];
  const q = tidy(t, set); assert.ok(q.kw.every((a) => Number.isNaN(a[150]) && a[151] === 0));
});
test("the flawed example is stopped, and says why", () => {
  const [t, set] = load("flawed.csv"), text = tidy(t, set).flags.map((f) => `${f.level}: ${f.text}`).join("\n");
  for (const w of [/stop: Inverter C reads up to/, /repeated timestamps/, /stop: Inverter H looks 30 minutes late/, /are missing on each\. They stay blank/, /unreadable or impossible time/]) assert.match(text, w);
});
test("unsupported cadence and too few neighbors are refused", () => {
  const [t, set] = load("example.csv"); assert.match(tidy({ ...t, rows: t.rows.filter((_, i) => i % 2 === 0) }, set).flags.map((f) => f.text).join(), /every 10 minutes/);
  assert.match(tidy(t, { ...set, roles: set.roles.map((r, i) => (i > 3 ? "skip" : r)) }).flags[0].text, /at least three neighbors/);
});
test("watts entered as kilowatts are caught", () => { const [t, set] = load("example.csv"); assert.ok(!tidy(t, { ...set, unit: "MW" }).t || tidy(t, { ...set, unit: "MW" }).flags.some((f) => f.level === "stop")); });
test("fifteen-minute files use the simple rule only", () => {
  const [t, set] = load("example.csv"), q = tidy({ ...t, rows: t.rows.filter((_, i) => i % 3 === 0) }, set), k = 5, p = peersOf(k, q.names.length), s = suggest(q, k, p);
  assert.equal(q.step, 900); const c = finish(...toCase(q, set, k, p, s.from, s.clear, model)); assert.equal(c.onlySimple, true); assert.ok(c.result("match").outcome);
});
const build = (t, set, name, clear) => { const q = tidy(t, set), k = q.names.indexOf(name), p = peersOf(k, q.names.length), s = suggest(q, k, p); return finish(...toCase(q, set, k, p, s?.from ?? q.t[400], clear === undefined ? s.clear : clear, model)); };
const edit = (t, col, fn) => ({ ...t, rows: t.rows.map((r, i) => r.map((x, j) => (j === t.header.indexOf(col) ? fn(x, i) : x))) });
test("no rating, no answer: later readings must not set the scale", () => {
  const [t, set] = load("example.csv"), { "Inverter F": _, ...capacity } = set.capacity;
  assert.match(tidy(t, { ...set, capacity }).flags[0].text, /rated power of Inverter F.*sway the retest/);
});
test("changing every later reading of an uploaded circuit moves no retest", () => {
  const [t, set] = load("example.csv"), a = build(t, set, "Inverter F"), late = (i) => parseTime(t.rows[i][0], set.tz) >= a.s.now;
  for (const f of [0, .8, 1.1]) { const q = tidy(edit(t, "Inverter F", (x, i) => (late(i) ? String(x * f) : x)), set); q.flags = []; const k = 5, b = finish(...toCase(q, set, k, peersOf(k, q.names.length), a.from, a.pause, model)); assert.deepEqual(b.plan("si").windows, a.plan("si").windows); assert.deepEqual(b.plan("match").windows, a.plan("match").windows); }
});
test("a healthy circuit with no clearing time is not called an ongoing loss", () => { const [t, set] = load("example.csv"); assert.equal(build(t, set, "Inverter C", null).result().outcome, "insufficient"); });
test("a circuit that is off for the whole file is an ongoing loss, not a unit error", () => {
  const [t, set] = load("example.csv"), dead = edit(t, "Inverter C", () => "0"); assert.deepEqual(tidy(dead, set).flags.filter((f) => f.level === "stop"), []);
  assert.equal(build(dead, set, "Inverter C").result().outcome, "ongoing");
});
test("a file that stops soon after the alert cleared says so", () => {
  const [t, set] = load("example.csv"), a = build(t, set, "Inverter F"), cut = { ...t, rows: t.rows.filter((r) => parseTime(r[0], set.tz) < a.pause + 1200) };
  for (const m of ["si", "match"]) assert.match(build(cut, set, "Inverter F", a.pause).result(m).why, /file ends \d+ minutes after the alert cleared.*newer file/);
});
test("a long loss still gets a full week of search after it clears", () => {
  const [t, set] = load("example.csv"), q = tidy(t, set), c = finish(...toCase(q, set, 5, peersOf(5, q.names.length), q.t[0], q.t[600], model)); assert.ok(c.s.t.at(-1) >= Math.min(q.t.at(-1), q.t[600] + 7 * 86400) - 300);
});
test("numbers and clocks a real export might hold", () => {
  const [t, set] = load("example.csv"), stops = (x, s = set) => tidy(x, s).flags.filter((f) => f.level === "stop").map((f) => f.text).join("\n");
  assert.match(stops(edit(t, "Inverter A", (x) => x.replace(".", ","))), /not plain numbers/);
  const big = edit(t, "Inverter A", (x) => (+x > 1 ? `${Math.floor(x)},000` : x)), W = tidy(big, { ...set, capacity: { ...set.capacity, "Inverter A": 37200 } }); assert.ok(W.kw ? W.kw[0].some((v) => v > 1000) : true);
  const jit = tidy(edit(t, t.header[0], (x, i) => x.replace(/(\d\d:\d\d)(:\d\d)?/, `$1:0${i % 8}`)), set), ref = tidy(t, set); assert.equal(jit.t.length, ref.t.length); assert.deepEqual(jit.kw, ref.kw);
  assert.match(stops({ ...t, header: t.header.map((h) => (h === "Inverter B" ? "Inverter A" : h)) }), /both named/); assert.match(stops(t, { ...set, tilt: NaN }), /tilt/);
});
test("slashed dates are never guessed", () => {
  assert.equal(dateOrder(["01/07/2020 10:00", "02/07/2020 10:00"]), null); assert.equal(dateOrder(["01/07/2020", "13/07/2020"]), "dmy"); assert.equal(dateOrder(["01/07/2020", "01/13/2020"]), "mdy");
  assert.equal(parseTime("01/07/2020 09:15", "UTC", "dmy"), Date.UTC(2020, 6, 1, 9, 15) / 1000);
});
test("column names from real inverters and meters", () => {
  for (const n of ["INV-07", "PCS 3", "CB12", "SMA_1", "Inverter A", "12"]) assert.equal(guessRole(n), "power", n);
  for (const n of ["Plant kW", "Site meter kW", "Total yield", "INV-07 status", "Energy kWh"]) assert.equal(guessRole(n), "skip", n);
});
// A sunny week at one minute (or five), eight circuits, F short by 30% from 12:01 to 12:12 on the third day.
const minute = (fault, { step = 60, phase = 0, days = 10, jitter = 0 } = {}) => {
  const names = [..."ABCDEFGH"].map((x) => `Inverter ${x}`), rows = [], t0 = Date.UTC(2020, 6, 1, 7) / 1000 + phase;
  for (let t = t0, i = 0; t < t0 + days * 86400; t += step, i++) { const h = (((t - 7 * 3600) % 86400) / 3600 - 12) / 7, p = 30 * Math.max(0, 1 - h * h); rows.push([new Date((t + (jitter ? (i % (2 * jitter + 1)) - jitter : 0)) * 1000).toISOString().slice(0, 19) + "Z", ...names.map((n, k) => String((n === "Inverter F" ? fault(t, p) : p) * (1 + k / 500)))]); }
  return [{ header: ["Time", ...names], rows, sep: "," }, { ...base, roles: ["time", ...names.map(() => "power")], capacity: Object.fromEntries(names.map((n) => [n, 37.2])) }];
};
const noon = Date.UTC(2020, 6, 3, 19) / 1000;
test("one-minute files: nothing after the clearing time counts as evidence", () => {
  const clear = noon + 720, go = (late) => { const [t, set] = minute((x, p) => (x > clear ? late(p) : x >= noon + 60 && x < clear ? .7 * p : p)), q = tidy(t, set); return finish(...toCase(q, set, 5, peersOf(5, 8), noon + 60, clear, model)); };
  const [a, b, c] = [(p) => p, () => NaN, (p) => .1 * p].map(go); for (const m of ["si", "match"]) for (const x of [b, c]) { assert.deepEqual(x.plan(m).windows, a.plan(m).windows); assert.equal(x.plan(m).ev.length, a.plan(m).ev.length); }
  assert.deepEqual(panelsFor(c, false).map((p) => p.max), panelsFor(a, false).map((p) => p.max));
});
test("a long loss: true start in the record, no retest before it cleared", () => {
  const from = noon - 86400, clear = noon + 300, [t, set] = minute((x, p) => (x >= from && x < clear ? .7 * p : p), { step: 300 }), q = tidy(t, set), c = finish(...toCase(q, set, 5, peersOf(5, 8), from, clear, model)); Object.assign(c, { sha: "x", anon: "x" }); const r = buildRecord(c);
  assert.equal(r.alert.from, new Date(from * 1000).toISOString()); assert.ok(r.chosen_retests.length); for (const w of r.chosen_retests) { assert.ok(Date.parse(w.from) / 1000 >= c.s.now); assert.doesNotMatch(w.wait, /-/); }
});
test("clocks stamped at half a minute, and drifting", () => {
  for (const o of [{ step: 60, phase: 30, jitter: 1 }, { step: 300, phase: 150, jitter: 3 }, { step: 300, phase: 0, jitter: 5 }, { step: 60, phase: 0, jitter: 28 }]) { const [t, set] = minute((x, p) => p, { ...o, days: 3 }), q = tidy(t, set); assert.deepEqual(q.flags.filter((f) => f.level === "stop" || /landed|fall between|missing|repeated/.test(f.text)), [], JSON.stringify(o)); assert.equal(q.t.length, t.rows.length); }
});
test("a first stamp far from the minute does not throw the clock off", () => {
  const [t, set] = minute((x, p) => p, { days: 3 }); t.rows.forEach((r, i) => { r[0] = new Date(Date.parse(r[0]) + (i ? (Math.floor(1e4 * Math.abs(Math.sin(i * 12.9898))) % 57) - 28 : 28) * 1000).toISOString().slice(0, 19) + "Z"; });
  const q = tidy(t, set); assert.equal(q.t.length, t.rows.length); assert.ok(!q.flags.some((f) => f.level === "stop" || /landed|fall between/.test(f.text)));
});
test("a dead or nearly dead circuit is a loss, not a wrong unit", () => {
  for (const [f, want] of [[() => -.06, "ongoing"], [(x, p) => .12 * p, "ongoing"]]) { const [t, set] = minute(f, { step: 300 }), q = tidy(t, set); assert.deepEqual(q.flags.filter((x) => x.level === "stop"), []); const c = finish(...toCase(q, set, 5, peersOf(5, 8), noon, null, model)); assert.equal(c.result().outcome, want); assert.deepEqual(c.plan().windows, []); }
  const [t, set] = minute((x, p) => (x < noon ? .5 * p : NaN), { step: 300 }), c = finish(...toCase(tidy(t, set), set, 5, peersOf(5, 8), noon - 7200, null, model)); assert.equal(c.result().outcome, "insufficient"); assert.equal(c.title, "No clearing time was given.");
});
