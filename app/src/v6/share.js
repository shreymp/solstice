// A copy of a record that can be passed on: what the methods said, and nothing that says whose array it is. Every field is let through by name, so a new field in the record stays out.
const NUM = (x) => (Number.isFinite(x) ? x : null), YES = (x) => x === true, CODE = (x) => (typeof x === "string" && /^[\w |./-]{1,80}$/.test(x) ? x : null);
/** Unix seconds of a record's time. The Brazil files have no clock, only "row 512 of the file". */
const unix = (x) => (typeof x !== "string" ? NaN : /^row \d/.test(x) ? parseInt(x.slice(4), 10) : Date.parse(x) / 1000);

/** record: what buildV6 made. Left out: file name, place, ratings, circuit names, dates, settings, every hash of the file or the record, and all free text. */
export function redacted(record) {
  const { engines: e, visitor: w, detector: d, retest: r } = record, zero = unix(record.scan.from), at = (x) => NUM(unix(x) - zero), rows = (a, f) => (a ?? []).filter((x) => x !== null && typeof x === "object").map(f), codes = (o, keys) => Object.fromEntries(keys.map((k) => [k, CODE(o?.[k])]));
  return {
    format: "cloudprobe-v6-redacted-1", replayable: false, experimental: true, own_file: Boolean(record.upload), about: "Times are seconds from the start of the scan. Power is a share of rated power. The file name, place, ratings, circuit names, dates and settings were left out, so this copy cannot be replayed or checked against the readings.",
    engines: { ...codes(e, ["detect", "visibility", "recover", "detector_sha256", "visibility_sha256"]), comparator: codes(e.comparator, ["v5/engine.js", "v5/methods.js", "lib/policy.js"]) },
    replay_mode: CODE(record.replay_mode), scan_s: at(record.scan.read_up_to), visitor: { marked_s: at(record.visitor_marked_at), retest_locked: YES(w.retest_locked), final_reveal: YES(w.final_reveal) },
    detector: { alarm_s: at(d.alarm_at), state: CODE(d.state), measured: NUM(d.measured), expected: NUM(d.expected), low: NUM(d.low), high: NUM(d.high), seconds_to_detect: NUM(d.seconds_to_detect), seconds_to_name: NUM(d.seconds_to_name), stage: Object.fromEntries(["judged", "abnormal_output", "circuit_located", "mechanism_suggested", "damage_confirmed"].map((k) => [k, YES(d.stage?.[k])])), evidence: { as_of_s: at(d.evidence?.as_of), last_usable_s: at(d.evidence?.last_usable), missing_since_s: at(d.evidence?.missing_since), age_s: NUM(d.evidence?.age_s), span_s: NUM(d.evidence?.span_s) } },
    ordinary_alarm_s: at(record.ordinary_alarm.alarm_at), lead_seconds: NUM(record.lead_seconds), explanations: rows(record.explanations.ranked, (x) => ({ id: CODE(x.id), score: NUM(x.score) })), label: codes(record.label, ["type", "evidence"]),
    retest: r && { locked: YES(r.locked), alert_by: CODE(r.alert?.by), alert_s: at(r.alert?.alarm_at), seemed_to_clear_s: at(r.seemed_to_clear_at), ...codes(r, ["method", "kind", "phase"]), read_up_to_s: at(r.read_up_to), windows: rows(r.windows, (x) => ({ from_s: at(x.from), end_s: at(x.end) })), decision: r.decision ? { ...codes(r.decision, ["action", "code"]), at_s: at(r.decision.at) } : null, simple_rules: rows(r.simple_rules, (x) => ({ ...codes(x, ["id", "action"]), at_s: at(x.at) })) },
    limitations: ["CloudProbe never certifies a repair.", "A finding is a prompt for a person to look, not a diagnosis.", "Results on development data. This is not a blind test."],
  };
}
