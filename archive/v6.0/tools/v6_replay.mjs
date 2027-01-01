// Rebuild an exported v6 record from its recording and compare every field. usage: node tools/v6_replay.mjs record.json [your.csv]
// The visitor's own inputs (when they answered, how far they had looked, what they revealed) are taken as given. The digest catches edits to those,
// but it is not a signature: someone who rewrites a record can also rewrite its digest.
import { readFileSync } from "node:fs";
const file = (p) => readFileSync(new URL(`../app/${p}`, import.meta.url), "utf8"), web = globalThis.fetch;
globalThis.fetch = async (p, o) => (/^data\//.test(p) ? { ok: true, json: async () => JSON.parse(file(p)) } : web(p, o));
const { cases, make } = await import("../app/src/v6/data.js"), { engines } = await import("../app/src/v6/engines.js"), { buildV6, FORMAT, sha } = await import("../app/src/v6/record.js"), { alertOf, commit } = await import("../app/src/v6/plan.js"), { check, toRecording } = await import("../app/src/v6/upload.js");

/** Names of the fields that differ. Empty means reproduced. */
export async function replay6(rec, csv = null, E = null) {
  if (rec?.format !== FORMAT) return ["format"];
  const { digest, ...body } = rec, bad = digest === (await sha(body)) ? [] : ["digest"]; let c;
  if (rec.upload) { if (csv === null) return [...bad, "upload (give the CSV as the second argument)"]; if ((await sha(csv)) !== rec.upload.sha256) return [...bad, "upload.sha256"]; const { settings, circuit, start, name } = rec.upload, { q, stops } = check(csv, settings); if (stops.length) return [...bad, "upload.settings"]; c = toRecording(q, settings, circuit, start, name, rec.upload.sha256); }
  else { if (!(await cases()).some((x) => x.key === rec.case_key)) return [...bad, "case_key"]; c = JSON.parse(file(`data/v6/cases/${rec.case_key}.json`)); }
  const v = make(c, E ?? (await engines())), w = rec.visitor ?? {}, at = (k) => v.view.indexOf(k); if (at(w.furthest_reading_seen_first) < 0 || (w.marked_reading !== null && at(w.marked_reading) < 0)) return [...bad, "visitor"];
  Object.assign(v.state, { done: true, far: at(w.furthest_reading_seen_first), mark: w.marked_reading === null ? null : at(w.marked_reading), shown: w.windows_revealed }); if (w.retest_locked && alertOf(v)?.clear) v.state.plan = { ...commit(v), locked: true };
  const now = JSON.parse(JSON.stringify(await buildV6(v))); return [...bad, ...Object.keys({ ...body, ...now }).filter((k) => k !== "digest" && JSON.stringify(rec[k]) !== JSON.stringify(now[k]))];
}
if (process.argv[1]?.endsWith("v6_replay.mjs")) {
  if (!process.argv[2]) { console.error("usage: node tools/v6_replay.mjs record.json [your.csv]"); process.exit(2); }
  const rec = JSON.parse(readFileSync(process.argv[2], "utf8")), bad = await replay6(rec, process.argv[3] ? readFileSync(process.argv[3], "utf8") : null);
  console.log(bad.length ? `NOT reproduced. Different: ${bad.join(", ")}` : `Reproduced: recording ${rec.case_key}, v6 alarm ${rec.detector.alarm_at ?? "none"}. Taken as given: the visitor's own answers.`); process.exit(bad.length ? 1 : 0);
}
