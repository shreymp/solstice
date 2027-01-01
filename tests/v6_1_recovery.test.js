// The outside audit of v6, items 1 to 3 and part of 9. One state machine, nothing shown past the cut, and nobody scored outside the event.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
class El { constructor(tag) { this.tag = tag; this.kids = []; this.attrs = {}; this.on = {}; this.style = {}; this.isConnected = false; } setAttribute(k, v) { this.attrs[k] = String(v); } getAttribute(k) { return this.attrs[k]; } removeAttribute(k) { delete this.attrs[k]; } addEventListener(k, f) { this.on[k] = f; } append(...k) { this.kids.push(...k); } replaceChildren(...k) { this.kids = k; } replaceWith() {} focus() {} getBoundingClientRect() { return { width: 900, height: 430, left: 0, top: 0 }; } get value() { return this.attrs.value; } set value(v) { this.attrs.value = String(v); }
  get textContent() { return this.kids.map((k) => (k instanceof El ? k.textContent : String(k))).join(" "); } set textContent(v) { this.kids = [v]; } all(f) { return this.kids.flatMap((k) => (k instanceof El ? [...(f(k) ? [k] : []), ...k.all(f)] : [])); } querySelector(q) { return this.all((x) => (q[0] === "." ? (x.attrs.class ?? "").split(" ").includes(q.slice(1)) : x.tag === q))[0] ?? null; } }
globalThis.SVGElement = class {}; globalThis.requestAnimationFrame = () => {}; globalThis.matchMedia = () => ({ matches: true }); globalThis.location = { hash: "" }; globalThis.ResizeObserver = class { observe() {} };
globalThis.document = { createElement: (t) => new El(t), createElementNS: (n, t) => new El(t), getElementById: () => new El("div"), querySelector: () => null, body: new El("body") };
const file = (p) => readFileSync(new URL("../app/" + p, import.meta.url), "utf8"); globalThis.fetch = async (p) => ({ ok: true, json: async () => JSON.parse(file(p)), text: async () => file(p) });
const { v6 } = await import("../app/src/v6/index.js"), { fresh, keep, make, ordinary, upTo } = await import("../app/src/v6/data.js"), { engines } = await import("../app/src/v6/engines.js"), { buildV6 } = await import("../app/src/v6/record.js"), { clocks, named, place } = await import("../app/src/v6/clocks.js"), P = await import("../app/src/v6/plan.js"), { stateAt } = await import("../app/src/v6/lib/recover.js");
const E = await engines(), load = (k) => JSON.parse(file(`data/v6_1/cases/${k}.json`)), tree = (x) => (x instanceof El ? [x.tag, x.attrs, x.style, x.hidden ?? null, x.disabled ?? null, x.max ?? null, x.kids.map(tree)] : String(x)), settle = () => new Promise((r) => setTimeout(r, 90)), bare = ({ digest, case_sha256, ...r }) => r;
const button = (n, w) => n.all((x) => x.tag === "button" && x.textContent.trim().startsWith(w))[0], press = (n, w) => { const b = button(n, w); assert.ok(b, `no button “${w}”`); return b.on.click(); };

/** The audit's recording: five-minute rows from local midnight, six peers and the target at 0.5, rows 140 to 142 zero. edit(c) changes it. */
function made(n = 2100, edit = () => {}) {
  const f = (x, m = n) => Array(m).fill(x), y = f(0.5); y.fill(0, 140, 143); const c = { key: "yours", unit: "1", t0: Date.UTC(2022, 5, 1, 7) / 1000, n, scan: [0, Math.min(n, 2016)], where: { lat: 38.9963, lon: -122.1341 }, cal: null, site: "made up", noun: "circuit", tz: "America/Los_Angeles", step: 300, source: "made up", licence: "none", url: null, resolution: "", light_kind: "Brightness estimate, 0 to 1", method: "", exclusions: [], y, ref: f(0.5), spread: f(0), light: f(null), el: f(45), v: null, i: null, v_ref: null, i_ref: null, P: Array.from({ length: 6 }, () => f(0.5)), P_from: 0, label: { type: null, evidence: "none", start: null, end: null, restored: null, onset: "None", title: "No label", note: "", uncertainty: "", wait: "" }, upload: { name: "made up.csv" } };
  edit(c); const v = make(c, E); Object.assign(v.state, { done: true, far: 0, mark: 0 }); return v;
}
const both = (c, a, b, x) => { c.y.fill(x, a, b); c.ref.fill(x, a, b); c.P.forEach((p) => p.fill(x, a, b)); }, walk = (v) => { P.lock(v); let i = 0; while (P.stateOf(v).phase === "watching") { P.next(v); assert.ok(i++ < 12); } return P.stateOf(v); }, end = (v) => { const r = walk(v); return [r.kind, r.action, r.code]; }, days = (v, r) => (r.index - P.alertOf(v).clear) / 288;

test("item 1: a full stop is watched, not called no evidence, and the lock reveals nothing", async () => {
  const v = made(); keep(v); assert.equal(P.alertOf(v).clear, 146); P.lock(v); let r = P.stateOf(v), rec = await buildV6(v), t = (await v6("retest", "yours")).textContent;
  assert.deepEqual([r.kind, r.phase, r.action, r.through], ["stop_watch", "watching", "wait", v.s.t[146]]); assert.deepEqual([rec.retest.kind, rec.retest.decision.action, rec.retest.decision.at, rec.retest.log.length], ["stop_watch", "wait", null, 1]); assert.ok(!/annot judge|Ready for a person/.test(t.replace(/Accept.*/, "")));
  while (P.stateOf(v).phase === "watching") { P.next(v); r = P.stateOf(v); rec = await buildV6(v); assert.equal(rec.retest.decision.action, r.action); assert.ok((await v6("retest", "yours")).textContent.includes(r.phase === "watching" ? "The rule is locked." : `${P.SAYS[r.action]}.`)); }
  assert.deepEqual([r.action, r.code], ["clear", "met"]); assert.ok(days(v, r) >= 5 && days(v, r) < 5.1); assert.equal(rec.visitor.final_reveal, false);
});
test("item 1: a recording that ends early is incomplete, and nothing mentions day 7", async () => {
  for (const n of [150, 146, 146 + 5 * 288]) { const v = made(n); keep(v); assert.deepEqual(end(v), ["stop_watch", "incomplete", "incomplete"], String(n)); assert.equal(P.stateOf(v).index, n); const t = JSON.stringify([bare(await buildV6(v)).retest, tree((await v6("retest", "yours")).querySelector(".commit"))]); assert.ok(!/day 7|seven days/i.test(t), String(n)); if (n <= 150) assert.equal(P.simple(v)[2].action, "incomplete"); }
});
test("item 1: no strong light, thin strong light, missing peers and gaps never clear", () => {
  const all = (n) => (c) => both(c, 146, c.n, n); assert.deepEqual(end(made(2200, all(0.25))), ["stop_watch", "wait", "coverage"]);
  assert.deepEqual(end(made(2200, (c) => { for (let d = 4; d < 8; d++) both(c, d * 288, (d + 1) * 288, 0.25); })), ["stop_watch", "wait", "coverage"]);      // strong light on the first four days only
  assert.deepEqual(end(made(2200, (c) => c.P.forEach((p) => p.fill(null, 146)))), ["stop_watch", "abstain", "common_cause"]);
  assert.deepEqual(end(made(2200, (c) => both(c, 146, c.n, 0))), ["stop_watch", "abstain", "common_cause"]);
  assert.deepEqual(end(made(2200, (c) => c.y.fill(null, 160))), ["stop_watch", "wait", "coverage"]); assert.deepEqual(end(made(2200, (c) => c.y.forEach((_, i) => { if (i > 146 && i % 3 === 0) c.y[i] = null; }))).slice(0, 2), ["stop_watch", "wait"]);
});
test("item 1: dim days delay the clear until five days of strong light were read", () => { const v = made(2200, (c) => both(c, 288, 864, 0.25)), r = walk(v); assert.equal(r.action, "clear"); assert.ok(days(v, r) > 5.5 && days(v, r) < 6, String(days(v, r))); });
test("item 1: another stop holds, also when the recording ends soon after", () => { for (const n of [2200, 460]) { const v = made(n, (c) => c.y.fill(0, 440, 443)); assert.deepEqual(end(v), ["stop_watch", "hold", "stopped"]); assert.equal(P.stateOf(v).index, 443); } });
test("item 1: a mixed case is a retest and a later stop still holds it", () => { const mix = (c) => c.y.fill(0.4, 130, 140); assert.equal(walk(made(2200, mix)).kind, "retest"); assert.deepEqual(end(made(2200, (c) => { mix(c); c.y.fill(0, 440, 443); })).slice(0, 2), ["retest", "hold"]); });
test("item 1: neither a partial loss nor a full stop is an abstention that reveals nothing", async () => {
  const v = made(2200, (c) => { c.y.fill(0.05, 140, 143); c.label = { ...c.label, evidence: "inferred_electrical", start: c.t0, end: c.t0 + 9e5, restored: c.t0 + 9e5, title: "T", note: "SECRET", wait: "SECRET" }; }); keep(v); P.lock(v); const r = P.stateOf(v), rec = await buildV6(v), text = JSON.stringify([rec, tree(await v6("retest", "yours")), tree(await v6("case", "yours"))]);
  assert.deepEqual([r.kind, r.action, r.code, r.index], ["cannot_judge", "abstain", "no_evidence", 146]); assert.equal(rec.retest.read_up_to, new Date(v.s.t[146] * 1000).toISOString()); assert.equal(rec.retest.log.length, 2); assert.equal(rec.label.end, undefined); assert.ok(!text.includes("SECRET")); assert.equal(P.limit(v), 146);
});
test("item 1: the state at a cut is the same whatever comes later, at every cut", () => {
  for (const edit of [() => {}, (c) => c.y.fill(0.4, 130, 143), (c) => c.y.fill(0, 900, 903)]) { const v = made(2200, edit); P.lock(v); const p = v.state.plan, last = stateAt(p.series, p); let was = 0;
    for (let cut = 150; cut <= 2200; cut += 97) { const q = P.commit(v, (x, k) => (k >= cut ? Math.random() : x)), a = P.stateOf(v, cut), b = P.stateOf(v, cut, q); assert.deepEqual(b, a, String(cut)); assert.ok(a.log.every((x) => x.t <= v.s.t[cut]) && a.windows.every((w) => w.end <= v.s.t[cut])); if (a.phase === "decided") { was++; assert.deepEqual([a.action, a.at], [last.action, last.at]); } else assert.equal(was, 0); } assert.ok(was); }
});

const junk = (c, cut) => { let k = 7; const r = () => ((k = (k * 48271) % 2147483647) / 2147483647), x = (a, o = 0) => a && a.map((y, i) => (i + o < cut ? y : r() < 0.3 ? null : Math.round(r() * 1e4) / 1e4)); return { ...c, y: x(c.y), ref: x(c.ref), spread: x(c.spread), light: x(c.light), P: c.P.map((p) => x(p, c.P_from)) }; };
for (const key of ["b", "c", "e", "f"]) test(`item 2: recording ${key}: later readings of this device or its neighbors change nothing shown or exported`, async () => {
  const c = load(key), v = make(c, E), see = async (w) => { keep(w); const out = []; for (const p of ["case", "retest"]) { const n = await v6(p, key); await settle(); out.push(tree(n)); } return JSON.stringify([bare(await buildV6(w)), out]); };
  for (const far of [60, v.view.length - 1]) { v.state = { ...fresh(), done: true, far, mark: 60 }; for (let step = 0; ; step++) {
    const w = make(junk(c, Math.max(P.alertOf(v).clear, v.state.cut ?? 0)), E), who = P.visitorOf(v); assert.ok(P.restore(w, who), `step ${step}`); assert.deepEqual(P.visitorOf(w), who);
    for (const cur of [0, v.view.length - 1]) { w.state.cur = v.state.cur = cur; const [a, b] = [await see(v), await see(w)]; if (a !== b) { let i = 0; while (a[i] === b[i]) i++; assert.fail(`step ${step}: ${a.slice(i - 80, i + 60)} | ${b.slice(i - 20, i + 60)}`); } }
    if (step && P.stateOf(v).phase === "decided") break; if (step) P.next(v); else P.lock(v); } }
});
test("item 2: after a full reveal and a reset, the scan closes again at the clearing, wherever the slider was", async () => {
  const v = make(load("f"), E); keep(v); Object.assign(v.state, { done: true, far: 60, mark: 60 }); walk(v); P.finish(v); let n = await v6("case", "f"), s = n.all((x) => x.attrs.type === "range")[0]; s.value = v.view.length - 1; s.on.input({ target: s }); assert.equal(v.state.cur, v.view.length - 1);
  P.again(v); n = await v6("case", "f"); await settle(); s = n.all((x) => x.attrs.type === "range")[0]; assert.ok(v.view[v.state.cur] < P.alertOf(v).clear); assert.equal(+s.value, +s.attrs.max); assert.ok(!/Jul 1[4-9],/.test(JSON.stringify([n.textContent, s.attrs])), "nothing after July 13");
});
test("item 1: B and E abstain without denying what their scan page shows", async () => {
  const says = async (k) => { const v = make(load(k), E); keep(v); Object.assign(v.state, { done: true, far: 60, mark: 60 }); const scan = (await v6("case", k)).textContent; P.lock(v); return [scan, (await v6("retest", k)).textContent, P.stateOf(v).code]; }, [b, rb, cb] = await says("b"), [e, re, ce] = await says("e");
  assert.ok(b.includes("Full stop") && e.includes("ypical shortfall")); for (const [t, c] of [[rb, cb], [re, ce]]) { assert.equal(c, "no_evidence"); assert.ok(!t.includes("neither a partial loss nor a full stop")); assert.match(t, /from this alert to the clearing/i); assert.match(t, /at least 30%/); }
});
test("an upload that ends too soon says whether the file ended or the loaded part did", async () => {
  for (const [more, want, not] of [[9, /The file itself ends/, /was not read/], [0, /The part of the file that was loaded ends .* was not read/, /The file itself ends/]]) { const v = made(460, (c) => { const ends = c.t0 + 460 * 300; c.follow = { ends, wanted: ends + more * 86400 }; }); keep(v); P.lock(v); let t = (await v6("retest", "yours")).querySelector(".commit").textContent; assert.ok(!want.test(t), "not before the watch gets there"); walk(v); assert.equal(P.stateOf(v).action, "incomplete"); for (const last of [false, true]) { if (last) P.finish(v); const box = (await v6("retest", "yours")).querySelector(".commit"); t = box.textContent.replace(/\s+/g, " "); assert.match(t, want); assert.doesNotMatch(t, not); } }
});
test("an engine that failed to load is tried again, and the visitor keeps their place", async () => {
  const { ENGINES } = await import("../app/src/v6/engines.js"), { forget, openCase } = await import("../app/src/v6/data.js"), real = ENGINES.recover; forget("c"); ENGINES.recover = async () => { throw new Error("offline"); };
  try { const v = await openCase("c"); Object.assign(v.state, { done: true, far: 60, mark: 60 }); assert.ok((await v6("retest", "c")).textContent.includes("The retest cannot start.")); ENGINES.recover = real; const w = await openCase("c"); assert.equal(w.state.mark, 60); assert.equal(w.E.recover.VERSION, "v6-recover-4"); assert.ok((await v6("retest", "c")).textContent.includes("Did it really clear?")); } finally { ENGINES.recover = real; forget("c"); }
});
test("item 2: F's pages stop at the clearing before the lock, also for the scrubber", async () => {
  const v = make(load("f"), E); keep(v); Object.assign(v.state, { done: true, far: v.view.length - 1, mark: null }); const n = await v6("case", "f"), A = P.alertOf(v), s = n.all((x) => x.attrs.type === "range")[0], top = +s.attrs.max; assert.equal(new Date(v.s.t[A.clear] * 1000).toISOString(), "2021-07-13T15:15:00.000Z"); assert.ok(v.view[top] < A.clear && v.view[top + 1] >= A.clear);
  s.value = v.view.length - 1; s.on.input({ target: s }); assert.equal(+s.value, top); assert.ok(!/Jul 1[45],/.test(s.attrs["aria-valuetext"])); assert.ok(!JSON.stringify(P.retestRecord(v)).includes("2021-07-14")); assert.ok(P.alerts(v).every((x) => x.alert < A.clear));
});
test("item 2: a rule that decides later says so only after the last reveal", async () => {
  const v = make(load("c"), E); Object.assign(v.state, { done: true, far: 60, mark: 60 }); walk(v); const r = await buildV6(v), rule = (x, id) => x.retest.simple_rules.find((q) => q.id === id); assert.deepEqual([r.retest.decision.action, r.retest.decision.at], ["clear", "2021-09-16T16:55:00.000Z"]); assert.ok(!JSON.stringify(r).includes("2021-09-18")); assert.equal(rule(r, "W5|loss").action, "not decided by then"); assert.equal(r.label.restored, undefined);
  assert.equal(rule(r, "accept at clearance").at, "2021-09-15T18:15:00.000Z"); assert.equal(rule(r, "W0").at, "2021-09-15T18:30:00.000Z"); P.finish(v); const q = await buildV6(v); assert.equal(q.visitor.final_reveal, true); assert.equal(q.visitor.cut_reading, r.visitor.cut_reading); assert.equal(rule(q, "W5|loss").at, "2021-09-18T17:30:00.000Z"); assert.ok(q.label.restored);
});
test("item 2: the last retest is not the last reveal", () => { const v = make(load("c"), E); Object.assign(v.state, { done: true, far: 60 }); P.lock(v); assert.equal(P.finish(v), false); walk(v); assert.equal(v.state.final, false); assert.ok(P.pending(v) && P.limit(v) === v.state.cut); P.finish(v); assert.equal(P.limit(v), v.s.t.length); });
test("item 2: the earliest alert is the default, another disclosed one can be picked, a later one cannot", () => {
  const v = make(load("f"), E); Object.assign(v.state, { done: true, far: 60 }); const all = P.alerts(v); assert.ok(all.every((x, i) => !i || x.alert >= all[i - 1].alert)); assert.equal(P.alertOf(v), all[0]); const two = all.find((x) => x.by === "v6"); P.again(v, two.id); assert.equal(P.alertOf(v).id, two.id); P.again(v, "v6:7868"); assert.equal(P.alertOf(v).id, two.id);
  const e = made(2200, (c) => { c.y.fill(0.4, 130, 143); c.y.fill(0.35, 500, 1000); }); assert.ok(P.alerts(e).every((x) => x.alert < 146));
});
test("item 2: a second look is never called a first look", async () => {
  const v = make(load("c"), E); Object.assign(v.state, { done: true, far: 60, mark: 60 }); assert.equal(P.mode(v), "in_order"); walk(v); assert.equal((await buildV6(v)).replay_mode, "in_order"); P.again(v); assert.equal(P.mode(v), "retrospective"); P.lock(v); assert.equal((await buildV6(v)).replay_mode, "retrospective"); P.restart(v); Object.assign(v.state, { done: true }); assert.equal(P.mode(v), "retrospective");
  const f = make(load("f"), E); Object.assign(f.state, { done: true, far: f.view.length - 1 }); assert.equal(P.mode(f), "retrospective");
});
test("item 2: answers that cannot have happened are refused", () => {
  const v = make(load("c"), E); Object.assign(v.state, { done: true, far: 60, mark: 60 }); P.lock(v); const w = P.visitorOf(v), no = (x) => assert.equal(P.restore(make(v.c, E), { ...w, ...x }), false, JSON.stringify(x)); assert.ok(P.restore(make(v.c, E), w));
  no({ final_reveal: true }); no({ cut_reading: w.cut_reading - 1 }); no({ cut_reading: v.c.n + 5 }); no({ cut_reading: w.cut_reading + 900 }); no({ alert: "v6:1" }); no({ alert: null }); no({ marked_reading: 9000 }); no({ furthest_reading_seen_first: null }); no({ retest_locked: false }); no({ marked_reading: v.view[70] });
});

test("item 3: the start is outside the event, the end is inside", () => { const L = { start: 100, end: 200 }; assert.deepEqual([100, 101, 200, 201].map((t) => place(t, L)), ["early", "in", "in", "late"]); assert.equal(place(5, { start: null, end: null }), "unlabelled"); assert.equal(place(150, { start: 100, end: null }), "open"); assert.equal(place(201, { ...L, restored: null }), "unsettled"); assert.equal(place(201, L, true), "sealed"); });
test("item 3: A's last mark came 248 seconds after the trial, so nobody says you saw it", () => {
  const v = make(load("a"), E), at = (m) => { v.state = { ...fresh(), done: true, far: v.view.length - 1, mark: m }; return clocks(v); }, k = v.view.findLastIndex((x) => v.s.t[x] + 10 <= v.c.label.end), last = at(v.view.length - 1);
  assert.equal(v.s.t[last.you.k] + 10 - v.c.label.end, 248); assert.equal(last.placed.you, "late"); assert.equal(last.title, "You marked it after the loss had ended."); assert.equal(at(k).title, "You saw it."); assert.equal(at(k + 1).placed.you, "late"); assert.equal(at(0).title, "You marked it before the loss began.");
});
test("item 3: an alarm outside the event is no detection and gives no lead", () => {
  const c = load("a"), was = clocks(Object.assign(make(c, E), { state: { ...fresh(), done: true, far: 142 } })); assert.equal(was.detect_seconds, 99); c.label = { ...c.label, end: c.label.start + 60 }; const a = clocks(Object.assign(make(c, E), { state: { ...fresh(), done: true, far: 142 } })); assert.equal(a.v6, null); assert.deepEqual([a.lead_seconds, a.detect_seconds, a.name_seconds], [null, null, null]); assert.ok(a.placed.v6.includes("late")); assert.match(a.lead, /v6 missed it/);
});
test("item 3: with no reading during the loss, nobody missed it", () => { const c = load("a"); c.t0 && c.y.forEach((_, i) => { const t = c.t0 + i * 10; if (t > c.label.start - 20 && t < c.label.end + 20) for (const n of ["y", "v", "i"]) c[n][i] = null; }); const a = clocks(Object.assign(make(c, E), { state: { ...fresh(), done: true, far: 142 } })); assert.match(a.lead, /no readings during the loss/); assert.ok(a.rows[1].join().includes("Nobody could tell")); });
test("item 3: a stop that began before the scan is counted from its edge and says so", () => { const v = made(2016, (c) => { c.scan = [150, 2016]; c.y.fill(0.5, 140, 143); c.y.fill(0, 140, 170); }); Object.assign(v.state, { final: true }); const a = clocks(v).apart.find((x) => x[0] === "Full stop"); assert.match(a[1], /^Before /); assert.match(a[2], /^1 h 40 min in all/); });
test("item 3: time to name equals running every prefix", () => {
  for (const key of ["a", "c", "f"]) { const v = make(load(key), E); Object.assign(v.state, { done: true, far: 60, final: true }); const L = v.c.label, first = clocks(v).v6.k, stop = v.to; let slow = null; for (let k = first; k < stop && slow === null; k++) { if (place(v.s.t[k] + v.s.step, L) !== "in") break; if (E.detect.detect(upTo(v.s, k), E.spec).hypotheses.slice().sort((x, y) => y.score - x.score)[0]?.id === L.type) slow = k; } v.named = undefined; assert.equal(named(v, first, stop, L), slow, key); assert.ok(slow > first); }
});
test("item 9: the page keeps a few detector results, not one per position", () => { const v = make(load("f"), E); for (let i = 0; i < 80; i++) v.seen(v.view[i * 20]); assert.ok(v.memo.size <= 4); const a = v.seen(v.view[400]); assert.equal(v.seen(v.view[400]), a); });
test("the daily view keeps local clock time when daylight saving ends, and an empty view has a page", async () => {
  const day = 288, v = made(10 * day, (c) => { c.t0 = Date.UTC(2021, 10, 4, 7) / 1000; c.scan = [0, 7 * day]; }), hr = new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles", hour: "numeric", hourCycle: "h23" }), h = new Set(v.view.map((k) => +hr.format(v.s.t[k] * 1000))); assert.deepEqual([Math.min(...h), Math.max(...h)], [6, 19]);
  const e = made(300, (c) => { c.scan = [0, 30]; }); e.state = fresh(); keep(e); assert.ok((await v6("case", "yours")).textContent.includes("Nothing to show."));
});
test("declared electrical columns stay arrays, even when empty", () => { const v = made(300, (c) => { for (const n of ["v", "i", "v_ref", "i_ref"]) c[n] = Array(300).fill(null); }), s = upTo(v.s, 20); for (const n of ["v", "i", "v_ref", "i_ref"]) assert.ok(Array.isArray(s[n]) && s[n].length === 21); });
test("an old ranking shows its date, and nothing speaks for a reading that cannot be judged", async () => {
  const v = make(load("c"), E); keep(v); Object.assign(v.state, { done: true, far: 60, mark: 60 }); const n = await v6("case", "c"), s = n.all((x) => x.attrs.type === "range")[0]; s.value = s.attrs.max; s.on.input({ target: s }); await settle(); const t = n.textContent; assert.match(t, /Based on readings up to Sep \d+, .{1,12}, .* earlier\. The reading at this moment cannot be judged/);
});
test("both exports stop at the cut, and the shared one names no place or file", async () => {
  const v = made(2100, (c) => { c.source = c.upload.name = "SECRET-FILE.csv"; c.site = "SECRET-SITE"; c.unit = "SECRET-CIRCUIT"; }), got = [], was = URL.createObjectURL; keep(v); P.lock(v); URL.createObjectURL = (b) => { got.push(b); return "blob:x"; }; El.prototype.click = El.prototype.remove = () => {}; URL.revokeObjectURL = () => {}; const n = await v6("retest", "yours"); await press(n, "Export for replay"); await press(n, "Export for sharing"); URL.createObjectURL = was;
  const [full, share] = await Promise.all(got.map((b) => b.text())); assert.ok(full.includes("SECRET-FILE") && n.textContent.includes("Keep it private")); assert.ok(!share.includes("SECRET")); assert.equal(JSON.parse(full).retest.decision.action, "wait"); assert.equal(JSON.parse(share).retest.decision.action, "wait");
});
test("a retest window's position is a reading of the recording, so the chart marks it at its own time", async () => {
  const { forget, openCase } = await import("../app/src/v6/data.js");
  for (const key of ["c", "f"]) { forget(key); const v = await openCase(key); Object.assign(v.state, { done: true, far: v.view.length - 1 }); P.runAll(v); const w = P.stateOf(v, v.s.t.length).windows; assert.ok(w.length); for (const x of w) assert.equal(v.s.t[x.index - 1] + v.s.step, x.end, key); }
});

test("fresh review 1: output that keeps dropping to zero never clears, in a stop watch or a retest", () => {
  const stutter = (from, days) => (c) => { for (let i = 150; i < 146 + days * 288; i++) if (i % 3) c.y[i] = 0; if (from) { c.y.fill(0.35, 130, 143); c.light.fill(0.8); } };
  for (const [name, edit, kind] of [["stop watch", stutter(0, 5), "stop_watch"], ["retest", stutter(1, 5), "retest"]]) { const v = made(2200, edit), r = walk(v); assert.deepEqual([r.kind, r.action, r.code], [kind, "hold", "zeros"], name); assert.ok(days(v, r) < 0.1, name); assert.match(r.reason, /near zero for 15 minutes in all/); }
  const dim = made(2200, (c) => { both(c, 400, 1400, 0.19); c.y.fill(0, 400, 1400); }); assert.deepEqual(end(dim), ["stop_watch", "hold", "zeros"], "dead for days while the neighbours make 19%");
  const two = made(2200, (c) => { c.y[300] = 0; c.y[700] = 0; }); assert.deepEqual(end(two), ["stop_watch", "clear", "met"], "two lone zeros in five days are not 15 minutes");
  const later = made(2200, (c) => { for (const i of [300, 700, 1100]) c.y[i] = 0; }); assert.equal(end(later)[1], "hold"); assert.equal(P.stateOf(later).index, 1101, "it holds when the third one is in, not before");
  const night = made(2200, (c) => both(c, 300, 400, 0)); assert.equal(end(night)[1], "clear", "everything dark together is not this circuit's stop");
});
test("fresh review 11: page, record and reason use one word for clear", async () => { const v = made(); keep(v); walk(v); const rec = await buildV6(v); assert.match(rec.retest.decision.reason, /^Ready for a person to review\./); assert.ok(!/person to close/.test(JSON.stringify(rec.retest))); });
test("fresh review 1, wider: output that keeps dipping partway never clears either", () => {
  for (const part of [false, true]) for (const [low, dip] of [[0.03, (i) => i % 3], [0.25, (i) => i % 3], [0.25, (i) => i % 4 === 0], [0.4, (i) => i % 3], [0.4, (i) => i % 4 === 0]]) {
    const v = made(2200, (c) => { if (part) { c.y.fill(0.35, 130, 143); c.light.fill(0.8); } for (let i = 150; i < 146 + 5 * 288; i++) if (dip(i)) c.y[i] = low; }), r = walk(v); assert.deepEqual([r.action, r.code], ["hold", "unsteady"], `${part} ${low}`); }
  assert.deepEqual(end(made(2200, (c) => { for (let i = 150; i < 146 + 5 * 288; i += 10) c.y[i] = 0.4; })), ["stop_watch", "clear", "met"], "one low reading in ten is ordinary scatter");
});
