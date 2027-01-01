// Four clocks on one recording: the visitor, v6, the ordinary alarm and the label. Reads the label, so call it only after the visitor has answered.
import { ordinary, span, upTo } from "./data.js";
import { us } from "./parts.js";

export function clocks(v) {
  const { c, s, from, to, state: st } = v, L = c.label, S = L.start, end = s.t[to - 1] + s.step, known = (k) => s.t[k] + s.step;   // a reading is known when its interval ends
  const v6all = v.seen(to - 1).alarms.map((a) => ({ k: v.at(a.t), reason: us(a.reason).replace(/^./, (x) => x.toUpperCase()) })).filter((a) => a.k >= from), ordAll = ordinary(upTo(s, to - 1)).filter((k) => k >= from).map((k) => ({ k }));
  const after = (a) => (S === null ? a[0] : a.find((x) => known(x.k) > S)) ?? null, early = (a) => (S === null ? 0 : a.filter((x) => known(x.k) <= S).length);
  const you = st.mark === null ? null : { k: v.view[st.mark] }, v6 = after(v6all), ord = after(ordAll), seenTo = known(v.view[st.far]);
  const since = (k) => { if (S === null) return ""; const d = known(k) - S; if (d <= 0) return "Before the labelled start"; if (!c.tz) return `${span(d)} after it began`; const n = Math.floor(d / 86400) + 1; return n === 1 ? "On the first labelled day" : `On labelled day ${n}`; };
  // Full stops and site-wide zeros are not loss alarms, so say them apart. Otherwise a dead circuit reads as "no alarm".
  const all = v.seen(to - 1), stops = all.stops.filter((x) => x.t >= s.t[from]), sum = (q) => all.points.slice(from).filter((p) => p.state === q).length * s.step, dead = stops.length ? sum("stopped") + 2 * s.step * stops.length : 0, dark = sum("common_cause"), hrs = dark >= 7200 ? `${Math.round(dark / 3600)} hours` : span(dark);   // the first two readings of a stop come before the detector is sure
  const apart = [dead ? ["Full stop", v.when(stops[0].t + s.step), `${span(dead)} in all. v6 reports full stops apart from alarms`] : null, dark ? ["Not compared", `${hrs} of daylight`, "This one and its neighbors all read zero: an outage, a deliberate cut or a logger fault"] : null].filter(Boolean);
  const more = [dead >= 3600 ? ` It did see this ${c.noun} stop completely at ${apart[0][1]}, for ${span(dead)} in all.` : "", dark >= 3600 ? ` For ${hrs} of daylight it and its neighbors all read zero, so nothing could be compared.` : ""].join("");
  const short = L.end !== null && L.end - S < 900, none = L.evidence === "none", blank = none ? "" : S === null ? "Right. Nothing is labelled here" : "Missed inside this recording";
  const rows = [["You", you ? v.when(known(you.k)) : "Saw nothing wrong", you ? (S === null && !none ? "Nothing is labelled here" : since(you.k)) + (seenTo > known(you.k) ? `. You had looked ahead to ${v.when(seenTo)}` : "") : ""],
    ["v6", v6 ? v.when(known(v6.k)) : "No alarm", v6 ? [S === null ? (none ? v6.reason : `A false alarm by this label. ${v6.reason}`) : `${since(v6.k)}. ${v6.reason}`, early(v6all) ? `It also raised ${early(v6all)} earlier alarm${early(v6all) > 1 ? "s" : ""} with nothing labelled` : ""].filter(Boolean).join(". ") : early(v6all) ? `Missed. Its ${early(v6all)} earlier alarm${early(v6all) > 1 ? "s" : ""} came before the loss` : blank], ...apart,
    ["Ordinary alarm: 10% low for 15 minutes", ord ? v.when(known(ord.k)) : "Never fired", ord ? (S === null ? (none ? "" : "A false alarm by this label") : since(ord.k)) : short ? "It could not. The trial lasted less than 15 minutes" : blank],
    ["Label", S === null ? (none ? "None" : "No loss labelled") : c.tz ? v.day(S) : v.when(S), S === null ? "" : L.onset]];
  // Lead time exists only when both alarms fired after a labelled start. The start is a day in California, so a lead inside one day proves little.
  const lead = v6 && ord && S !== null ? known(ord.k) - known(v6.k) : null;
  const race = lead === null ? (v6 && S !== null ? `v6 flagged it. The ordinary alarm ${short ? "could not fire in a trial this short, so there is no lead time to claim" : "never fired, so there is no lead time to claim"}.` : v6 ? (none ? "v6 raised an alarm." : "v6 raised a false alarm.") : none || S === null ? "v6 raised no alarm." : "v6 missed it.") : lead > 0 ? `v6 flagged it ${span(lead)} before the ordinary alarm.` : lead < 0 ? `The ordinary alarm came first, ${span(-lead)} before v6.` : "v6 and the ordinary alarm fired at the same reading.";
  const title = none ? "Your answer beside the methods." : S === null ? (you ? "Nothing is labelled wrong here." : "Right. Nothing is labelled wrong here.") : !you ? "There was a loss. It is easy to miss." : known(you.k) <= S ? "You marked it before the loss began." : "You saw it.";
  return { you, v6, ordinary: ord, apart, label: S === null ? null : { k: Math.max(v.at(S), from) }, lead_seconds: lead, rows, title, lead: `${none ? "" : `${L.title}. `}${race}${more}` };
}
