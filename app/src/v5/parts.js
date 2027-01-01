// Pieces the v5 pages share.
import { h, icon } from "../dom.js";
import { count, DEMO, span } from "./data.js";
const TABS = [["", "watch", "The watch"], ["/queue", "queue", "Monday’s queue"], ["/results", "results", "Does it work?"]];

export function bar(tab, key) {
  const sel = tab === "watch" ? h("div", { class: "field inline" }, h("label", { for: "v5case" }, "Case"), h("select", { id: "v5case", onchange: (e) => { location.hash = `#/v5/case/${e.target.value}`; } }, DEMO.map((d) => h("option", { value: d.key, selected: d.key === key }, `${d.name}, ${d.when}`)))) : h("p", { class: "v5tag" }, key?.startsWith("queue-") ? h("a", { href: "#/v5/queue" }, "Back to the queue") : "Experimental. A person decides every alert.");
  return h("div", { class: "casebar" }, sel, h("nav", { class: "steps", "aria-label": "Recovery watch" }, TABS.map(([p, id, name]) => h("a", { href: `#/v5${p}`, "aria-current": id === tab ? "page" : null }, name))));
}

/** The three questions, answered with what is known at decision index d. */
export function questions(v, p, d) {
  const { c, F } = v, H = c.past ? c.past.filter((e) => e.doc <= c.now && e.doc > c.now - 30 * 86400).length : null, ninety = c.past ? c.past.filter((e) => e.doc <= c.now && e.doc > c.now - 90 * 86400).length : null, pc = p.demandingMin ? (100 * p.creditedMin) / p.demandingMin : 0;
  const T = v.s.t[0] + d * v.s.step, blind = [...new Set((c.hidden_stops ?? []).filter((t) => t <= T).map(v.day))].slice(0, 2).join(" and ");
  const item = (q, a, ...more) => h("div", { class: "v5q" }, h("h2", {}, q), h("p", { class: "ans" }, a), ...more);
  const with_ = c.stopped_with, names = (x) => (x.length === 1 ? `Inverter ${x[0]}` : `Inverters ${x.slice(0, -1).join(", ")} and ${x.at(-1)}`);
  return h("div", { class: "v5three" },
    item("Has output recovered?", !p.returned ? "Not shown yet" : p.stops ? `It did, then stopped ${p.stops === 1 ? "again" : `${p.stops} more times`}` : "Yes, for now", h("p", { class: "quiet" }, blind ? `It was also down on ${blind} while most neighbors were down, so that was not counted.` : p.returned ? "It made normal output for 30 minutes in strong light. That says nothing about tomorrow." : "It matched its neighbors, but not yet for 30 minutes in strong light.")),
    item("Has it held up when it is hard?", p.demandingMin ? `${span(p.creditedMin * 60)} of ${span(p.demandingMin * 60)}` : "Not tested yet", h("div", { class: "meter", role: "img", "aria-label": `${Math.round(p.creditedMin)} minutes at normal output in light as strong as the alert` }, h("i", { style: `width:${pc}%` })), h("p", { class: "quiet" }, `Running normally while neighbors worked as hard as when the alert began, on ${count(p.creditedDays, "day")}. ${p.passed + p.low ? `${count(p.passed, "fair retest")} passed${p.low ? `, ${p.low} low` : ""}` : "No fair retest yet"}. ${p.unread ? `${count(p.unread, "strong-light reading")} missing.` : "No strong-light readings missing."}`)),
    item("Is this part of a pattern?", H === null ? "No history on file" : H === 0 && !ninety ? "No earlier stops in 90 days" : `${count(H, "earlier stop")} in 30 days`, h("p", { class: "quiet" }, H === null ? "This array has no stop history here. Missing history is not a clean history." : `${ninety ? `${count(ninety, "stop")} in 90 days, over` : "That covers"} ${c.bright_hours_90d} bright hours. `, with_ ? (with_.length ? `${names(with_)} stopped within 15 minutes of this alert. Look for something they share. The readings cannot say what.` : "No other inverter stopped within 15 minutes of this alert.") : "")));
}
export function save(name, data) { const a = h("a", { href: URL.createObjectURL(new Blob([JSON.stringify(data, null, 1)], { type: "application/json" })), download: name }); document.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); }
export const table = (caption, head, rows, cls = "") => h("div", { class: "tablewrap free", tabindex: 0, role: "region", "aria-label": caption }, h("table", { class: `text ${cls}` }, h("caption", {}, caption), h("thead", {}, h("tr", {}, head.map((x) => h("th", { scope: "col" }, x)))), h("tbody", {}, rows.map((r) => h("tr", { class: r.mine ? "mine" : null }, (r.cells ?? r).map((x, i) => (i ? h("td", {}, x) : h("th", { scope: "row" }, x))))))));
export { icon };
