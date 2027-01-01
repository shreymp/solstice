// Two checks of the performance trend on the 24 recorded circuits. Writes app/data/trend/check.json, which the page prints. usage: node tools/trend_check.mjs
import { readFileSync, writeFileSync } from "node:fs";
import { quantile } from "../app/src/lib/expected.js";
import { analyze, dateOf, monthly, RULES } from "../app/src/lib/trend.js";
const file = (p) => new URL(`../app/data/trend/${p}`, import.meta.url), { start, circuits } = JSON.parse(readFileSync(file("circuits.json"), "utf8")), ok = Number.isFinite;

// 1. Hide the last 12 months, forecast them, count months inside the band. Misses of 5% or more are sudden drops or returns, which no trend can foresee, so they are also counted apart.
function hindcast(back) {
  const out = []; let used = 0;
  for (const { r } of circuits) {
    const all = monthly(start, r), keep = all.length - back, cut = r.findIndex((_, i) => dateOf(start, i).slice(0, 7) === all[keep].name), a = analyze(start, r.slice(0, cut)); if (!a.trend) continue; used++;
    a.trend.next.forEach((b, j) => { const x = all[keep + j]?.v; if (ok(x)) out.push({ off: Math.abs(x - b.v), inside: x >= b.lo && x <= b.hi }); });
  }
  return { used, out, calm: out.filter((o) => o.off < 0.05) };
}
const early = hindcast(2 * RULES.ahead).calm.map((o) => o.off).sort((a, b) => a - b), { used, out: seen, calm } = hindcast(RULES.ahead), yes = (a) => a.filter((o) => o.inside).length;
console.log("WANDER from the year before the test year:", quantile(early, 0.8).toFixed(4), "months", early.length);
// 2. Add a known yearly decline. Only circuits with a trend and no clear decline of their own can show whether it is caught.
const falls = (a) => a.trend && a.trend.hi < RULES.clear, plain = circuits.map((c) => analyze(start, c.r)), fair = circuits.filter((_, i) => plain[i].trend && !falls(plain[i]));
const caught = (rate) => fair.filter(({ r }) => falls(analyze(start, r.map((x, i) => (x === null ? null : x * (1 - rate * (i / 365))))))).length;
const out = { circuits: circuits.length, forecast: { circuits: used, months: seen.length, inside: yes(seen), sudden: seen.length - calm.length, calm: calm.length, calm_inside: yes(calm) }, as_recorded: { with_trend: plain.filter((a) => a.trend).length, falling: plain.filter(falls).length }, added: { circuits: fair.length, one: caught(0.01), two: caught(0.02) }, verdicts: Object.fromEntries(["none", "plan", "sooner", "short"].map((k) => [k, plain.filter((a) => a.verdict === k).length])) };
writeFileSync(file("check.json"), JSON.stringify(out)); console.log(JSON.stringify(out));
if (process.argv[2] === "-v") plain.forEach((a, i) => console.log(i + 1, a.verdict, a.trend && [a.trend.slope, a.trend.lo, a.trend.hi].map((x) => x.toFixed(2)).join(" "), a.volts?.slope.toFixed(2), a.jumps.map((j) => `${a.months[j.i].name}:${j.by.toFixed(2)}`).join(" "), a.faults.recent, a.faults.usual?.toFixed(1)));
