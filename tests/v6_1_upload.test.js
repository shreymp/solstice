// Your own file, item 8 of the audit: days that can be shown, times that do not move, a week to scan and two more to see it clear and hold.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { guessRole, parse } from "../app/src/lib/csv.js";
import { position } from "../app/src/lib/solar.js";
import { make } from "../app/src/v6/data.js";
import * as detect from "../app/src/v6/lib/detect.js";
import { check, daysOf, ratings, rolesOf, toRecording } from "../app/src/v6/upload.js";
const app = (p) => readFileSync(new URL(`../app/${p}`, import.meta.url), "utf8"), sample = app("data/v6_1/samples/sample.csv"), E = { detect, spec: JSON.parse(app("data/v6_1/detector.json")) }, LA = "America/Los_Angeles", HOUR = 3600, DAY = 86400;
const settings = (header, more = {}) => ({ roles: header.map(guessRole), unit: "kW", tz: LA, dates: null, lat: 38.9963, lon: -122.1341, tilt: 25, azimuth: 180, capacity: Object.fromEntries(header.slice(1).map((x) => [x, 37.2])), ...more });
const set = settings(parse(sample).header), at = (d, h = 7, m = 0) => Date.UTC(2022, 5, d, h, m) / 1000, day = (q, name, tz = LA) => daysOf(q, tz).find((d) => d.name === name);
const local = (t, tz = LA) => { const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }).formatToParts(t * 1000).map((x) => [x.type, x.value])); return `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}`; };
/** The sample with every stamp moved by some minutes. */
const moved = (min) => sample.replace(/^2022-\d\d-\d\d \d\d:\d\d/gm, (x) => new Date(Date.parse(`${x.replace(" ", "T")}Z`) + min * 60000).toISOString().slice(0, 16).replace("T", " "));
/** A made-up sunny table: five circuits, stamps in UTC, one row per `step`. */
const made = (t0, days, step, value = (t, p) => p, tz = LA) => { const names = ["A", "B", "C", "D", "E"].map((x) => `Inverter ${x}`), rows = []; for (let t = t0; t < t0 + days * DAY; t += step) { const h = ((((t - 8 * HOUR) % DAY) / HOUR) - 12) / 6, p = 30 * Math.max(0, 1 - h * h); rows.push([new Date(t * 1000).toISOString().slice(0, 19) + "Z", ...names.map((_, k) => String(value(t, p, k)))]); } const header = ["Time", ...names]; return [{ header, rows, sep: "," }, settings(header, { tz })]; };

test("a file cut just after midnight does not offer that empty day", () => {
  const text = sample.slice(0, sample.indexOf("\n2022-06-25 00:35")), { q, stops } = check(text, set); assert.deepEqual(stops, []); const days = daysOf(q, LA); assert.equal(days.at(-1).name, "2022-06-24");
  for (const d of days) { const v = make(toRecording(q, set, 4, d.t, "s", "x"), E); assert.ok(v.view.length > 0, d.name); assert.ok(v.view.every((i) => Number.isFinite(v.s.t[i]))); }
});
test("a day is offered from the first reading a visitor could see", () => {
  const upTo = (stamp) => daysOf(check(sample.slice(0, sample.indexOf(`\n${stamp}`)), set).q, LA).at(-1).name; assert.equal(upTo("2022-06-25 06:00"), "2022-06-24"); assert.equal(upTo("2022-06-25 06:05"), "2022-06-25");
  const gap = sample.split("\n").map((l) => (l.startsWith("2022-06-20") ? l.replace(/,.*/, ",,,,,,,,,") : l)).join("\n"); assert.ok(!day(check(gap, set).q, "2022-06-20"), "a day with no reading at all"); assert.ok(day(check(gap, set).q, "2022-06-21"));
});
test("the scan is seven days, and the readings run on: seven days to clear, seven to watch", () => {
  const { q } = check(sample, set), a = toRecording(q, set, 4, at(18), "s", "x"); assert.deepEqual([a.scan[1] - a.scan[0], a.n - a.scan[1]], [2016, 2016]); assert.deepEqual(a.follow, { ends: at(32), wanted: at(39) }); assert.equal(a.y.length, a.n); assert.ok(a.P.every((p) => p.length === a.n));
  const d = toRecording(q, set, 4, at(28), "s", "x"); assert.equal(d.scan[1], d.n); assert.deepEqual(d.follow, { ends: at(32), wanted: at(49) }); assert.deepEqual([d.v, d.i, d.v_ref, d.i_ref], [null, null, null, null]);
  const [table, s] = made(at(1), 40, 300), b = toRecording(check(table, s).q, s, 0, at(5), "s", "x"); assert.equal(b.n - b.scan[1], 14 * 288, "fourteen more days at most"); assert.deepEqual(b.follow, { ends: at(26), wanted: at(26) });
});
test("a file stamped one or two minutes off the clock keeps its own times", () => {
  const base = check(sample, set).q, a = toRecording(base, set, 4, day(base, "2022-06-25").t, "s", "x"), A = make(a, E), alarms = (v) => v.seen(v.to - 1).alarms.map((x) => x.t); assert.ok(alarms(A).length);
  for (const m of [1, 2, 4]) { const { q, stops } = check(moved(m), set); assert.deepEqual(stops, []); const b = toRecording(q, set, 4, day(q, "2022-06-25").t, "s", "x"); assert.equal(b.t0, a.t0 + m * 60); assert.deepEqual(b.scan, a.scan); for (const k of ["y", "ref", "spread"]) assert.deepEqual(b[k], a[k], k); assert.deepEqual(alarms(make(b, E)), alarms(A).map((t) => t + m * 60)); assert.ok(day(q, "2022-06-15"), "the first day is still there"); }
});
test("one-minute readings: whole five-minute bins, sun at the middle of the bin", () => {
  const t0 = at(20, 7, 2), [table, s] = made(t0, 3, 60, (t, p, k) => 10 + k + ((t / 60) % 5) / 10), { q, stops } = check(table, s); assert.deepEqual(stops, []); const c = toRecording(q, s, 0, at(21), "s", "x");
  assert.equal(c.t0, at(20, 7, 5)); assert.equal(c.t0 + c.scan[0] * 300, at(21)); assert.ok(c.y.every((y) => Math.abs(y - 10.2 / 37.2) < 1e-4)); for (const i of [0, 100, 500]) assert.ok(Math.abs(c.el[i] - position(c.t0 + i * 300 + 150, s.lat, s.lon).el) < 1e-4);
  const holes = check({ ...table, rows: table.rows.filter((_, i) => i !== 63 && i !== 64 && i !== 68) }, s).q, d = toRecording(holes, s, 0, at(21), "s", "x"); assert.equal(d.y[12], null, "two of five missing"); assert.notEqual(d.y[13], null, "one of five missing");
  const cut = toRecording(check({ ...table, rows: table.rows.slice(0, -6) }, s).q, s, 0, at(21), "s", "x"); assert.equal(cut.follow.ends, cut.t0 + cut.n * 300); assert.ok(cut.follow.ends <= t0 + 3 * DAY - 360, "a part bin at the end is not a reading");
});
test("daylight saving: days of 23 and 25 hours start at midnight, and the scan is seven calendar days", () => {
  for (const [start, first, name, bins] of [[Date.UTC(2022, 2, 8, 8), Date.UTC(2022, 2, 10, 8), "2022-03-10", 2016 - 12], [Date.UTC(2022, 10, 1, 7), Date.UTC(2022, 10, 3, 7), "2022-11-03", 2016 + 12]]) {
    const [table, s] = made(start / 1000, 20, 300), { q } = check(table, s), days = daysOf(q, LA); assert.ok(days.every((d) => local(d.t) === `${d.name} 00:00`)); assert.equal(new Set(days.map((d) => d.name)).size, days.length);
    const c = toRecording(q, s, 0, first / 1000, "s", "x"); assert.equal(day(q, name).t, first / 1000); assert.equal(c.scan[1] - c.scan[0], bins); assert.match(local(c.t0 + c.scan[1] * 300), /00:00$/);
  }
  const [table, s] = made(Date.UTC(2022, 8, 9, 4) / 1000, 5, 300, undefined, "America/Santiago"), d = day(check(table, s).q, "2022-09-11", s.tz); assert.equal(local(d.t, s.tz), "2022-09-11 01:00", "midnight is skipped in Santiago that day");
});
test("no reading before the first midnight enters the scan", () => { for (const m of [1, 2, 3, 4]) { const { q } = check(moved(m), set), c = toRecording(q, set, 4, at(25), "s", "x"), t = c.t0 + c.scan[0] * 300; assert.ok(t >= at(25) && t < at(25) + 300, String(m)); } });
test("ratings: one for all, or exactly one each", () => {
  const n = ["A", "B", "C"]; assert.deepEqual(ratings("37.2", n), { A: 37.2, B: 37.2, C: 37.2 }); assert.deepEqual(ratings("37.2, 30;25", n), { A: 37.2, B: 30, C: 25 });
  for (const x of ["", "0", "-5", "abc", "37,2", "37.2 kW", "1, 2, 3, 4", "1e999"]) assert.ok(Object.values(ratings(x, n)).every((v) => !(v > 0)), `“${x}” gave a rating`);
  assert.ok(check(sample, { ...set, capacity: ratings("37,2", check(sample, set).q.names) }).stops.some((t) => t.includes("rated power")));
});
test("columns: a guess is time, power, light or not used, and the hand-made choice wins", () => {
  assert.deepEqual(rolesOf(["Timestamp", "Inverter A kW", "POA irradiance", "DC volts", "Notes"]), ["time", "power", "global", "skip", "skip"]);
  const two = check(sample, { ...set, roles: set.roles.map((r, i) => (i === 3 ? "time" : r)) }); assert.ok(two.stops.some((t) => t.includes("Only one column can hold the time"))); assert.equal(check(sample, { ...set, roles: set.roles.map((r, i) => (i === 9 ? "skip" : r)) }).q.names.length, 8);
});
test("settings nobody could use are said in words, not thrown", () => {
  assert.ok(check(sample, { ...set, tz: "Mars/Olympus" }).stops.some((t) => t.includes("Mars/Olympus") && t.includes("time zone"))); assert.ok(check(sample, { ...set, tz: "" }).stops.some((t) => t.includes("time zone")));
  const late = check(sample.replace(/^(2022-\d\d-\d\d \d\d:\d\d)/gm, "$1:30"), set); assert.deepEqual(late.stops, []); assert.ok(late.notes.some((t) => /30 seconds/.test(t)), "a half-minute move is disclosed");
  assert.deepEqual(check(parse(sample), set).stops, [], "a parsed table is not parsed again");
});
test("missing readings and few neighbors stay blank", () => {
  const lines = sample.trim().split("\n"), i = lines.findIndex((l) => l.startsWith("2022-06-26 12:00")), row = lines[i].split(","); lines[i] = [row[0], ...row.slice(1).map((x, j) => (j < 7 && j !== 4 ? "" : x))].join(","); const c = toRecording(check(lines.join("\n"), set).q, set, 4, at(25), "s", "x"), k = (at(26, 19) - c.t0) / 300; assert.notEqual(c.y[k], null); for (const n of ["ref", "spread", "light"]) assert.equal(c[n][k], null, n); assert.notEqual(c.ref[k + 1], null);
});
test("impossible ratios: a spike, a negative reading, neighbors at zero while this circuit runs", () => {
  const lines = sample.trim().split("\n"), put = (stamp, f) => { const i = lines.findIndex((l) => l.startsWith(stamp)), r = lines[i].split(","); lines[i] = [r[0], ...r.slice(1).map((x, j) => f(x, j))].join(","); return (Date.parse(`${stamp.replace(" ", "T")}Z`) / 1000 + 7 * HOUR - at(15)) / 300; };
  const spike = put("2022-06-26 12:00", (x, j) => (j === 4 ? "99999" : x)), below = put("2022-06-26 12:30", (x, j) => (j === 4 ? "-20" : x)), dead = put("2022-06-26 13:00", (x, j) => (j === 4 ? x : "0")), { q, stops, notes } = check(lines.join("\n"), set); assert.deepEqual(stops, []); assert.ok(notes.some((t) => /negative daytime/.test(t)));
  const c = toRecording(q, set, 4, at(25), "s", "x"), v = make(c, E); assert.equal(c.y[spike], null); assert.equal(c.y[below], null); assert.deepEqual([c.ref[dead], c.light[dead]], [0, 0]); for (const k of ["y", "ref", "spread", "light", "el"]) assert.ok(c[k].every((x) => x === null || Number.isFinite(x)), k); assert.ok(!/NaN|Infinity/.test(JSON.stringify(v.seen(v.to - 1).alarms)));
});
test("60 days of one-minute readings, eight circuits, open in a few seconds", () => {
  const [table, s] = made(at(1) - 30 * DAY, 60, 60, (t, p, k) => (p * (1 + k / 500)).toFixed(3)), t = performance.now(), { q, stops } = check(table, s), c = toRecording(q, s, 0, daysOf(q, LA).at(-14).t, "s", "x"); assert.deepEqual(stops, []); assert.equal(c.scan[1] - c.scan[0], 2016); assert.ok(performance.now() - t < 10000);
});

test("fresh review 3: one logger error row is left out, said so, and breaks nothing", () => {
  const text = sample.split("\n").map((l) => (l.startsWith("2022-06-26 12:00") ? l.split(",").map((x, i) => (i ? "65535" : x)).join(",") : l)).join("\n"), { q, stops, notes } = check(text, set); assert.deepEqual(stops, []);
  assert.ok(notes.some((x) => /^\d+ readings are over 1\.5 times the rated power/.test(x)), notes.join("|")); assert.ok(q.N.every((c) => c.every((x) => !(x > 1.5))));
  const c = toRecording(q, set, 4, daysOf(q, LA).at(-7).t, "s", "x"), v = make(c, E); assert.ok(v.view.length > 0); assert.equal(check(sample, set).notes.some((x) => /over 1\.5 times/.test(x)), false);
});
test("fresh review 3: the detector itself survives an impossible reading, as Python does", () => { const n = 100, f = (x) => Array(n).fill(x), s = { t: Array.from({ length: n }, (_, i) => i * 300), y: f(.5), ref: f(.5), spread: f(0), light: f(1), el: f(50) }; s.ref[50] = 1700; s.y[50] = 1700; assert.equal(detect.detect(s, E.spec).points.length, n); });
