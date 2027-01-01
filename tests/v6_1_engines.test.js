// Item 9: a file the scan does not need must not stop the scan. It breaks only the part that uses it, and says which file is missing.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
class El { constructor(tag) { this.tag = tag; this.kids = []; this.attrs = {}; this.on = {}; this.style = {}; this.isConnected = false; } setAttribute(k, v) { this.attrs[k] = String(v); } getAttribute(k) { return this.attrs[k]; } removeAttribute(k) { delete this.attrs[k]; } addEventListener(k, f) { this.on[k] = f; } append(...k) { this.kids.push(...k); } replaceChildren(...k) { this.kids = k; } replaceWith() {} focus() {} getBoundingClientRect() { return { width: 900, height: 430, left: 0, top: 0 }; } get value() { return this.attrs.value; } set value(v) { this.attrs.value = String(v); } get lastChild() { return this.kids.at(-1); } get children() { return this.kids; }
  get textContent() { return this.kids.map((k) => (k instanceof El ? k.textContent : String(k))).join(" "); } set textContent(v) { this.kids = [v]; } all(f) { return this.kids.flatMap((k) => (k instanceof El ? [...(f(k) ? [k] : []), ...k.all(f)] : [])); } querySelector(q) { return this.all((x) => (q[0] === "." ? (x.attrs.class ?? "").split(" ").includes(q.slice(1)) : x.tag === q))[0] ?? null; } }
globalThis.SVGElement = class {}; globalThis.requestAnimationFrame = () => {}; globalThis.matchMedia = () => ({ matches: true }); globalThis.location = { hash: "" }; globalThis.ResizeObserver = class { observe() {} };
globalThis.document = { createElement: (t) => new El(t), createElementNS: (n, t) => new El(t), getElementById: () => new El("div"), querySelector: () => null, body: new El("body") };
const asked = [], app = (p) => readFileSync(new URL(`../app/${p}`, import.meta.url), "utf8"); globalThis.fetch = async (p) => { asked.push(p); return { ok: true, json: async () => JSON.parse(app(p)) }; };
const { ENGINES, engines } = await import("../app/src/v6/engines.js"), { make } = await import("../app/src/v6/data.js"), { clocks } = await import("../app/src/v6/clocks.js");
const without = async (names, use) => { const was = { ...ENGINES }; try { for (const n of names) ENGINES[n] = async () => { throw new Error("gone"); }; return await use(); } finally { Object.assign(ENGINES, was); } }, C = () => JSON.parse(app("data/v6_1/cases/c.json"));
test("the trained model file is never asked for", async () => { asked.length = 0; await engines(); assert.ok(!asked.some((p) => p.includes("model_b")), asked.join()); });
test("the scan and its clocks work with every optional file missing", () => without(["visibility", "table", "recover"], async () => {
  const E = await engines(), v = make(C(), E); Object.assign(v.state, { done: true, far: v.view.length - 1 }); assert.ok(clocks(v).v6);
  for (const n of ["visibility", "table", "recover"]) assert.throws(() => E[n], new RegExp(`The v6 ${n} file did not load \\(gone\\)`));
}));
test("one missing file leaves the others alone, and the next call tries again", async () => { await without(["table"], async () => { const E = await engines(); assert.ok(E.recover.VERSION && E.visibility.pickRetest); assert.throws(() => E.table, /table file did not load/); }); assert.ok((await engines()).table.bins); });
test("without the detector or its settings nothing opens", async () => { for (const n of ["detect", "spec"]) await without([n], () => assert.rejects(engines, new RegExp(`The v6 ${n} file did not load`))); });
test("the pages keep working around a missing file and say which one it is", () => without(["visibility", "table", "recover"], async () => {
  const { v6 } = await import("../app/src/v6/index.js"), { forget, openCase } = await import("../app/src/v6/data.js"), { buildV6 } = await import("../app/src/v6/record.js"), press = (n, w) => n.all((x) => x.tag === "button" && x.textContent.trim().startsWith(w))[0].on.click(); forget("c");
  const n = await v6("case", "c"); press(n, "Something is wrong now"); await new Promise((r) => setTimeout(r, 90)); const t = n.textContent; assert.ok(t.includes("What could explain it") && t.includes("Where this comes from"), "the explanations are gone"); assert.match(t, /The v6 (visibility|table) file did not load/);
  const r = await buildV6(await openCase("c")); assert.deepEqual([r.engines.visibility, r.engines.recover, r.engines.visibility_sha256], [null, null, null]); assert.match((await v6("retest", "c")).textContent, /cannot start\. The v6 recover file did not load \(gone\)/); forget("c");
}));
