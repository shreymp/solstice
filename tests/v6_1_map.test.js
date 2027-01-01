// The visibility map says zero, too few and out of scope apart, on the map page and beside a recording.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
class El { constructor(tag) { this.tag = tag; this.kids = []; this.attrs = {}; this.on = {}; this.style = {}; } setAttribute(k, v) { this.attrs[k] = String(v); } getAttribute(k) { return this.attrs[k]; } removeAttribute(k) { delete this.attrs[k]; } addEventListener(k, f) { this.on[k] = f; } append(...k) { this.kids.push(...k); } appendChild(k) { this.kids.push(k); return k; } replaceChildren(...k) { this.kids = k; }
  get textContent() { return this.kids.map((k) => (k instanceof El ? k.textContent : String(k))).join(" "); } set textContent(v) { this.kids = [v]; } all(f) { return this.kids.flatMap((k) => (k instanceof El ? [...(f(k) ? [k] : []), ...k.all(f)] : [])); } }
globalThis.document = { createElement: (t) => new El(t), createElementNS: (n, t) => new El(t), createTextNode: (t) => String(t) }; globalThis.SVGElement = class {}; globalThis.location = { hash: "" };
const read = (p) => readFileSync(new URL("../app/" + p, import.meta.url), "utf8"), T = JSON.parse(read("data/v6_1/visibility.json")); let table = T;
globalThis.fetch = async (p) => ({ ok: true, json: async () => (p.endsWith("v6_1/visibility.json") ? table : JSON.parse(read(p))), text: async () => read(p) });
const { map, showNow } = await import("../app/src/v6/map.js"), { engines } = await import("../app/src/v6/engines.js"), { openCase } = await import("../app/src/v6/data.js"), E = await engines();
const page = async () => { const n = await map(); return { n, head: n.all((x) => x.attrs.role === "status")[0].textContent, cells: n.all((x) => x.tag === "td") }; }, pc = (x) => `${Math.round(100 * x)}%`;

test("the headline covers every judged cell, names the 0% outside the limits, and counts the cells with no number", async () => {
  const { head, cells } = await page(), c = T.coverage.shipped; assert.ok(head.includes(`${pc(c.lowest_in_scope)} to ${pc(c.highest_in_scope)} of readings`), head); assert.ok(head.includes("off when neighbors make under 10% or over 80%: 0% there"), head); const S = T.shipped, sum = (a, k) => a.reduce((t, r) => t + r[k], 0), all = sum(S, "n_intervals"); assert.ok(head.includes(`Over all readings it was on in ${pc(sum(S, "fired") / all)}.`), head); assert.ok(head.includes(`${pc(sum(S.filter((r) => r.status === "out_of_scope"), "n_intervals") / all)} of readings were like that`), head); if (process.env.SHOW) console.log(head);
  assert.ok(head.includes(`${c.cells.too_few} more kinds have too few days`), head);
  assert.equal(cells.filter((x) => x.textContent.includes("Not enough data")).length, c.cells.too_few); assert.equal(cells.filter((x) => x.textContent.includes("Off here by design")).length, c.cells.out_of_scope);
});
test("a judged cell that is never flagged is printed as zero and lowers the headline", async () => {
  const was = E.table, zero = structuredClone(T), r = zero.shipped.find((x) => x.status === "counted"); Object.assign(r, { share: 0, lo: 0, hi: 0, fired: 0, status: "zero" }); Object.assign(was, zero);
  const { head, cells } = await page(); assert.match(head, /in 0% to \d+% of readings/); assert.match(head, /In 1 of them it was never on/); assert.equal(cells.filter((x) => x.textContent.includes("Judged, and never on")).length, 1); Object.assign(was, structuredClone(T));
});
test("beside a recording: a share at the farm that was counted, no share anywhere else", async () => {
  const v = await openCase("c"), k = v.view.find((i) => v.s.ref[i] > 0.4 && v.s.ref[i] < 0.6 && v.s.light[i] > 0.9), high = v.view.find((i) => v.s.ref[i] > 0.8 && v.s.light[i] !== null);
  assert.match(showNow(v, k).textContent, /flagged by the v6 alarm in \d+% of readings \(95% range/); if (high !== undefined) assert.match(showNow(v, high).textContent, /in 0% of readings, because it does not judge neighbors under 10% or over 80%/);
  for (const c of [{ ...v.c, key: "yours", source: "2107.csv" }, { ...v.c, source: "another farm" }]) { const t = showNow({ ...v, c, seen: v.seen }, k).textContent; assert.match(t, /^Out of scope/); assert.ok(!/\d+%/.test(t)); }
});
