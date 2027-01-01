// The study page must render from the real summary file without a browser: a tiny fake DOM, text only.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
class Node_ { constructor(tag) { this.tag = tag; this.kids = []; this.attrs = {}; } setAttribute(k, v) { this.attrs[k] = v; } addEventListener() {} append(...k) { this.kids.push(...k); } get text() { return this.kids.map((k) => (typeof k === "string" ? k : k.text)).join(" "); } }
globalThis.document = { createElement: (t) => new Node_(t), createElementNS: (n, t) => new Node_(t) }; globalThis.SVGElement = class {};
globalThis.fetch = async (p) => ({ ok: true, json: async () => JSON.parse(readFileSync(new URL("../app/" + p, import.meta.url))) });
const { study } = await import("../app/src/views/study.js");
test("the study page renders, states it is experimental, keeps a person in charge, and shows the limits", async () => {
  const t = (await study()).text;
  for (const need of ["Experimental", "A person decides every alert", "Limits", "Not done yet", "Georgia, exploratory only", "model-free control", "never closes or reopens"]) assert.ok(t.includes(need), need);
  assert.ok(!/NaN|undefined|null/.test(t), "a number did not resolve: " + (t.match(/.{30}(NaN|undefined|null).{30}/) ?? [])[0]);
});
test("the numbers on the page are the numbers in the results file", async () => {
  const S = JSON.parse(readFileSync(new URL("../app/data/v4/summary.json", import.meta.url))), r = JSON.parse(readFileSync(new URL("../results/v4/summary_ca.json", import.meta.url)));
  assert.deepEqual(S.test, r); const t = (await study()).text; assert.ok(t.includes(r.test_scores.app.quiet_per_100.toFixed(1)));
});
