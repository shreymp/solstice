// The v6 recording drawn with the shared chart. Before the answer: output and light only. After: the expected range and the marks.
import { stackChart } from "../chart.js";
const num = (x) => (x === null || x === undefined ? NaN : x), pc = (x) => (Number.isFinite(x) ? `${Math.round(x)}%` : "");
/** ix: reading indexes on the axis. pts: detector points, or null before the visitor answers. end: first reading that may not be shown. */
export function recording(v, ix, { pts = null, end = Infinity, onCursor } = {}) {
  const { s, c } = v, take = (a, k = 1) => ix.map((i) => (i < end ? num(a?.[i]) * k : NaN)), W = /W\/m/.test(c.light_kind ?? ""), hasLight = s.light && (!pts || s.light.slice(0, end).some((x) => x !== null)), tag = Math.min(8, ix.length - 1);
  const mine = { name: `This ${c.noun}`, cls: "target", v: take(s.y, 100), text: (i) => pc(num(s.y[ix[i]]) * 100) }, p = (f) => ix.map((i) => num(pts[i]?.[f]) * 100);
  return stackChart({
    t: ix.map((i) => s.t[i]), tick: c.tz ? 86400 : 300, time: (i, long) => (long ? v.when(s.t[ix[i]] + s.step) : v.day(s.t[ix[i]])), onCursor,
    label: `Output of this ${c.noun} and light over time. The slider below moves through it.`,
    panels: [
      { title: `This ${c.noun}`, unit: "% of rated power", max: 110, ticks: [0, 50, 100], grow: 2, series: [...(pts ? [{ name: "low edge", cls: "edge", v: p("lo") }, { name: "high edge", cls: "edge", v: p("hi") }, { name: "expected", cls: "peer", v: p("expected") }] : []), mine] },
      { title: W ? "Sunlight, measured" : "Brightness, estimated", unit: W ? "W/m²" : "0 to 1, from the neighbors", max: W ? 1200 : 1, series: hasLight ? [{ name: "light", cls: "sun", v: take(s.light), area: W }] : undefined, empty: hasLight ? null : "No light reading" },
    ],
  });
}
