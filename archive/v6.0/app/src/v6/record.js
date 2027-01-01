// The v6 record. Same recording, same engine files, same visitor inputs: same record. tools/v6_replay.mjs rebuilds it field by field.
import { clocks } from "./clocks.js";
import { RULE } from "./data.js";
import { facts, weigh } from "./evidence.js";
import { LIMIT, TYPES } from "./parts.js";
import { pending, retestRecord } from "./plan.js";
export const FORMAT = "cloudprobe-v6-record-1";
export const sha = async (x) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(typeof x === "string" ? x : JSON.stringify(x))))].map((b) => b.toString(16).padStart(2, "0")).join("");
const r5 = (x) => (Number.isFinite(x) ? Math.round(x * 1e5) / 1e5 : null);

export async function buildV6(v) {
  const { c, s, E, state: st } = v, iso = (t) => (c.tz ? new Date(t * 1000).toISOString() : `row ${t} of the file, about one a second`), end = (k) => iso(s.t[k] + s.step), a = clocks(v), k = a.v6?.k ?? v.to - 1, d = v.seen(k), f = facts(s, k), all = v.seen(v.to - 1).points, p = all[k], L = c.label;
  const rec = {
    format: FORMAT, experimental: true, case_key: c.key, case_file: c.upload ? null : `app/data/v6/cases/${c.key}.json`, case_sha256: await sha(c), upload: c.upload ?? null,
    source: { name: c.source, url: c.url, licence: c.licence, resolution: c.resolution, method: c.method, exclusions: c.exclusions, target: `${c.noun} ${c.unit}`, site: c.site },
    engines: { detect: E.detect.VERSION ?? null, visibility: E.visibility.VERSION ?? null, recover: E.recover.VERSION ?? null, detector_sha256: await sha(E.spec), visibility_sha256: await sha(E.table) },
    // What the visitor did. These are inputs: replay takes them as given and rebuilds everything else from them.
    visitor: { marked_reading: st.mark === null ? null : v.view[st.mark], furthest_reading_seen_first: v.view[st.far], retest_locked: Boolean(st.plan?.locked), windows_revealed: st.shown },
    scan: { from: iso(s.t[v.from]), read_up_to: end(v.to - 1) }, visitor_marked_at: a.you ? end(a.you.k) : null,
    detector: { alarm_at: a.v6 ? end(a.v6.k) : null, reason: a.v6?.reason ?? null, state: d.state, measured: r5(s.y[k]), expected: r5(p?.expected), low: r5(p?.lo), high: r5(p?.hi) },
    ordinary_alarm: { rule: `${RULE.drop * 100}% under the neighbors for ${RULE.seconds / 60} minutes while they make ${RULE.neighbours * 100}% or more`, alarm_at: a.ordinary ? end(a.ordinary.k) : null }, lead_seconds: a.lead_seconds, reported_apart: a.apart,
    explanations: { as_of: end(k), ranked: d.hypotheses.slice().sort((x, y) => y.score - x.score).map((x) => ({ id: x.id, name: TYPES[x.id] ?? x.name, score: r5(x.score), why: x.why, ...weigh(x.id, f) })) },
    label: pending(v) ? { ...L, end: undefined, restored: undefined, wait: "Hidden until the retest is revealed" } : { ...L }, retest: retestRecord(v),
    limitations: [LIMIT, "A finding is a prompt for a person to look, not a diagnosis.", L.uncertainty, "All data here are development data. This is not a blind test."],
  };
  const plain = JSON.parse(JSON.stringify(rec)); return { ...plain, digest: await sha(plain) };   // as it will be read back from a file
}
