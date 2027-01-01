// When a loss shows. Counts from days when a loss was known to be there, by light and output. Cells without enough days have no number.
import { h } from "../dom.js";
import { engines } from "./engines.js";
import { bar, TYPES, us } from "./parts.js";
/** The rules the map was counted for. `from`: neighbour output under which the rule is off. */
const RULES = {
  model_c: { name: "v6 alarm", from: 0.1, say: "the v6 alarm", about: "The v6 alarm is the one on the scan page. It is on when the middle shortfall over the last 72 usable readings reaches about 10%. It does not judge readings with neighbors under 10% or over 80% of rated power. Each inverter was counted with a limit set on the others." },
  conventional: { name: "Ordinary alarm", from: 0.2, say: "the ordinary alarm", about: "The ordinary alarm needs output 10% under the neighbors for 15 minutes. It is off when they make under 20%." },
};
const pc = (x) => `${Math.round(100 * x)}%`, n = (x) => x.toLocaleString("en-US");
const words = (r) => `flagged by the v6 alarm in ${pc(r.share)} of readings${r.share ? ` (95% range ${pc(r.lo)} to ${pc(r.hi)})` : ", because it does not judge neighbors under 10%"}, from ${n(r.n)} readings on ${r.n_days} days and ${r.n_devices} device${r.n_devices === 1 ? "" : "s"}.`;
export const NOT_REPAIR = "This is how often the alarm was on when a loss was known to be there. It is not a chance that anything is repaired.";

/** The map's answer for this recording at reading k. */
export function showNow(v, k) {
  const { s, E } = v, light = s.light?.[k] ?? null, output = s.ref[k], W = /W\/m/.test(v.c.light_kind), rank = v.seen(k).hypotheses.slice().sort((a, b) => b.score - a.score), top = rank.find((x) => E.table.light_kind[x.id]?.startsWith("brightness"))?.id ?? "string_loss";   // only losses the map counted on this light scale; shade was counted on another
  if (light === null || output === null) return h("p", {}, "There is no light or neighbor reading at this moment, so nobody can say.");
  if (W) return h("p", {}, "Not known. The map was counted at a farm with estimated brightness. Every trial in this file was done in strong sun, so it cannot say how weak light changes things.");
  const r = E.visibility.visibility({ ...E.table, rows: E.table.model_c }, { type: top, light, output }), at = `Brightness ${light.toFixed(2)}, neighbors at ${pc(output)} of rated power. `;
  return h("div", {}, h("p", {}, r?.supported ? `${at}If this were a ${TYPES[top].toLowerCase()}: moments like this were ${words(r)}` : `${at}Not known. Too few days with a known ${TYPES[top].toLowerCase()} looked like this.`), h("p", { class: "quiet" }, NOT_REPAIR, " ", h("a", { href: "#/v6/map" }, "See the whole map")));
}

export async function map() {
  const { table: T } = await engines(), kinds = [...new Set(T.rows.map((r) => r.type))], L = T.bins.light, O = T.bins.output, NAMES = { ...TYPES, string_loss: "One string missing", string_loss_multi: "Two or more strings missing", shading: "Building shadow" }, SRC = { ca_2107: "California farm, inverter power. The loss is known from DC current", md_canopy: "Maryland carport, one circuit. The shadow is known from other weeks", utfpr: "Brazil trials, one string, strong sun only" };
  let rule = "model_c", kind = kinds.includes("string_loss") ? "string_loss" : kinds[0]; const box = h("div"), about = h("p"), range = (x, to) => (to > 1 ? `${pc(x)} or more` : `${pc(x)} to ${pc(to)}`), say = h("p", { class: "state", role: "status" });
  function paint() {
    const from = T.rows.find((r) => r.type === kind).source, U = RULES[rule], rows = T[rule].filter((r) => r.type === kind), at = (l, o) => rows.find((r) => r.light_bin === l && r.output_bin === o), ok = rows.filter((r) => r.supported), good = ok.filter((r) => O[r.output_bin + 1] > U.from), off = ok.length > good.length, lo = good.length ? Math.min(...good.map((r) => r.share)) : null, hi = good.length ? Math.max(...good.map((r) => r.share)) : null;
    say.textContent = good.length ? (lo === hi ? `Seen in ${pc(lo)} of readings in the one kind of light we could count.` : `The same loss was flagged by ${U.say} in ${pc(lo)} to ${pc(hi)} of readings, depending on light and output.`) + (off ? ` It is off when neighbors make under ${pc(U.from)}.` : "") : "No kind of light has enough days. There is no number to give.";
    about.textContent = U.about; box.replaceChildren(h("p", {}, `${SRC[from] ?? from}. Light: ${us(T.light_kind[kind])}.`), h("div", { class: "tablewrap free", tabindex: 0, role: "region", "aria-label": "Visibility map" }, h("table", { class: "v6map" }, h("caption", {}, "Rows: neighbor output, % of rated power. Columns: light. Each cell: share of five-minute readings in which the alarm was on."),
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Neighbor output"), L.slice(0, -1).map((x, l) => h("th", { scope: "col" }, `Light ${x} to ${Math.min(1, Math.round(L[l + 1] * 100) / 100)}`)))),
      h("tbody", {}, O.slice(0, -1).map((x, o) => ({ x, o })).reverse().map(({ x, o }) => h("tr", {}, h("th", { scope: "row" }, range(x, O[o + 1])), L.slice(0, -1).map((_, l) => { const r = at(l, o); return r?.supported ? h("td", { style: `--v:${r.share}` }, h("b", {}, pc(r.share)), h("small", {}, O[o + 1] <= U.from ? "Off here by design" : `95% range ${pc(r.lo)} to ${pc(r.hi)}`), h("small", {}, `${n(r.n_intervals)} readings`), h("small", {}, `${r.n_days} days, ${r.n_devices} device${r.n_devices === 1 ? "" : "s"}`)) : h("td", { class: "none" }, h("span", {}, "Not enough data")); }))))))
    );
  }
  paint();
  return h("div", { class: "v5 v6" }, bar("map"), h("div", { class: "page" }, h("h1", {}, "The same loss can hide."), say, h("p", { class: "later" }, h("b", {}, NOT_REPAIR)), h("fieldset", { class: "seg" }, h("legend", { class: "visually-hidden" }, "Kind of loss"), kinds.map((k) => h("label", {}, h("input", { type: "radio", name: "v6kind", value: k, checked: k === kind, onchange: () => { kind = k; paint(); } }), h("span", {}, NAMES[k] ?? k)))), " ", h("fieldset", { class: "seg" }, h("legend", { class: "visually-hidden" }, "Which alarm"), Object.entries(RULES).map(([k, r]) => h("label", {}, h("input", { type: "radio", name: "v6rule", value: k, checked: k === rule, onchange: () => { rule = k; paint(); } }), h("span", {}, r.name)))), box, about,
    h("p", { class: "quiet" }, "The retest planner does not use this map. Leaving the map out changed no result in the study."), h("p", { class: "quiet" }, `Counted on: ${T.fitted_on}. A cell needs at least ${T.support?.intervals ?? 100} readings, ${T.support?.days ?? 10} days and ${T.support?.devices ?? 5} devices. Hatched cells have fewer, so they get no number.`)));
}
