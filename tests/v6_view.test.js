// The v6 pages must build from the real files without a browser, hide the answer until the visitor commits, and never print a broken number.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
class El { constructor(tag) { this.tag = tag; this.kids = []; this.attrs = {}; this.on = {}; this.style = {}; this.isConnected = false; } setAttribute(k, v) { this.attrs[k] = String(v); } getAttribute(k) { return this.attrs[k]; } removeAttribute(k) { delete this.attrs[k]; } addEventListener(k, f) { this.on[k] = f; } append(...k) { this.kids.push(...k); } replaceChildren(...k) { this.kids = k; } replaceWith() {} focus() {} getBoundingClientRect() { return { width: 900, height: 430, left: 0, top: 0 }; } get value() { return this.attrs.value; } set value(v) { this.attrs.value = String(v); } get lastChild() { return this.kids.at(-1); } get children() { return this.kids; }
  get textContent() { return this.kids.map((k) => (k instanceof El ? k.textContent : String(k))).join(" "); } set textContent(v) { this.kids = [v]; } all(f) { return this.kids.flatMap((k) => (k instanceof El ? [...(f(k) ? [k] : []), ...k.all(f)] : [])); } querySelector(q) { return this.all((x) => (q[0] === "." ? (x.attrs.class ?? "").split(" ").includes(q.slice(1)) : x.tag === q))[0] ?? null; } }
globalThis.SVGElement = class {}; globalThis.requestAnimationFrame = () => {}; globalThis.matchMedia = () => ({ matches: true }); globalThis.location = { hash: "" }; globalThis.ResizeObserver = class { observe() {} };
globalThis.document = { createElement: (t) => new El(t), createElementNS: (n, t) => new El(t), getElementById: () => new El("div"), querySelector: () => null, body: new El("body") };
const file = (p) => readFileSync(new URL("../app/" + p, import.meta.url), "utf8");
globalThis.fetch = async (p) => ({ ok: true, json: async () => JSON.parse(file(p)), text: async () => file(p) });
const { v6 } = await import("../app/src/v6/index.js"), { openCase, forget, ordinary } = await import("../app/src/v6/data.js"), { alertOf, finish, labelOf, lock, METHOD, next, pending, simple, stateOf } = await import("../app/src/v6/plan.js"), { check, toRecording } = await import("../app/src/v6/upload.js"), { guessRole, parse } = await import("../app/src/lib/csv.js");
const index = JSON.parse(file("data/v6_1/cases/index.json")), raw = (k) => JSON.parse(file(`data/v6_1/cases/${k}.json`));
const sane = (t, where) => assert.ok(!/NaN|undefined|\bnull\b|Infinity|\[object/.test(t), `${where}: ${(t.match(/.{0,40}(NaN|undefined|\bnull\b|Infinity|\[object).{0,20}/) ?? [])[0]}`);
const button = (n, words) => n.all((x) => x.tag === "button" && x.textContent.trim().startsWith(words))[0], press = (n, words) => { const b = button(n, words); assert.ok(b, `no button “${words}”`); return b.on.click(); }, slide = (n, i) => { const s = n.all((x) => x.attrs.type === "range")[0]; s.value = i; s.on.input({ target: s }); };
const watchOn = (n) => { let i = 0; while (button(n, "Keep watching")) { assert.ok(i++ < 12); press(n, "Keep watching"); } return i; }, done = async (k) => { forget(k); const v = await openCase(k); v.state.done = true; lock(v); while (stateOf(v).phase === "watching") next(v); assert.ok(finish(v)); return v; };
const settle = () => new Promise((r) => setTimeout(r, 90));

for (const { key, clocks } of index) test(`scan ${key}: nothing is given away before the answer`, async () => {
  forget(key); const n = await v6("case", key), c = raw(key), L = c.label; let t = n.textContent; sane(t, key);
  assert.ok(t.includes(clocks ? "Can you spot the defect before the alarm?" : "Would this loss be visible right now?"));
  for (const x of [L.title, L.note, L.uncertainty, "Ordinary alarm", "v6 raised", "What could explain", "Control", "Inferred", "Documented"]) assert.ok(!t.includes(x), `“${x}” was on the page before the answer`);
  // The last drawn point is the cursor's: every line ends at or before it.
  const v = await openCase(key), view = v.view, at = Math.floor(view.length / 3); slide(n, at);
  const X = (d) => Math.max(...[...d.matchAll(/[ML]([\d.]+),/g)].map((m) => +m[1])), limit = 46 + ((900 - 60) * at) / (view.length - 1) + 0.1, paths = n.all((x) => x.tag === "path" && (x.attrs.class ?? "").startsWith("trace") && x.attrs.d); assert.ok(paths.length); for (const p of paths) assert.ok(X(p.attrs.d) <= limit, "a line runs past the cursor");
  assert.ok(n.textContent.includes("Not reached yet")); assert.equal(button(n, "Nothing looks wrong").disabled, true, "no verdict on an unseen recording");
  slide(n, view.length - 1); press(n, "Nothing looks wrong"); await settle(); t = n.textContent; sane(t, key);
  const now = labelOf(v); if (pending(v)) assert.ok(!t.includes(L.note) && !t.includes(L.wait), "the label's note and end wait for the retest"); for (const x of [now.title, now.note, "Ordinary alarm: 10% low for 15 minutes", "What could explain it", "Unknown", c.source, c.licence, "never certifies a repair"]) assert.ok(t.includes(x), `missing after the answer: ${x}`);
  for (const i of [0, at, view.length - 1]) { slide(n, i); await settle(); sane(n.textContent, `${key} at ${i}`); }
});
test("an unknown address opens the first recording, and a retest without a scan says so", async () => { forget("c"); assert.ok((await v6("case", "nope")).textContent.includes("Recording A")); assert.ok((await v6("retest", "c")).textContent.includes("Scan it first.")); });
test("the first readings of a recording decide its past: the engine sees nothing past the cursor", async () => {
  const v = await openCase("c"), k = v.view[Math.floor(v.view.length * 0.7)], a = JSON.stringify(v.seen(k)); v.memo.clear(); const y = v.s.y; v.s.y = y.map((x, i) => (i > k ? Math.random() : x)); assert.equal(JSON.stringify(v.seen(k)), a); v.s.y = y; v.memo.clear();
});
test("retest: choose, lock, scramble, reveal, compare", async () => {
  forget("c"); const s = await v6("case", "c"), v = await openCase("c"); press(s, "Something is wrong now"); const n = await v6("retest", "c"); let t = n.textContent; sane(t, "retest"); assert.ok(t.includes("Choose before you look") && !t.includes("The label:") && !t.includes("Against simple rules"));
  press(n, "Lock the retest"); t = n.textContent; sane(t, "locked"); assert.ok(t.includes("None. A retest gets its time only when") && !t.includes("The label:") && !t.includes("Against simple rules")); press(n, "Scramble"); assert.ok(n.textContent.includes("Same answer."));
  assert.equal(watchOn(n), 2); t = n.textContent; sane(t, "decided"); assert.ok(t.includes("Not decided by then") && !t.includes("The label:") && !t.includes("Against the label") && !t.replaceAll("\u00a0", " ").includes("Sep 18, 10:30")); press(n, "Scramble"); assert.ok(n.textContent.includes("Same answer.")); press(n, "Show the label"); t = n.textContent; sane(t, "revealed"); assert.ok(t.replaceAll("\u00a0", " ").includes("Sep 18, 10:30")); assert.ok(t.includes("The label:") && t.includes("Against simple rules") && t.includes("never certifies a repair"));
});
test("a missing reading in a retest stays missing and never passes", async () => {
  forget("c"); const v = await openCase("c"); lock(v); const [w] = stateOf(v, v.s.t.length).windows, y = v.s.y.slice(); v.s.y = y.map((x, i) => (v.s.t[i] >= w.from && v.s.t[i] < w.end ? null : x)); lock(v); const r = stateOf(v, v.s.t.length), first = r.log.find((x) => x.kind === "retest"); assert.equal(first.verdict, "missing"); assert.deepEqual(r.windows[0], w); v.s.y = y; forget("c");
});
test("the retest starts at the study's own clearing moment", async () => {
  const lab = JSON.parse(readFileSync(new URL("../results/v5/partial_labels.json", import.meta.url))).ca_2107["ca:13:2021-08-30:restored"], meta = JSON.parse(readFileSync(new URL("../data/work/v5/ca_2107_episodes.json", import.meta.url))).meta, v = await openCase("c"); assert.equal(v.s.t[alertOf(v).clear], meta.t0 + lab.clear * 300);
});
test("the page's retest decides when the saved study decided", async () => {
  const D = JSON.parse(readFileSync(new URL("../results/v6_1/recovery/decisions.json", import.meta.url))).decisions.filter((x) => x.episode_or_stream === "ca:13:2021-08-30:restored"), v = await done("c"), r = stateOf(v), rules = simple(v), at = (m) => { const d = D.find((x) => x.method === m); return [d.action, Date.parse(d.decided_at) / 1000]; };
  const same = (x, m) => { const [action, t] = at(m); assert.equal(x.at, t, m); assert.equal(x.action === "close" ? "clear" : x.action, action, m); }; same(r, METHOD); for (const x of rules) same(x, x.id); assert.deepEqual(rules.slice(0, 2).map((x) => new Date(x.at * 1000).toISOString().slice(11, 16)), ["18:15", "18:30"]);
});
test("recording F's retest and rules also decide when the saved study decided", async () => {
  const D = JSON.parse(readFileSync(new URL("../results/v6_1/recovery/decisions.json", import.meta.url))).decisions.filter((x) => x.episode_or_stream === "ca:9:2021-07-11:persistent"), v = await done("f"); for (const x of [{ ...stateOf(v), id: METHOD }, ...simple(v)]) { const d = D.find((q) => q.method === x.id); assert.deepEqual([x.action, x.at], [d.action, Date.parse(d.decided_at) / 1000], x.id); } const w0 = simple(v)[1]; assert.deepEqual([w0.action, w0.at - v.s.t[alertOf(v).clear]], ["wait", 7 * 86400]);
});
test("a short excerpt raises the same v6 alarms as the whole stream", async () => {
  const want = JSON.parse(readFileSync(new URL("./fixtures_v6/case_alarms.json", import.meta.url))); assert.deepEqual(Object.keys(want).sort(), index.map((x) => x.key));
  for (const { key } of index) { const v = await openCase(key), lo = v.s.t[v.from]; assert.deepEqual(v.seen(v.to - 1).alarms.map((x) => x.t).filter((t) => t >= lo), want[key], key); }
});
test("where the return is not dated, no rule is called right or wrong", async () => {
  forget("f"); const s = await v6("case", "f"); press(s, "Something is wrong now"); const n = await v6("retest", "f"); press(n, "Lock the retest"); watchOn(n); press(n, "Show the label"); const t = n.textContent; sane(t, "f"); assert.ok(!t.includes("DC current was normal by then") && !t.includes("Too careful"));
});
test("the ordinary alarm needs 15 minutes in a row, and a gap starts it again", () => { const s = (y) => ({ step: 300, t: y.map((_, i) => i * 300), y, ref: y.map(() => 0.5) }); assert.deepEqual(ordinary(s([0.5, 0.4, 0.4, 0.4])), [3]); assert.deepEqual(ordinary(s([0.4, 0.4, null, 0.4, 0.4])), []); assert.deepEqual(ordinary(s([0.46, 0.46, 0.46])), []); });
test("the map: no number without support, and it says it is not a chance of repair", async () => {
  const n = await v6("map"), t = n.textContent, T = JSON.parse(file("data/v6_1/visibility.json")); sane(t, "map"); assert.ok(t.includes("It is not a chance that anything is repaired"));
  const cells = n.all((x) => x.tag === "td"), none = cells.filter((x) => x.attrs.class === "none"); assert.equal(cells.length, (T.bins.light.length - 1) * (T.bins.output.length - 1)); assert.equal(cells.length - none.length, T.model_c.filter((r) => r.type === "string_loss" && r.supported).length); assert.ok(t.includes("flagged by the v6 alarm"));
  n.all((x) => x.attrs.value === "conventional")[0].on.change(); const u = n.textContent; sane(u, "map, ordinary alarm"); assert.ok(u.includes("flagged by the ordinary alarm") && u.includes("off when neighbors make under 20%")); for (const x of none) assert.ok(!/\d/.test(x.textContent));
});
const settings = (text) => { const { header } = parse(text), roles = header.map(guessRole); return { roles, unit: "kW", tz: "America/Los_Angeles", dates: null, lat: 38.9963, lon: -122.1341, tilt: 25, azimuth: 180, capacity: Object.fromEntries(header.filter((_, i) => roles[i] === "power").map((x) => [x, 37.2])) }; };
test("the sample file scans, and the broken one says what to fix", async () => {
  const good = file("data/v6_1/samples/sample.csv"), a = check(good, settings(good)); assert.deepEqual(a.stops, []); const c = toRecording(a.q, settings(good), 4, Date.UTC(2022, 5, 25, 7) / 1000, "sample.csv", "x"); assert.equal(c.y.length, c.n); assert.ok(c.light.slice(c.scan[0]).some((x) => x !== null)); assert.equal(c.scan[1] - c.scan[0], 7 * 288);
  const bad = file("data/v6_1/samples/flawed.csv"), b = check(bad, settings(bad)); assert.ok(b.stops.some((x) => x.includes("Inverter C kW") && x.includes("Check the unit"))); sane(b.stops.join(" "), "flawed");
});
test("the visibility answer is about a loss the map has counted", async () => {
  forget("c"); const n = await v6("case", "c"); press(n, "Something is wrong now"); await settle(); assert.match(n.textContent, /If this were a missing string: moments like this were flagged by the v6 alarm in \d+% of readings/);
});
test("a file's brightness never uses later readings", () => {
  const text = file("data/v6_1/samples/sample.csv"), set = settings(text), q = check(text, set).q, start = Date.UTC(2022, 5, 25, 7) / 1000, a = toRecording(q, set, 4, start, "s", "x"), k = a.scan[0] + 300, i = q.t.indexOf(a.t0 + k * 300); for (const col of q.N) for (let j = i; j < col.length; j++) col[j] *= 0.3; const b = toRecording(q, set, 4, start, "s", "x"); for (const n of ["light", "ref", "spread", "y"]) assert.deepEqual(b[n].slice(0, k), a[n].slice(0, k), n);
});
test("the file page opens", async () => { sane((await v6("file")).textContent, "file"); });

const { FILES, load, summarize } = await import("../tools/v6_export.mjs"), src = () => Object.fromEntries(Object.entries(FILES).map(([k, p]) => [k, JSON.parse(readFileSync(new URL("../" + p, import.meta.url), "utf8").replace(/: NaN/g, ": null"))]));
test("the results page prints the evaluator's current files, every question and every limit", async () => {
  const S = JSON.parse(file("data/v6_1/summary.json")); assert.deepEqual(S, JSON.parse(JSON.stringify(load())), "stale: run node tools/v6_export.mjs"); const t = (await v6("results")).textContent; sane(t, "results");
  for (const q of S.questions) for (const x of [q.ask, q.answer, ...q.table.rows.flat()].filter(Boolean)) assert.ok(t.includes(x), x); for (const x of [S.headline, S.weakest, ...S.limits]) assert.ok(t.includes(x), x);
  const M = src().S.primary_1_california.methods["rule @ fa0.01"]; assert.ok(t.includes(`${M.false_alarms} of ${M.healthy_days.toLocaleString("en-US")}`));
});
test("where v6 lost, the results page says so", () => {
  const x = summarize(src()), q = x.questions[0], part = Object.fromEntries(q.more.rows.map((r) => [r[0], r.at(-1)])); assert.equal(part["Fixed window of 36 readings"], "Faster than v6"); assert.match(q.say, /Simpler versions of v6 were faster than v6/); assert.match(q.say, /After the scores were seen, the change detector was tuned again/);
  assert.match(x.questions[2].say, /26 of the 28 trials lasted less than that/); assert.match(x.retest_note, /18 of 23 real returns, and the older v5 rule recognized 20\. So it is stricter, not better/);
});
test("a day nobody could judge is never called healthy", async () => { for (const [k, days] of [["b", ["Jul 30"]], ["e", ["Jul 23", "Jul 24"]]]) { forget(k); let n = await v6("case", k); slide(n, (await openCase(k)).view.length - 1); press(n, "Nothing looks wrong"); await settle(); const v = await openCase(k); assert.ok(!/Nothing was wrong/.test(n.textContent)); lock(v); while (stateOf(v).phase === "watching") next(v); finish(v); n = await v6("case", k); await settle(); for (const d of days) assert.ok(n.textContent.includes(d) && n.textContent.includes("could not be judged")); assert.ok(!/Nothing was wrong/.test(n.textContent)); } });
test("Play with reduced motion makes one jump and stops", async () => { forget("c"); const n = await v6("case", "c"), s = n.all((x) => x.attrs.type === "range")[0], a = +s.value; press(n, "Play"); const b = +s.value; assert.ok(b > a); await settle(); assert.equal(+s.value, b); });
test("verdicts follow the scores: a loss is said plainly, a tie is no win, a missing score is no result", () => {
  const L = "primary_1_at_0.05_locked_v6_is_boosted", lose = src(); lose.S[L].verdict = "no advantage shown"; for (const k in lose.S.primary_1_california.verdict) lose.S.primary_1_california.verdict[k] = "no advantage shown"; const a = summarize(lose); assert.equal(a.headline, "v6 did not beat the simple rules."); assert.ok(a.questions[0].answer.startsWith("No."));
  const win = src(); win.S[L].verdict = "advantage"; for (const k in win.S.primary_1_california.verdict) win.S.primary_1_california.verdict[k] = "advantage"; for (const m of ["v6 no models", "fixed0.005 @ past peer brightness", "learned @ past peer brightness"]) { win.S.primary_2_recovery.v6_minus_rival.md_canopy.persistent[m].held_difference.ci95 = [0.01, 0.02]; win.S.primary_2_recovery.v6_minus_rival.ca_2107.restored[m].closed_difference.value = 0; } assert.match(summarize(win).questions[0].answer, /^No\. It won 2 of 2 planned comparisons, and a fairer rival then showed no clear difference/); delete win.rivals; assert.equal(summarize(win).headline, "v6 beat the simple rules in both main tests.");
  win.S.primary_2_recovery.v6_minus_rival.ca_2107.restored["v6 no models"].closed_difference.value = -0.01; assert.equal(summarize(win).questions[1].answer, "No. The app uses the copy with no trained model.");
  const none = src(); delete none.S.primary_2_recovery; delete none.S.utfpr_trials; const c = summarize(none); assert.equal(c.headline, "The scores are not complete."); assert.equal(c.questions[1].answer, "Not scored.");
});
test("a dead circuit and a dead site are said out loud, not reported as no alarm", async () => {
  const { check, toRecording } = await import("../app/src/v6/upload.js"), { guessRole, parse } = await import("../app/src/lib/csv.js"), { make } = await import("../app/src/v6/data.js"), { engines } = await import("../app/src/v6/engines.js"), { clocks } = await import("../app/src/v6/clocks.js"), { runAll } = await import("../app/src/v6/plan.js");
  const lines = file("data/v6_1/samples/sample.csv").trim().split("\n"), head = lines[0].split(","), roles = head.map(guessRole), set = { roles, unit: "kW", tz: "America/Los_Angeles", dates: null, lat: 38.9963, lon: -122.1341, tilt: 25, azimuth: 180, capacity: Object.fromEntries(head.slice(1).map((x) => [x, 37.2])) }, E = await engines(), late = Math.floor(lines.length * 0.85);
  const run = (zero) => { const text = lines.map((l, i) => (i < late ? l : l.split(",").map((x, j) => (j && zero(j) ? "0" : x)).join(","))).join("\n"), v = make(toRecording(check(text, set).q, set, 0, Date.UTC(2022, 5, 25, 7) / 1000, "x.csv", "x"), E); Object.assign(v.state, { done: true, far: v.view.length - 1 }); runAll(v); return clocks(v); };
  assert.ok(!/stop completely/.test(run(() => false).lead));      // the sample has a real 20-minute stop: listed, not headlined
  const one = run((j) => j === 1); assert.equal(one.apart[0][0], "Full stop"); assert.match(one.lead, /stop completely/);
  const site = run(() => true); assert.equal(site.apart.at(-1)[0], "Not compared"); assert.match(site.lead, /all read zero/);
});
