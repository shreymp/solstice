// The strip shared by the three steps of a case: which case, which step.
import { h } from "./dom.js";
import { CASES } from "./cases.js";
import { SITES } from "./lib/sites.js";

export function caseSelect(value, onchange, label, id) {
  const sel = h("select", { id, onchange: (e) => onchange(e.target.value) });
  for (const [key, s] of Object.entries(SITES)) {
    const list = CASES.filter((c) => c.site === key); if (!list.length) continue;
    sel.append(h("optgroup", { label: `${s.place} (${s.name})` }, list.map((c) => h("option", { value: c.id }, `${c.name}, ${c.when}`))));
  }
  if (value === "yours") sel.prepend(h("option", { value: "yours" }, "Your file"));
  sel.value = value;
  return h("div", { class: "field inline" }, h("label", { for: id }, label), sel);
}
export function caseBar(c, step) {
  const tabs = [["", "The alert"], ["/retest", "The retest"], ["/record", "The record"]];
  return h("div", { class: "casebar" },
    caseSelect(c.id, (v) => { location.hash = `#/case/${v}`; }, "Case", "case-select"),
    h("nav", { class: "steps", "aria-label": "Steps in this case" }, tabs.map(([p, name], i) => h("a", { href: `#/case/${c.id}${p}`, "aria-current": i === step ? "step" : null }, name))));
}
