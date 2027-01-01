// Four clocks on one recording: the visitor, v6, the ordinary alarm and the label. Call it only after the visitor has answered. It reads nothing past plan.js's limit.
import { ordinary, span, upTo } from "./data.js";
import { us } from "./parts.js";
import { ahead, alertOf, labelOf, limit, pending } from "./plan.js";
const FAULTS = ["open_circuit", "short_circuit", "series_resistance", "string_loss"];

/** Where a decision time falls against one labelled event: start exclusive, end inclusive. Only "in" counts for anyone. sealed: a retest is open, so nothing may say when the loss ended. */
export function place(t, L, sealed = false) {
  if (L.start === null) return "unlabelled"; if (t <= L.start) return "early"; if (L.end === null || L.end === undefined) return "open"; if (t <= L.end) return "in";
  return sealed ? "sealed" : L.restored === null ? "unsettled" : "late";
}
const WHERE = { early: "Before the labelled start", late: "After the loss had ended", open: "After it began. Its end is not known, so this is not scored", unsettled: "After the last labelled day. Nobody can say if the loss was still there", sealed: "This is judged when the retest is finished" };

/** First reading in the event at which the detector's top explanation is the labelled type. One full run gives every reading's own past-only state. A fault can only lead while that state is "loss",
 *  so only those readings are run again, each on its own past, until one names it. The power-only detector also waits for a full window of usable readings after its first alarm, so earlier ones are skipped. */
export function named(v, first, stop, L) {
  if (v.named?.first === first && (v.named.stop === stop || (v.named.k !== null && v.named.k < stop))) return v.named.k;
  const { s, E } = v, d = v.seen(stop - 1), pts = d.points, fault = FAULTS.includes(L.type), N = E.spec.neighbour, least = ["v", "i", "v_ref", "i_ref"].every((n) => Array.isArray(s[n])) ? 0 : Math.max(36, N.points[N.default].window); let k = first, use = 0;
  for (let i = v.at(d.alarms[0].t); i < first; i++) use += pts[i].score !== null;
  for (; k < stop; k++) { if (place(s.t[k] + s.step, L) !== "in") { k = stop; break; } use += pts[k].score !== null; if (use >= least && (fault ? pts[k].state === "loss" : pts[k].score !== null) && E.detect.detect(upTo(s, k), E.spec).hypotheses[0]?.id === L.type) break; }
  v.named = { first, stop, k: k < stop ? k : null }; return v.named.k;
}

export function clocks(v) {
  const { c, s, from, state: st } = v, to = Math.min(limit(v), v.to), shut = pending(v), L = labelOf(v), S = L.start, real = S === null ? L : c.label, none = L.evidence === "none", known = (k) => s.t[k] + s.step, till = s.t[to - 1] + s.step, open = shut ? Math.min(to, alertOf(v).clear) : to;   // open: first reading whose place in the event is not told yet.
  // a reading is known when its interval ends
  const all = v.seen(to - 1), at = (k) => (S !== null && k >= open ? "sealed" : place(known(k), real, shut)), v6all = all.alarms.map((a) => ({ k: v.at(a.t), reason: us(a.reason).replace(/^./, (x) => x.toUpperCase()) })).filter((a) => a.k >= from), ordAll = ordinary(upTo(s, to - 1)).filter((k) => k >= from).map((k) => ({ k }));
  const hit = (a) => (S === null ? a[0] : a.find((x) => at(x.k) === "in")) ?? null, you = st.mark === null ? null : { k: v.view[st.mark] }, v6 = hit(v6all), ord = hit(ordAll), seenTo = known(ahead(v)), mine = you ? at(you.k) : null;
  const since = (k) => { const w = at(k), d = known(k) - S; if (w !== "in") return WHERE[w]; if (!c.tz) return `${span(d)} after it began`; const n = Math.round((Date.parse(day(known(k) - s.step)) - Date.parse(day(S))) / 864e5) + 1; return n === 1 ? "On the first labelled day" : `On labelled day ${n}`; }, zone = new Intl.DateTimeFormat("en-CA", { timeZone: c.tz ?? "UTC", year: "numeric", month: "2-digit", day: "2-digit" }), day = (t) => zone.format(t * 1000);
  // Full stops and site-wide zeros are not loss alarms, so say them apart. Otherwise a dead circuit reads as "no alarm". The first two readings of a stop come before the detector is sure.
  const state = (k) => all.points[k]?.state, stops = []; let dark = 0;
  for (let k = from; k < to; k++) { if (state(k) === "common_cause") dark += s.step; if (state(k) !== "stopped") continue; if (k > from && state(k - 1) === "stopped") stops.at(-1).n++; else { const a = state(k - 1) === "stopped" ? k : Math.max(from, k - 2); stops.push({ k: a, n: k - a + 1, before: k - 2 < from }); } }
  const dead = stops.reduce((q, x) => q + x.n, 0) * s.step, hrs = dark >= 7200 ? `${Math.round(dark / 3600)} hours` : span(dark), began = stops.length ? `${stops[0].before ? "before " : ""}${v.when(s.t[stops[0].k] + s.step)}` : "";
  const apart = [dead ? ["Full stop", began.replace(/^b/, "B"), `${span(dead)} in all. v6 reports full stops apart from alarms`] : null, dark ? ["Not compared", `${hrs} of daylight`, "This one and its neighbors all read zero: an outage, a deliberate cut or a logger fault"] : null].filter(Boolean);
  const more = [dead >= 3600 ? ` It did see this ${c.noun} stop completely ${stops[0].before ? "" : "at "}${began}, for ${span(dead)} in all.` : "", dark >= 3600 ? ` For ${hrs} of daylight it and its neighbors all read zero, so nothing could be compared.` : ""].join("");
  // A miss is only a miss where there was something to read, and only as far as the readings go.
  const short = !shut && Number.isFinite(L.end) && L.end - S < 900, read = S === null ? 1 : s.t.slice(from, open).filter((t, i) => ["in", "open"].includes(at(from + i)) && s.y[from + i] !== null && s.ref[from + i] !== null).length;
  const blank = none ? "" : S === null ? (shut ? `Nothing is labelled up to ${v.when(till)}` : "Right. Nothing is labelled here") : !read ? "Nobody could tell. It has no readings during the loss" : shut ? `Not up to ${v.when(till)}. The rest is hidden until the retest is finished` : L.end > till ? "Missed inside this recording. The loss went on after it" : "Missed. The loss ended first";
  const rest = (a) => { if (S === null) return ""; const n = (w) => a.filter((x) => w.includes(at(x.k))).length, e = n(["early"]), l = n(["late", "unsettled", "open", "sealed"]), p = (k, t) => (k ? `${k} alarm${k > 1 ? "s" : ""} came ${t}` : ""); return [p(e, "before the labelled start"), p(l, shut ? "later and will be judged after the retest" : "after the labelled loss")].filter(Boolean).join(". "); };
  const say = (a, x, text) => [x ? v.when(known(x.k)) : a.length ? "No alarm during the loss" : text, [x ? (S === null ? (none ? "" : "A false alarm by this label") : since(x.k)) : blank, x?.reason, rest(a)].filter(Boolean).join(". ")];
  const k1 = v6 && S !== null && L.type ? named(v, v6.k, open, real) : null, name = !v6 || S === null || !L.type ? "" : k1 === null ? ". It did not name this kind of loss" : k1 === v6.k ? ". It named the kind of loss at once" : `. It named the kind of loss ${span(known(k1) - known(v6.k))} later`, V = say(v6all, v6, "No alarm"), O = say(ordAll, ord, "Never fired");
  const rows = [["You", you ? v.when(known(you.k)) : "Saw nothing wrong", you ? (S === null ? (none ? "" : shut ? "Nothing is labelled up to here" : "Nothing is labelled here") : mine === "sealed" ? WHERE.sealed : since(you.k)) + (seenTo > known(you.k) ? `. You had looked ahead to ${v.when(seenTo)}` : "") : ""],
    ["v6", V[0], V[1] + name], ...apart, ["Ordinary alarm: 10% low for 15 minutes", !ord && !ordAll.length && shut ? "Not fired yet" : O[0], !ord && short ? "It could not. The trial lasted less than 15 minutes" : O[1]],
    ["Label", S === null ? (none ? "None" : shut ? "Nothing up to here" : "No loss labelled") : c.tz ? v.day(S) : v.when(S), S === null ? "" : L.onset]];
  // Lead time exists only when both alarms fired inside the same labelled loss. The start is a day in California, so a lead inside one day proves little.
  const lead = v6 && ord && S !== null ? known(ord.k) - known(v6.k) : null, up = shut ? "So far: " : "";
  const race = lead === null ? (v6 && S !== null ? `v6 flagged it. The ordinary alarm ${short ? "could not fire in a trial this short" : shut ? "has not fired up to here" : "never fired during the loss"}, so there is no lead time to claim.` : v6 ? (none ? "v6 raised an alarm." : "v6 raised a false alarm.") : none || S === null ? "v6 raised no alarm." : !read ? "Nobody could have seen it. There are no readings during the loss." : shut ? "v6 has not flagged it." : "v6 missed it.") : lead > 0 ? `v6 flagged it ${span(lead)} before the ordinary alarm.` : lead < 0 ? `The ordinary alarm came first, ${span(-lead)} before v6.` : "v6 and the ordinary alarm fired at the same reading.";
  const TITLE = { early: "You marked it before the loss began.", in: "You saw it.", late: "You marked it after the loss had ended.", open: "You marked it after the loss began.", unsettled: "You marked it after the last labelled day.", sealed: "Your mark is judged after the retest." };
  const title = none ? "Your answer beside the methods." : S === null ? (shut ? "Nothing is labelled wrong up to here." : you ? "Nothing is labelled wrong here." : "Right. Nothing is labelled wrong here.") : !you ? "There was a loss. It is easy to miss." : TITLE[mine];
  return { you, v6, ordinary: ord, apart, placed: { you: mine, v6: v6all.map((x) => at(x.k)), ordinary: ordAll.map((x) => at(x.k)) }, label: S === null ? null : { k: Math.max(v.at(S), from) }, lead_seconds: lead, detect_seconds: v6 && S !== null ? known(v6.k) - S : null, name_seconds: k1 === null ? null : known(k1) - S, rows, title, lead: `${none ? "" : `${L.title}. `}${up}${race}${more}`, to };
}
