// The machine-readable record. Same input, same method version, same answer. Checked by tools/replay.mjs.
import { OUTCOMES, starts } from "./lib/decide.js";
import { EXPLANATIONS, HORIZON, LEVEL_Q, MATCH_NEAR, MATCH_POWER, OK_RATIO, SUN_NEAR, VERSION } from "./lib/policy.js";
import { wait } from "./cases.js";
const iso = (t) => new Date(t * 1000).toISOString(), r4 = (v) => (Number.isFinite(v) ? Math.round(v * 1e4) / 1e4 : null);

export function buildRecord(c) {
  const s = c.s, p = c.plan(), locked = c.locked[c.method], r = locked ? c.result() : null, win = s.win ?? 6;
  const span = (e) => { const a = s.t[starts(s, e)]; return { from: iso(a), to: iso(s.t[e] + s.step), local: `${c.date(a)}, ${c.clock(a)}`, wait: wait(a - s.now) }; };
  return {
    format: "cloudprobe-record-1", case_id: c.id === "yours" ? c.anon : c.id, source: c.id === "yours" ? { file_sha256: c.sha, note: "Operator file. It was not sent anywhere." } : { site: c.siteInfo.name, data: `app/data/cases/${c.id}.json` },
    time_zone: c.tz, units: { power: "kW", output: "fraction of rated power", ratio: "target / neighbor median" },
    target: c.circuit, neighbors: c.peers, scaling: c.scaling ?? "published rated power", settings: c.settings ?? null,
    alert: { from: iso(c.from ?? c.t[0]), search_starts: iso(s.now), loss_seen_intervals: p.ev.length, median_loss: r4(median(p.ev.map((x) => x.loss))) },
    method: { name: c.method === "si" ? "SI range, four checks" : "simple matching rule", version: VERSION, expected_output_model: c.method === "si" ? "B-pooled-1, run live" : null, light: c.lightKind, days_needed: 2 },
    thresholds: { sun_within_deg: c.method === "si" ? SUN_NEAR : MATCH_NEAR, neighbor_power_within: c.method === "si" ? null : MATCH_POWER, accept_ratio: c.method === "si" ? null : OK_RATIO, trip_level_quantile: c.method === "si" ? LEVEL_Q : null, readings_needed: `${s.need ?? 5} of ${win}`, interval_s: s.step, horizon_days: HORIZON / 86400 },
    explanations: c.method === "si" ? EXPLANATIONS.map((e) => e.name) : null,
    chosen_retests: p.windows.map(span), chosen_before_reading: true, locked_at: locked ?? null,
    readings: r?.reads.map((x) => ({ ...span(x.end), verdict: x.verdict, observed: s.y.slice(x.from, x.end + 1).map(r4), neighbors: s.m.slice(x.from, x.end + 1).map(r4), healthy_low: s.lo.slice(x.from, x.end + 1).map(r4), healthy_high: s.hi.slice(x.from, x.end + 1).map(r4) })) ?? null,
    quality_flags: c.flags ?? [], finding: r ? OUTCOMES[r.outcome].name : "Not decided. The later readings are still hidden.", because: r?.why ?? null, known_later: r ? c.later ?? null : null, next_action: r ? (r.next ?? OUTCOMES[r.outcome].next) : "Lock the retest times, then show the readings.",
    evaluation_mode: !!c.evaluation, limitations: limits(c),
  };
}
const median = (a) => { const b = [...a].sort((x, y) => x - y); return b.length ? b[b.length >> 1] : NaN; };
export const limits = (c) => [
  "This compares one circuit with its neighbors. It says nothing about single modules.",
  "It never confirms a repair, closes a ticket or changes an alarm. A person decides.",
  c.lightKind === "brightness" ? "No light split was measured. A shadow could still be hiding: in our Maryland test, brightness alone let 231 of 356 shadow cases through after one retest." : null,
  "This is a search through recorded data. The wait shown is what a live system would have waited.",
  ...(c.extraLimits ?? [])].filter(Boolean);
