// The v6 demo in one command: npm run demo:v6. Replays the six measured recordings through the app's own code, checks each against the evaluator's saved
// alarms, then serves the page. `node tools/v6_demo.mjs --check` stops after the check. Exits 1 if the app and the evaluator disagree.
import { execFileSync, spawn } from "node:child_process";
import { readFileSync } from "node:fs";
const root = new URL("../", import.meta.url), web = globalThis.fetch;
globalThis.fetch = async (p, o) => (/^data\//.test(p) ? { ok: true, json: async () => JSON.parse(readFileSync(new URL(`app/${p}`, root), "utf8")) } : web(p, o));
const { cases, openCase } = await import("../app/src/v6/data.js"), { clocks, place } = await import("../app/src/v6/clocks.js"), { buildV6 } = await import("../app/src/v6/record.js"), { runAll, SAYS } = await import("../app/src/v6/plan.js");

// Alarm times the evaluator saved, from the whole streams. Units there count from 0. Farm rival: the change detector capped at its own limit, in the one setting the blind runner carries
// (science/v6/challenge_rival_alarms.py), chosen as v6's shipped setting was: on all inverters before June 2021. Lab rival: the trained classifier with its limit set on other days.
const SAVED = JSON.parse(execFileSync(".venv/bin/python", ["-c", `import json, pandas as pd
r = lambda f, m, p=None: (lambda a: {str(u): sorted(g.t) for u, g in a[(a.method == m) & ((a.operating_point == p) if p else True)].groupby("unit")})(pd.read_parquet(f"results/v6_1/detect/alarms_{f}.parquet"))
print(json.dumps(dict(ca=dict(v6=r("ca_2107", "shipped", "fa0.01"), rival=r("capped_ca", "frozen")), br=dict(v6=r("utfpr", "power", "native"), rival=r("utfpr", "logistic", "fa0")))))`], { cwd: root, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }));
let bad = 0;
for (const { key } of await cases()) {
  const v = await openCase(key), { c, s } = v, a = s.t[v.from], b = s.t[v.to - 1] + s.step, ca = Boolean(c.tz), saved = SAVED[ca ? "ca" : "br"], inside = (m) => (saved[m][c.unit - 1] ?? []).filter((t) => t >= a && t < b);
  const app = v.seen(v.to - 1).alarms.map((x) => x.t).filter((t) => t >= a), same = JSON.stringify(app) === JSON.stringify(inside("v6")); bad += !same;
  Object.assign(v.state, { done: true, far: v.view.length - 1 }); runAll(v);
  const r = await buildV6(v), k = clocks(v), hit = (a) => a.find((t) => c.label.start === null || ["in", "open"].includes(place(t + s.step, c.label))), say = (t) => (t === undefined ? "no alarm in the event" : v.when(t + s.step)), first = hit(app), fired = first !== undefined, names = (h) => h.slice(0, 2).map((x) => x.name).join(", then ") || "none";
  const last = Math.min(v.to - 1, c.label.end === null ? Infinity : v.at(c.label.end) - 1), later = names(v.seen(last).hypotheses);      // the last reading while the loss was labelled
  console.log(`\nCase ${key.toUpperCase()}  ${c.site}, ${c.noun} ${c.unit}\n  Truth, from a separate channel: ${c.label.title}${c.label.start === null ? "" : `, from ${v.when(c.label.start)}`}\n  v6 decision time:   ${say(first)}. Evaluator: ${same ? "same alarms, to the reading" : `DIFFERENT ${inside("v6")}`} (${app.length})\n  Fair rival:         ${ca ? "change detector capped at its limit" : "trained classifier"}, ${say(hit(inside("rival")))}. Ordinary alarm: ${k.ordinary ? say(s.t[k.ordinary.k]) : "never fired"}\n  Result:             ${k.lead}${fired ? `\n  Explanations:       at the alarm: ${names(r.explanations.ranked)}. By the last labelled reading: ${later}` : ""}${fired && r.retest?.decision ? `\n  Recovery watch:     ${SAYS[r.retest.decision.action]}` : ""}\n  Limitation:         ${c.label.uncertainty ?? r.limitations[1]}`);
}
console.log(`\n${bad ? `${bad} recordings DISAGREE with the evaluator` : "All recordings: app and evaluator raise the same alarms at the same readings"}. Development data, not a blind test.`);
if (process.argv.includes("--check") || bad) process.exit(bad ? 1 : 0);
console.log("Opening the page: http://localhost:8765/#/v6   (Ctrl+C stops it)"); spawn("python3", ["serve.py"], { cwd: root, stdio: "inherit" });
