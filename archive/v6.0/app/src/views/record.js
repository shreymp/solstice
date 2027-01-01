import { announce, h, icon } from "../dom.js";
import { loadCase } from "../cases.js";
import { caseBar } from "../casebar.js";
import { buildRecord } from "../record.js";
import { METHODS } from "./retest.js";

export function save(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type })), a = h("a", { href: url, download: name });
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}
/** The case in three numbers, so the page leads with what happened. */
function story(c, r) {
  if (!r.readings?.length || c.s.ongoing) return null;
  const x = r.readings.at(-1), n = x.observed.map((v, i) => [v, x.neighbors[i]]).filter(([v]) => v !== null), last = n.length ? `${Math.round((n.reduce((a, [v]) => a + v, 0) / n.reduce((a, [, m]) => a + m, 0)) * 100)}%` : "missing";
  return h("ol", { class: "story", "aria-label": "Output compared with neighbors" }, [[c.pct(c.low), "during the alert"], [c.pct(c.k), "when it seemed to clear"], [last, `at the ${r.readings.length > 1 ? "last " : ""}fair retest`]].map(([a, b]) => h("li", {}, h("strong", {}, a), h("span", {}, b))));
}
export async function record(id) {
  const c = await loadCase(id), r = buildRecord(c), said = h("p", { role: "status" });
  const row = (a, b) => (b === null || b === undefined || b === "" ? null : h("div", {}, h("dt", {}, a), h("dd", {}, b)));
  const list = (a) => (a.length ? h("ul", {}, a.map((x) => h("li", {}, x))) : "None");
  return h("article", { class: "case" }, caseBar(c, 2), h("div", { class: "sheet" },
    h("header", {}, h("h1", {}, r.finding), story(c, r), h("p", { class: "state" }, r.because ?? "The retest times are chosen, but the readings are still hidden."), h("p", {}, h("b", {}, "Next: "), r.next_action)),
    h("div", { class: "acts noprint" }, !r.readings ? h("a", { class: "btn primary", href: `#/case/${c.id}/retest` }, "Go to the retest", icon("next")) : null,
      h("button", { class: r.readings ? "btn primary" : "btn", onclick: () => { save(`cloudprobe-${r.case_id}.json`, JSON.stringify(r, null, 2), "application/json"); said.textContent = "Saved to your downloads. Nothing was sent anywhere."; } }, icon("down"), "Export the data"),
      h("button", { class: "btn", onclick: () => print() }, icon("print"), "Print"), said),
    h("dl", { class: "facts wide" }, c.id === "yours" ? null : row("Case", `${c.name}, ${c.when}`), row("Source", c.id === "yours" ? `Operator file, SHA-256 ${c.sha.slice(0, 16)}…` : `${c.siteInfo.name}, ${c.siteInfo.place}`), row("Circuit", `${c.circuit}, compared with ${c.peers.join(", ")}`), row("Clock and units", `${c.tz === "Etc/GMT+5" ? "Standard time, UTC−5" : `${({ "America/New_York": "Eastern", "America/Chicago": "Central", "America/Denver": "Mountain", "America/Phoenix": "Arizona", "America/Los_Angeles": "Pacific" })[c.tz] ?? c.tz.replace("_", " ")} time`}. Power in kW, scaled by ${r.scaling}.`),
      row("Alert", `${c.date(c.from ?? c.t[0])}, ${c.clock(c.from ?? c.t[0])}. ${r.alert.median_loss === null ? "No clear loss was seen." : `Typical loss ${Math.round(r.alert.median_loss * 100)}% over ${r.alert.loss_seen_intervals} intervals.`}`),
      row("Method", METHODS[c.method]),
      row("Chosen retests", list(r.chosen_retests.slice(0, 3).map((w) => `${w.local}, ${w.wait} after the ratio recovered`))),
      row("Readings", r.readings ? list(r.readings.map((x) => `${x.local}: ${x.verdict === "low" ? "low" : x.verdict === "back" ? "normal" : x.verdict}. Observed ${x.observed.map((v) => (v === null ? "missing" : Math.round(v * 100))).join(", ")} against at least ${x.healthy_low.map((v) => (v === null ? "none" : Math.round(v * 100))).join(", ")} (% of rating).`)) : "Not read yet"),
      r.readings && c.later ? row("What came later", c.later) : null, row("Times locked", r.locked_at ? `${new Date(r.locked_at).toLocaleString("en-US", { dateStyle: "medium", timeStyle: "short" })}, on this computer’s clock. The choice used none of this circuit’s later readings.` : "Not locked"), row("Quality flags", list(r.quality_flags)), row("Limits", list(r.limitations)), row("Versions", `Rule ${r.method.version}, model ${r.method.expected_output_model ?? "none"}, case ${r.case_id}`))));
}
