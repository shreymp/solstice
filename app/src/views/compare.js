// Two measured alerts side by side, lined up by time since each alert. Different places, different days, no shared cloud.
import { h } from "../dom.js";
import { stackChart } from "../chart.js";
import { loadCase, wait } from "../cases.js";
import { SITES } from "../lib/sites.js";
import { OUTCOMES, starts } from "../lib/decide.js";
import { caseSelect } from "../casebar.js";
import { METHODS } from "./retest.js";
import { ROLE, TYPE } from "../facts.js";
import { panelsFor } from "./investigate.js";
const state = { a: "md-shadow", b: "ga-stop", method: "si" };

export async function compare() {
  
  const [A, B] = await Promise.all([loadCase(state.a), loadCase(state.b)]), again = () => dispatchEvent(new HashChangeEvent("hashchange"));
  const both = [A, B], span = Math.max(...both.map((c) => c.t.at(-1) - c.t[0]));
  const col = (c, key, id) => {
    const mins = (i) => Math.round((c.t[i] - c.t[0]) / 60), panels = panelsFor(c, true).slice(0, 2);
    const ch = stackChart({ t: c.t, tick: c.step === 60 ? 300 : 900, compact: true, panels, time: (i, long) => (long ? `${mins(i)} min, ${c.at(i)} ${c.siteInfo.tzLabel}` : `${mins(i)} min`), label: `${c.name}. Relative output and actual power by minutes since the alert.` });
    ch.mark([{ i: c.k, text: "Seemed to recover" }]); ch.show(c.end, c.k);
    const slider = h("input", { type: "range", class: "unseen", onfocus: () => ch.root.classList.add("held"), onblur: () => ch.root.classList.remove("held"), min: 0, max: c.end, value: c.k, "aria-label": `Time in ${c.name}`, oninput: (e) => { ch.move(+e.target.value); e.target.setAttribute("aria-valuetext", `${mins(+e.target.value)} minutes. ${c.pct(+e.target.value)} of neighbors, ${c.own(+e.target.value)} kW.`); } });
    ch.root.addEventListener("pointermove", () => { slider.value = ch.cursor; });
    return h("section", { class: "side" }, caseSelect(c.id, (v) => { state[key] = v; again(); }, key === "a" ? "First" : "Second", id), h("div", { class: "sidechart" }, ch.root), slider);
  };
  const facts = (c, m) => { const p = c.plan(m), r = c.result(m), w = p.windows[0], s = c.s, e = w === undefined ? null : starts(c.s, w); const width = w === undefined ? null : (s.hi[w - 2] - s.lo[w - 2]) / s.m[w - 2]; return { p, r, at: e === null ? "None in seven days" : `${c.date(s.t[e])}, ${c.clock(s.t[e])}`, wait: e === null ? "7 days, still open" : wait(s.t[e] - s.now), width: m !== "si" ? "Fixed at 95% and up" : width === null ? "None" : `${Math.round((s.lo[w - 2] / s.m[w - 2]) * 100)}% to ${Math.round((s.hi[w - 2] / s.m[w - 2]) * 100)}% of neighbors` }; };
  const F = both.map((c) => ({ si: facts(c, "si"), match: facts(c, "match") })), m = state.method, o = m === "si" ? "match" : "si";
  const row = (name, f, same) => h("tr", {}, h("th", { scope: "row" }, name), both.map((c, i) => { const v = f(c, F[i][m]), w = same ? null : f(c, F[i][o]); return h("td", {}, h("span", {}, v), w && w !== v ? h("small", {}, `${o === "si" ? "SI" : "Simple rule"}: ${w}`) : w ? h("small", {}, `${o === "si" ? "SI" : "Simple rule"}: same`) : null); }));
  return h("div", { class: "page widepage" }, h("div", { class: "lede" }, h("h1", {}, "Same question, different sun"), h("div", {}, h("p", { class: "state" }, "These are separate events at separate sites. Each circuit is compared only with its own neighbors. Each chart starts when its own alert began, and the time scales differ. Both cases are shown to the end."),
      h("fieldset", { class: "seg" }, h("legend", { class: "visually-hidden" }, "Method"), Object.entries(METHODS).map(([k, n]) => h("label", {}, h("input", { type: "radio", name: "cm", checked: m === k, onchange: () => { state.method = k; again(); } }), h("span", {}, n)))))),
    h("div", { class: "sides" }, col(A, "a", "cmp-a"), col(B, "b", "cmp-b")),
    h("div", { class: "tablewrap free", tabindex: 0, role: "region", "aria-label": "Comparison" }, h("table", { class: "cmp" }, h("caption", {}, `Decision by ${m === "si" ? "SI" : "the simple rule"}, with the other method underneath.`), h("thead", {}, h("tr", {}, h("td", {}), both.map((c) => h("th", { scope: "col" }, c.siteInfo.place.split(", ").at(-1), h("small", {}, c.siteInfo.place.split(", ")[0]))))),
      h("tbody", {}, row("Site was used for", (c) => ROLE[c.site], true), row("Installation", (c) => TYPE[c.site], true), row("Readings", (c) => (c.step === 60 ? "Every minute" : `Every ${c.step / 60} minutes`), true), row("First fair retest", (c, f) => f.at), row("Wait", (c, f) => f.wait), row("Healthy range there", (c, f) => f.width), row("Outcome", (c, f) => OUTCOMES[f.r.outcome].name)))),
    h("p", { class: "quiet" }, `${Math.round(span / 60)} minutes is the longest window shown. Neither site gives the other a reference.`));
}
