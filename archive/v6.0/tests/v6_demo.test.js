// The app path and the evaluator raise the same alarms on every demo recording.
import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
test("npm run demo:v6 check: app and evaluator agree on all six recordings", () => {
  const out = execFileSync("node", ["tools/v6_demo.mjs", "--check"], { cwd: new URL("../", import.meta.url), encoding: "utf8" });
  assert.equal(out.match(/same alarms, to the reading/g).length, 6); assert.ok(!/DIFFERENT|NaN|undefined/.test(out));
});
