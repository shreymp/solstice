// Opens one measured v5 case and keeps the visitor's place in it.
import { get, loadModel } from "../cases.js";
import { SITES } from "../lib/sites.js";
import { bench, kindOf } from "./methods.js";

export const DEMO = [
  { key: "march", name: "Back for 45 minutes", when: "March 21, 2022" },
  { key: "may", name: "Passed twice, then stopped", when: "May 18, 2022" },
  { key: "miss", name: "The one v5 got wrong", when: "April 8, 2022" },
  { key: "shadow", name: "The loss clouds hide", when: "March 9, 2018" },
];
const open = new Map();

/** c: raw case. b: the methods. s: neighbours, sun and readings. F: shared facts. Everything after the cursor stays unread on screen. */
export async function loadV5(key) {
  if (open.has(key)) return open.get(key);
  const model = await loadModel(); let c;
  if (key === "shadow") {
    const d = await get("data/cases/md-shadow.json"), w = d.week, step = w.step;
    c = { key, id: "md-shadow", site: d.site, unit: d.circuit, kw: null, t0: w.t0, step, P: w.P, y: w.y, peers: w.peers, beam: w.beam_model, beamLo: w.beam_model_lo, now: Math.ceil(d.pause / step) * step, from: Math.floor((d.from ?? d.t[0]) / step) * step, past: null, stopped_with: null, stops_after: [], bright_hours_90d: null, tz: d.tz };
  } else { c = await get(`data/v5/cases/${key}.json`); c.beamLo = c.beam; c.tz = SITES[c.site].tz; }
  const made = make(c, model); open.set(key, made); return made;
}
export function make(c, model) {
  const site = SITES[c.site], num = (a) => a.map((v) => (v === null ? NaN : v)), b = bench({ t0: c.t0, step: c.step, P: c.P, y: c.y, beam: num(c.beam), beamLo: num(c.beamLo ?? c.beam), site, tz: site.tz, now: c.now, from: c.from }, model, { past: c.past });
  const s = b.base, f = (o) => new Intl.DateTimeFormat("en-US", { timeZone: site.tz, ...o }), hm = f({ hour: "numeric", minute: "2-digit" }), dt = f({ month: "short", day: "numeric" }), wd = f({ weekday: "short", month: "short", day: "numeric" });
  const view = s.t.map((_, i) => i).filter((i) => s.el[i] > 0 && s.t[i] >= c.from - 3600 && i < b.F.end);
  const v5 = { c, b, s, F: b.F, site, kind: kindOf(b.F), noun: c.site === "ca_2107" ? "inverter" : "circuit", view, clock: (t) => hm.format(t * 1000).replace(" ", "\u00a0"), day: (t) => dt.format(t * 1000), when: (t) => `${wd.format(t * 1000)}, ${hm.format(t * 1000).replace(" ", "\u00a0")}` };
  v5.level = (i) => { const y = s.y[i]; return !Number.isFinite(y) ? "no reading" : c.kw ? `${(y * c.kw).toFixed(1)} kW` : `${Math.round((100 * y) / s.m[i])}% of its neighbors`; };
  v5.state = { cur: b.F.c0, answer: null, scrambles: 0, decision: null, played: false }; return v5;
}
export const span = (sec) => { const m = Math.round(sec / 60), hr = Math.floor(m / 60), d = Math.floor(hr / 24); return d ? `${d} day${d > 1 ? "s" : ""}${hr % 24 ? ` ${hr % 24} h` : ""}` : hr ? `${hr} h${m % 60 ? ` ${m % 60} min` : ""}` : `${m} minutes`; };
export const count = (n, one, many = one + "s") => `${n} ${n === 1 ? one : many}`;
export const forget = (key) => open.delete(key);
