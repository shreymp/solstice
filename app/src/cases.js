// The measured cases and what may be said about each. Numbers in the text are filled from the readings.
import { buildSeries } from "./lib/series.js";
import { SITES } from "./lib/sites.js";
import { choose, decide } from "./lib/decide.js";

export const CASES = [
  {
    id: "md-shadow", site: "md_canopy", name: "The cloud and the carport", when: "March 9, 2018", pattern: "Loss came back", low: 2,
    before: (c) => `At ${c.at(c.low)} this circuit made ${c.pct(c.low)} of what its neighbors made. At ${c.at(c.k)} it matches them, while its own power fell from ${c.own(c.low)} to ${c.own(c.k)} kW.`,
    title: "The sun came back. So did the loss.",
    after: (c) => `A building’s shadow blocks this circuit’s direct sun. The cloud blocked it for everyone, cutting the neighbors from ${c.peer(c.low)} to ${c.peer(c.k)} kW, so the ratio looked healthy. When the sun returned, it fell back to ${c.pct(c.end)}.`,
    unknown: "Nothing on this circuit was broken or repaired. NIST’s own documentation describes a neighboring building that shades part of this array on winter afternoons. A shadow only costs power in direct sun, so a cloud hides it. The panels on this array also face different ways, and the chart corrects for that using NIST’s published layout. These are one-minute readings. Averaged to five minutes, this moment matches for only one reading, too brief to close an alert.",
    picked: "We screened 2,977,904 one-minute readings from this array (2015 to 2018). A circuit matched its neighbors only because a cloud dimmed them 118 times, 57 of them on this circuit. Here the sun returned within an hour in 16: the loss came back in 14 and partly in 2. Another circuit, mostly in early morning, was mixed: back in 12, partly in 21, gone in 20. We picked this one because its loss is large and its light was measured.",
  },
  {
    id: "ca-stop", site: "ca_2107", name: "The inverter that restarted", when: "January 28, 2020", pattern: "Loss came back", low: 5,
    before: (c) => `At ${c.at(c.low)} this inverter made nothing while its neighbors made ${c.peer(c.low)} kW. At ${c.at(c.k)} it matches them, and its own power has gone up.`,
    title: "It ran for 15 minutes, only under cloud.",
    after: (c) => `When a cloud cut the neighbors to about a fifth of their output, this inverter started. When the sun returned it stopped again, with ${c.peer(16)} kW at the neighbors and ${c.own(16)} kW here.`,
    unknown: "Voltage stayed near 860 V while current was near zero, which fits an inverter that was stopped, not panels that were dark. The records do not say why it stopped. They hold no service notes.",
    picked: "The same event search ran on 49,245 circuit-days at this farm and found 562 events. Light returned within two hours in 138. The loss came back in 75 and was gone in 52. This one is a full stop, the largest loss possible.",
  },
  {
    id: "ca-string", site: "ca_2107", name: "One sixth low, then level", when: "July 27, 2020", pattern: "Loss came back", low: 2,
    before: (c) => `At ${c.at(c.low)} this inverter made ${c.pct(c.low)} of what its neighbors made. At ${c.at(c.k)} it beats them, while its own power fell from ${c.own(c.low)} to ${c.own(c.k)} kW.`,
    title: "The loss came and went with the clouds.",
    after: (c) => `In brighter light it fell to ${c.pct(c.end - 3)} again. A loss near one sixth is the size of one string out of six, though these readings cannot prove that is the cause.`,
    unknown: "At this size a loss is close to the noise between inverters on a cloudy morning. A single reading in either direction means little here, which is why the retest needs half an hour.",
    picked: "Found by the same search: 562 events in 49,245 circuit-days at this farm. We ranked the events where the inverter’s own power fell while its ratio rose, and took a clear one near one sixth.",
  },
  {
    id: "ca-cleared", site: "ca_2107", name: "The February alert", when: "February 23, 2023", pattern: "Loss stayed away", low: 2,
    before: (c) => `At ${c.at(c.low)} this inverter made ${c.pct(c.low)} of what its neighbors made. At ${c.at(c.k)} it matches them, while its own power fell from ${c.own(c.low)} to ${c.own(c.k)} kW.`,
    title: "This time the loss was gone.",
    after: (c) => `Full sun returned and the inverter kept up, making ${c.own(c.end)} kW next to ${c.peer(c.end)} kW for its neighbors. Until the light came back, nobody could have told this case from the others.`,
    unknown: "The readings show a brief zero just before recovery, which fits a restart. No service note confirms it. The loss being absent is not proof that something was repaired.",
    picked: "This is the counterexample. Of 138 events at this farm where the light returned within two hours, the loss was gone in 52.",
  },
  {
    id: "ca-nowindow", site: "ca_2107", name: "The December alert", when: "December 23, 2019", pattern: "Still unverified", low: 2,
    before: (c) => `At ${c.at(c.low)} this inverter made ${c.pct(c.low)} of what its neighbors made. At ${c.at(c.k)} it matches them, while its own power fell from ${c.own(c.low)} to ${c.own(c.k)} kW.`,
    title: "It looks fine. We still cannot say so.",
    after: (c) => `The ratio stays near 100% for the next hour, but output keeps sliding toward ${c.own(c.end)} kW. In light this weak, a loss that needs strong sun would look exactly like this.`,
    unknown: "Whether the loss was gone or only hidden. A week of December weather did not settle it.",
    picked: "Chosen after scoring, from the 562 events at this farm, as an example the method cannot settle. We looked for a clear original loss followed by a week without a conclusive retest.",
  },
  {
    id: "ga-stop", site: "ga_9069", name: "The September stop", when: "September 9, 2016", pattern: "Loss came back", low: 4,
    before: (c) => `At ${c.at(c.low)} this inverter made nothing while its neighbors made ${c.peer(c.low)} kW. At ${c.at(c.k)} it runs level with them.`,
    title: "It ran fine. For five days.",
    after: (c) => `It kept up until evening, making ${c.own(c.end)} kW next to ${c.peer(c.end)} kW for its neighbors. Nothing in this hour hints at what came later in the week.`,
    unknown: "Why it stopped. The Georgia release holds no fault codes or service notes. The site was never used to train or tune anything here.",
    picked: "Chosen by rule after the one Georgia score. Of 1,184 weekly alerts, this is the first that cleared within three hours, where closing at once was wrong and CloudProbe found the loss again.",
  },
  {
    id: "ga-miss", site: "ga_9069", name: "The second Georgia stop", when: "September 27, 2016", pattern: "CloudProbe was wrong", low: 4,
    before: (c) => `At ${c.at(c.low)} this inverter made nothing while its neighbors made ${c.peer(c.low)} kW. At ${c.at(c.k)} it matches them.`,
    title: "It keeps up. So far.",
    after: (c) => `Back in strong sun the inverter makes ${c.own(c.end)} kW next to ${c.peer(c.end)} kW for its neighbors. This looks as good as a recovery can look.`,
    laterAt: Date.UTC(2016, 9, 3, 20, 50) / 1000,
    later: "It stopped again on Monday, October 3, near 4:50 PM. Two fair retests were not enough. A fault that comes and goes at random can pass any test.",
    unknown: "Why it stopped, and whether anyone reset it. The Georgia release holds no fault codes or service notes. This inverter’s readings also went blank for over an hour on September 29, about 90 minutes after the second retest.",
    picked: "Chosen by rule after the one Georgia score. CloudProbe closed 242 of the 597 alerts that cleared, and 40 of those stopped again within a week. This is the first whose next stop falls inside the seven days shown here.",
  },
  {
    id: "ca-unknown", site: "ca_2107", name: "The brief alert", when: "December 16, 2020", pattern: "Too little evidence", low: 2,
    before: (c) => `At ${c.at(c.low)} this inverter made ${c.pct(c.low)} of what its neighbors made. At ${c.at(c.k)} it is back within a few percent.`,
    title: "The alert was too short to learn from.",
    after: () => "The ratio stays close to normal. But light was jumping between readings, and the loss was never clearly outside the normal range for 15 minutes in a row.",
    unknown: "Whether there was ever a loss at all. With no clear loss to look for, no later reading can show that it is gone.",
    picked: "Chosen after scoring, from the 562 events at this farm, as the example where the alert itself is too weak.",
  },
];

const cache = new Map();
let model;
export const get = async (p) => { const r = await fetch(p).catch(() => null); if (!r?.ok) throw new Error(`Could not open ${p}. Check that serve.py is still running and the folder is complete.`); return r.json(); };
export const loadModel = async () => (model ??= await get("data/model_b.json"));

/** Everything a view needs for one case. The same object is reused, so a visitor's place survives navigation. */
export async function loadCase(id) {
  if (cache.has(id)) return cache.get(id);
  const meta = CASES.find((c) => c.id === id); if (!meta) throw new Error("No such case");
  const [d] = await Promise.all([get(`data/cases/${id}.json`), loadModel()]), site = SITES[d.site], w = d.week;
  const s = buildSeries({ t0: w.t0, step: w.step, P: w.P, y: w.y, beam: w.beam_model ?? w.brightness, beamLo: w.beam_model_lo ?? w.brightness, site, tz: d.tz, model });
  const c = finish({ ...d, ...meta, siteInfo: site, evaluation: true, lightKind: w.beam_model ? "model" : "brightness", peers: w.peers, beamMeasured: w.beam_measured }, s);
  cache.set(id, c); return c;
}

/** Shared by measured cases and imported files. */
export function finish(d, s) {
  const k = d.t.indexOf(d.pause), end = d.t.length - 1;
  s.now = Math.ceil(d.pause / s.step) * s.step; s.from = Math.floor((d.from ?? d.t[0]) / s.step) * s.step;
  const f = new Intl.DateTimeFormat("en-US", { timeZone: d.tz, hour: "numeric", minute: "2-digit" });
  const fd = new Intl.DateTimeFormat("en-US", { timeZone: d.tz, weekday: "short", month: "short", day: "numeric" });
  const n1 = (v) => (Number.isFinite(v) ? v.toFixed(Math.abs(v) >= 100 ? 0 : 1) : "missing");
  const c = {
    ...d, s, k, end, shown: k, cur: k, revealed: false, method: d.onlySimple ? "match" : "si", pick: null, locked: {},
    at: (i) => f.format(d.t[i] * 1000).replace(" ", "\u00a0"), clock: (t) => f.format(t * 1000).replace(" ", "\u00a0"), date: (t) => fd.format(t * 1000),
    pct: (i) => (Number.isFinite(d.ratio[i]) ? `${Math.round(d.ratio[i] * 100)}%` : "missing"), own: (i) => n1(d.kw[i]), peer: (i) => n1(d.peer_kw[i]),
    plans: {},
  };
  const z = d.ratio.findLast(Number.isFinite);
  c.title ??= s.ongoing ? (s.stillLow ? "The loss never cleared." : "No clearing time was given.") : !(z >= 0) ? "The readings stop here." : z <= .9 ? "The loss came back." : z < .95 ? "It is a little low." : "It still matches its neighbors.";
  c.name ??= "Your file"; c.low ??= Math.min(2, k);
  c.before ??= (x) => `At ${x.at(x.low)} this circuit made ${x.pct(x.low)} of what its neighbors made. At ${x.at(x.k)} it made ${x.pct(x.k)}. Its own power went from ${x.own(x.low)} to ${x.own(x.k)} kW.`;
  c.after ??= (x) => `${x.pct(x.end) === "missing" ? "The last reading shown is missing." : `An hour or so later it made ${x.pct(x.end)} of what its neighbors made, with ${x.own(x.end)} kW here and ${x.peer(x.end)} kW for them.`} One hour settles little. A fair retest needs light that could show the original loss.`;
  c.unknown ??= "Why the output changed. These readings compare one circuit with its neighbors. They cannot name a cause or confirm a repair.";
  c.picked ??= "You chose this circuit, its neighbors and the alert time.";
  c.plan = (m = c.method) => (c.plans[m] ??= choose(s, m));
  c.result = (m = c.method) => decide(s, c.plan(m), { evaluation: c.evaluation });
  return c;
}
export const setUserCase = (c) => cache.set(c.id, c);
export const dropUserCase = () => cache.delete("yours");
export const reset = () => { for (const k of cache.keys()) if (k !== "yours") cache.delete(k); };   // an operator's case is not the presenter's to throw away
export const wait = (sec) => { const h = Math.floor(sec / 3600), m = Math.round((sec % 3600) / 60), d = Math.floor(h / 24); return d ? `${d} d ${h % 24} h` : h ? `${h} h ${m} min` : `${m} min`; };
