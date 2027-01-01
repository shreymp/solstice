// Writes tests/v4_traces.json: the windows, reason and outcome of every built-in case under both methods. node tools/v4_trace.mjs
import { writeFileSync } from "node:fs";
import { choose } from "../app/src/lib/decide.js";
import { run } from "../app/src/v4/study.js";
import { open } from "../tests/open.js";
const out = {};
for (const id of ["md-shadow", "ca-stop", "ca-string", "ca-cleared", "ca-nowindow", "ca-unknown", "ga-stop", "ga-miss"]) for (const m of ["si", "match"]) { const c = open(id); out[`${id}:${m}`] = run(c.s, choose(c.s, m)).trace; }
writeFileSync(new URL("../tests/v4_traces.json", import.meta.url), JSON.stringify(out, null, 1)); console.log("wrote", Object.keys(out).length, "traces");
