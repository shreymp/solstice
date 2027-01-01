// The v5 case record. Same case file, same rule version, same answer. tools/v5_replay.mjs rebuilds it. Format separate from the frozen cloudprobe-record-1.
import { VERSION as POLICY } from "../lib/policy.js";
import { HORIZON, progress, REASONS, RULES, VERSION } from "./engine.js";
import { ADOPTED, adopted } from "./methods.js";
const iso = (t) => new Date(t * 1000).toISOString(), r3 = (x) => (Number.isFinite(x) ? Math.round(x * 1000) / 1000 : null);
export const METHODS = [["Close as soon as it looks normal", "W0", { check: false }], ["Two fair retests (v4)", "learned", { check: false }], ["Two fair retests, stop check", "learned", {}], ["Five-day watch, stop check", "W5", {}], ["The faster v5 we proposed", "fixed0.15+e60", { hold: 5 }]];

/** upTo: decision index the reader has reached. Nothing later is written. */
export function buildV5(v, upTo, human = null) {
  const { c, b, F, s } = v, R = adopted(b, { trace: true }), known = R.index <= upTo, p = progress(s, F, upTo, b.rt("learned", 2).all), at = (i) => iso(s.t[0] + i * s.step);
  return {
    format: "cloudprobe-v5-record-1", experimental: true, case_id: c.id, case_file: c.key === "shadow" ? "app/data/cases/md-shadow.json" : `app/data/v5/cases/${c.key}.json`, case_key: c.key, site: v.site.name, target: c.unit, neighbors: c.peers, time_zone: v.site.tz,
    rule: { version: VERSION, frozen_parts: [POLICY, "B-pooled-1"], loss_kind: v.kind, method: ADOPTED[v.kind], settings: RULES, horizon_days: HORIZON / 288 },
    alert: { first_reading: iso(c.from), seemed_to_clear: iso(c.now), neighbors_level_at_alert: r3(F.level) }, evidence_until: at(upTo),
    ledger: R.ledger.filter((x) => x.t <= s.t[0] + upTo * s.step).map((x) => ({ ...x, t: iso(x.t), ...(x.from && { from: iso(x.from) }) })),
    questions: { recovered: p.returned, stops_since_clearing: p.stops, hours_watched: r3(p.hours), minutes_as_bright_as_the_alert: p.demandingMin, of_those_running_normally: p.creditedMin, on_days: p.creditedDays, fair_retests: { passed: p.passed, low: p.low }, strong_light_readings: p.strong, missing: p.unread, earlier_episodes_30_days: c.past ? c.past.filter((e) => e.doc <= c.now && e.doc > c.now - 30 * 86400).length : null, stopped_with: c.stopped_with, down_while_most_neighbors_were_down: (c.hidden_stops ?? []).filter((t) => t <= s.t[0] + upTo * s.step).map(iso) },
    recommendation: known ? { action: R.action, decided_at: iso(R.t), title: REASONS[R.code][0], because: REASONS[R.code][1] } : { action: "still watching" },
    other_methods: METHODS.map(([name, m, o]) => { const r = b.run(m, o); return { name, ...(r.index <= upTo ? { action: r.action, at: iso(r.t), reason: REASONS[r.code][0] } : { action: "still watching" }) }; }),
    human_decision: human, limitations: ["A recommendation for a person. It never closes a ticket, changes an alarm or confirms a repair.", "Readings show that output stopped, not why.", "The rule was chosen on this California farm with outcomes already known. It has not been confirmed at a new site.", "A stop shared by most neighbors can be missed, because neighbors are the yardstick."],
  };
}
