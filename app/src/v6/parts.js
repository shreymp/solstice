// Pieces the v6 pages share.
import { h, icon } from "../dom.js";
import { save } from "../v5/parts.js";
import { redacted } from "./share.js";
export { table } from "../v5/parts.js";
const TABS = [["", "scan", "Scan"], ["/map", "map", "When it shows"], ["/file", "file", "Your file"], ["/results", "results", "Does it work?"]];
export const TYPES = { open_circuit: "Open circuit", short_circuit: "Shorted module", series_resistance: "Added resistance", shunt_loss: "Leak across a cell", string_loss: "Missing string", shading: "Shade", common_cause: "Something the whole site shares", sensor_or_logger: "Sensor or logger fault", unknown: "Unknown" };
export const EVIDENCE = { documented_defect: "Documented defect", controlled_intervention: "Documented. The experimenters did it on purpose", inferred_electrical: "Inferred from a separate electrical channel. Nobody inspected it", environmental_shading: "Documented shadow, not a defect", confirmed_restoration: "Confirmed restoration", unknown: "No event is labelled here", simulation: "Simulated", none: "Your file has no label" };

export function bar(tab, list, key) {
  const pick = tab === "scan" || tab === "retest" ? h("div", { class: "field inline" }, h("label", { for: "v6case" }, "Recording"), h("select", { id: "v6case", onchange: (e) => { location.hash = `#/v6/case/${e.target.value}`; } }, list.map((c) => h("option", { value: c.key, selected: c.key === key }, `${c.name}, ${c.about}`)))) : h("p", { class: "v5tag" }, "Experimental. A person decides.");
  return h("div", { class: "casebar noprint" }, pick, h("nav", { class: "steps", "aria-label": "Spot the defect" }, TABS.map(([p, id, name]) => h("a", { href: `#/v6${p}`, "aria-current": id === tab || (id === "scan" && tab === "retest") ? "page" : null }, name))));
}
/** Two exports and Print. Both files hold only what this page may show now. */
export function exportButtons(v) {      // record.js needs this file, so it is loaded on the click
  const err = h("p", { class: "problem", role: "alert" }), give = (tail, make) => async () => { try { err.textContent = ""; save(`cloudprobe-v6-${v.c.key}${tail}.json`, make(await (await import("./record.js")).buildV6(v))); } catch (e) { err.textContent = `The export failed: ${e.message}.`; } };
  return [h("div", { class: "acts noprint" }, h("button", { class: "btn", onclick: give("", (r) => r) }, icon("down"), "Export for replay"), h("button", { class: "btn", onclick: give("-share", redacted) }, icon("down"), "Export for sharing"), h("button", { class: "btn", onclick: () => window.print() }, icon("print"), "Print")),
    h("p", { class: "quiet noprint" }, v.c.upload ? "“Export for replay” holds your file name, its location, the ratings and the circuit names. Keep it private. “Export for sharing” leaves them out." : "“Export for replay” can be rebuilt from the recording and checked. “Export for sharing” is the short version."), err];
}
export const facts = (rows) => h("dl", { class: "facts wide" }, rows.filter(([, v]) => v !== null && v !== undefined && v !== "").map(([k, v]) => h("div", {}, h("dt", {}, k), h("dd", {}, Array.isArray(v) ? h("ul", {}, v.map((x) => h("li", {}, x))) : v))));
/** Engine files write "neighbours". The pages use American spelling. */
export const us = (t) => String(t ?? "").replaceAll("eighbour", "eighbor");
export const LIMIT = "CloudProbe never certifies a repair, closes a ticket or tells anyone how to work on equipment.";
