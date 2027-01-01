// Write the example case report: the opening case, locked, read, and re-chosen after its later readings and labels are changed.
// usage: node tools/example.mjs     writes docs/example-case/
import { writeFileSync } from "node:fs";
import { SITES } from "../app/src/lib/sites.js";
import { choose, decide } from "../app/src/lib/decide.js";
import { buildRecord } from "../app/src/record.js";
import { open } from "../tests/open.js";
const c = open("md-shadow"); Object.assign(c, { siteInfo: SITES[c.site], lightKind: "model", peers: [2, 3, 4, 5, 6, 7] }); c.locked.si = "2026-12-23T00:00:00.000Z";
const rec = buildRecord(c), out = (f, x) => writeFileSync(new URL(`../docs/example-case/${f}`, import.meta.url), x);
const when = (p) => p.windows.map((e) => `${c.date(c.s.t[e - 5])}, ${c.clock(c.s.t[e - 5])}`).join("; ").replaceAll("\u00a0", " "), late = c.s.t.map((t) => t >= c.s.now);
const swaps = [["As recorded", (v) => v], ["Every later reading set to zero", () => 0], ["Every later reading set to match the neighbors exactly", (v, i) => c.s.m[i]], ["Every later reading blank", () => NaN]];
const rows = swaps.map(([name, f]) => { const s = { ...c.s, y: c.s.y.map((v, i) => (late[i] ? f(v, i) : v)) }, p = choose(s); return `| ${name} | ${when(p)} | ${decide(s, p).outcome} |`; });
const relabel = (() => { const d = { ...c, evaluation: false, pattern: "Loss stayed away", later: "changed" }; return when(choose(d.s)); })();
const x = rec.readings[0], pc = (v) => (v === null ? "missing" : `${(v * 100).toFixed(1)}%`);
out("record.json", JSON.stringify(rec, null, 1));
out("REPORT.md", `# Example case: the cloud and the carport

Made by \`node tools/example.mjs\`. Check it with \`node tools/replay.mjs docs/example-case/record.json\`.

**Question.** On March 9, 2018 circuit 1 of NIST's carport array made 56% of what its neighbors made. At 4:15 PM it matched them. Was it fixed?

**Finding: ${rec.finding}.** ${rec.because}

| | |
|---|---|
| During the alert | ${c.pct(c.low)} of neighbors |
| When it seemed to clear | ${c.pct(c.k)}, while its own power fell from ${c.own(c.low)} to ${c.own(c.k)} kW |
| Retest times chosen | ${rec.chosen_retests.map((r) => r.local).join("; ").replaceAll("\u00a0", " ")} |
| First retest, share of rated power | circuit ${x.observed.map(pc).join(", ")}. Healthy at least ${x.healthy_low.map(pc).join(", ")} |
| Next | ${rec.next_action} |

**What it does not show.** Nothing here was broken or repaired. A nearby building shades this circuit on winter afternoons.

## The choice does not use later readings

${c.s.t.filter((_, i) => late[i]).length} later readings of this circuit were replaced and the times chosen again.

| Later readings | Times chosen | What the retest then finds |
|---|---|---|
${rows.join("\n")}

Changing the case's label, notes and evaluation flag instead gives the same times: ${relabel === when(c.plan("si")) ? "yes" : "NO"}. The rule takes no label as input. The finding changes when the readings change, as it should. The times do not.
`);
console.log(rows.join("\n"), relabel === when(c.plan("si")));
