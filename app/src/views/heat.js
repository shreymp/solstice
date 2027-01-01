// HeatTrace: a tempting pattern, and what is left of it once the comparison is fair.
import { announce, h, s as S } from "../dom.js";
import { get } from "../cases.js";
const STEPS = [
  { label: "Same light, same temperature", say: "Warming panels look about 1% worse than cooling ones. It would be easy to stop here and call it a thermal signature." },
  { label: "Also the same sun angle and half of the day", say: "The sign flips. Mornings warm and afternoons cool, so the first comparison was mostly comparing mornings with afternoons." },
  { label: "Also the same light trend", say: "About half a percent is left, on far fewer readings. That is too small and too fragile to diagnose anything." },
];
const sign = (v) => `${v > 0 ? "+" : "−"}${Math.abs(v).toFixed(1)}%`;

function loop(d) {
  const root = h("div", { class: "loop", "aria-hidden": "true" }); let i = 0;
  const f = new Intl.DateTimeFormat("en-US", { timeZone: d.tz, hour: "numeric", minute: "2-digit" });
  function draw() {
    const W = Math.max(280, root.clientWidth), H = Math.min(430, Math.max(300, W * .62)), l = 46, b = 42, t = 22, r = 12, tx = d.temp, x0 = Math.floor(Math.min(...tx) / 5) * 5, x1 = Math.ceil(Math.max(...tx) / 5) * 5, y0 = Math.floor(Math.min(...d.perf) * 20) / 20, y1 = Math.ceil(Math.max(...d.perf) * 20) / 20;
    const X = (v) => l + ((W - l - r) * (v - x0)) / (x1 - x0), Y = (v) => t + ((H - t - b) * (y1 - v)) / (y1 - y0), g = S("svg", { "aria-hidden": "true", width: W, height: H, viewBox: `0 0 ${W} ${H}` });
    for (let v = x0; v <= x1; v += 5) g.append(S("line", { class: "grid", x1: X(v), x2: X(v), y1: t, y2: H - b }), S("text", { class: "tick", x: X(v), y: H - b + 18, "text-anchor": "middle" }, `${v}°`));
    for (let v = y0; v <= y1 + 1e-6; v += .05) g.append(S("line", { class: "grid", x1: l, x2: W - r, y1: Y(v), y2: Y(v) }), S("text", { class: "tick", x: l - 7, y: Y(v) + 4, "text-anchor": "end" }, v.toFixed(2)));
    g.append(S("text", { class: "ptitle", x: l, y: 13 }, "Output for each unit of light"), S("text", { class: "ptitle", x: W - r, y: H - 6, "text-anchor": "end" }, "Panel temperature, °C"));
    const top = tx.indexOf(Math.max(...tx)), path = (a, z) => tx.slice(a, z + 1).map((v, k) => `${k ? "L" : "M"}${X(v).toFixed(1)},${Y(d.perf[a + k]).toFixed(1)}`).join("");
    g.append(S("path", { class: "trace ink", d: path(0, Math.min(i, top)) })); if (i > top) g.append(S("path", { class: "trace ink cool", d: path(top, i) }));
    const lab = (k, text, dy) => i >= k && g.append(S("text", { class: "slabel", x: X(tx[k]) + 10, y: Y(d.perf[k]) + dy }, text)); lab(Math.round(top * .2), "Warming", 4); lab(Math.min(tx.length - 1, top + Math.round((tx.length - top) * .93)), "Cooling, dashed", 14);
    const x = X(tx[i]), flip = x > W - 150; g.append(S("circle", { class: "dot ink", cx: x, cy: Y(d.perf[i]), r: 6 }), S("text", { class: "value", x: x + (flip ? -12 : 12), y: Y(d.perf[i]) + (i > top ? 30 : -14), "text-anchor": flip ? "end" : "start" }, f.format(d.t[i] * 1000)));
    root.replaceChildren(g);
  }
  new ResizeObserver(() => root.isConnected && draw()).observe(root);
  return { root, set(k) { i = k; draw(); }, say: (k) => `${f.format(d.t[k] * 1000)}. ${d.temp[k]}°C, ${d.light[k]} watts per square meter, output ${d.perf[k].toFixed(3)} per unit of light, ${d.ramp[k] > 0 ? "warming" : "cooling"}.` };
}

function effects(d, on) {
  const lo = -2, hi = 2, X = (v) => `${((v - lo) / (hi - lo)) * 100}%`;
  return h("ol", { class: "effects" }, d.matched.map((m, k) => h("li", { class: k === on ? "on" : "" }, h("div", {}, h("b", {}, STEPS[k].label), h("span", {}, `${m.matched_intervals.toLocaleString()} readings, ${m.days.toLocaleString()} days`)),
    h("div", { class: "axis", "aria-hidden": "true" }, h("i", { class: "zero", style: `left:${X(0)}` }), h("i", { class: "ci", style: `left:${X(m.perf[1])};width:calc(${X(m.perf[2])} - ${X(m.perf[1])})` }), h("i", { class: "pt", style: `left:${X(m.perf[0])}` })), h("strong", {}, sign(m.perf[0]), h("small", {}, `${sign(m.perf[1])} to ${sign(m.perf[2])}`)))));
}
let step = 0;
export async function heat() {
  const d = await get("data/heat.json"), L = loop(d), say = h("p", { class: "verdict", role: "status" }), eff = h("div"), n = d.t.length;
  const slider = h("input", { type: "range", min: 0, max: n - 1, value: n - 1, "aria-label": "Time of day", oninput: (e) => { L.set(+e.target.value); e.target.setAttribute("aria-valuetext", L.say(+e.target.value)); } });
  L.set(n - 1); slider.setAttribute("aria-valuetext", L.say(n - 1));
  const choose = (k) => { step = k; eff.replaceChildren(effects(d, k)); say.textContent = STEPS[k].say; };
  const bars = Object.entries(d.held_out).filter(([k]) => ["light and sun angle", "+ temperature", "+ thermal history", "neighbours only", "neighbours + thermal history"].includes(k)), names = { "light and sun angle": "Light and sun angle", "+ temperature": "plus temperature", "+ thermal history": "plus warming and cooling history", "neighbours only": "Neighboring circuits only", "neighbours + thermal history": "plus temperature and history" }, mx = Math.max(...bars.map((b) => b[1]));
  const el = h("div", { class: "page" }, h("h1", {}, "Do panels behave differently while they warm?"), h("p", { class: "state" }, `HeatTrace compares the same circuit warming and cooling. On ${new Date(d.t[0] * 1000).toLocaleDateString("en-US", { timeZone: d.tz, month: "long", day: "numeric", year: "numeric" })} the two halves of the day trace different paths. The question is whether heat is the reason.`),
    h("div", { class: "heat" }, h("section", {}, L.root, slider, h("p", { class: "quiet" }, `NIST Ground Array, Maryland, circuit 3. Panel temperature was measured on the back of the panels. This was the steadiest of the ${d.days_eligible} full days in the held-out year.`)),
      h("section", {}, h("h2", {}, "Make the comparison fair"), h("fieldset", { class: "seg stack" }, h("legend", { class: "visually-hidden" }, "What to match"), STEPS.map((s, k) => h("label", {}, h("input", { type: "radio", name: "ht", checked: k === step, onchange: () => { choose(k); announce(s.say); } }), h("span", {}, s.label)))), eff, say, h("p", { class: "quiet" }, "Bars show warming minus cooling, in output per unit of light, with a 95% range from resampling whole days."))),
    h("section", { class: "band" }, h("h2", {}, "Does heat help predict output?"), h("p", {}, "Tested on 2017, after training on 2015 and 2016. Temperature helps a lot. Knowing whether the panel was warming or cooling adds almost nothing."),
      h("table", { class: "bars" }, h("caption", {}, "Average error, percent of rated power. Shorter is better."), h("tbody", {}, bars.map(([k, v]) => h("tr", {}, h("th", { scope: "row" }, names[k]), h("td", {}, h("div", { class: "barcell" }, h("i", { style: `width:${(v / mx) * 70}%` }), h("span", {}, v.toFixed(2)))))))),
      h("p", {}, h("b", {}, "What we do with this. "), "HeatTrace stays a research view. It never feeds the retest choice, and we make no claim that it finds cracked cells or bad connections.")));
  choose(step); return el;
}
