// The v4 retest study, as a page. EXPERIMENTAL and separate from the frozen demo: nothing here changes a case, a rule or a score.
// Every number is read from data/v4/summary.json, which science/v4_export.py copies from results/v4/.
import { h } from "../dom.js";
import { get } from "../cases.js";
const f1 = (v) => (Number.isFinite(v) ? v.toFixed(1) : "n/a"), ci = (a) => (a ? `${f1(a[0])} to ${f1(a[1])}` : "n/a"), pc = (v) => `${Math.round(v * 100)}%`;
const table = (caption, head, rows, cls = "") => h("div", { class: "tablewrap free", tabindex: 0, role: "region", "aria-label": caption }, h("table", { class: `text ${cls}` }, h("caption", {}, caption), h("thead", {}, h("tr", {}, head.map((x) => h("th", { scope: "col" }, x)))), h("tbody", {}, rows.map((r) => h("tr", {}, r.map((x, i) => (i ? h("td", {}, x) : h("th", { scope: "row" }, x))))))));
const file = (f, t) => h("li", {}, h("a", { href: `files/${f}`, target: "_blank" }, t));

export async function study() {
  const S = await get("data/v4/summary.json"), T = S.test, op = T.operating_points, sc = T.test_scores, ga = S.ga, rk = T.ranking, hi = T.history_test;
  const rows = [["Close at once", "immediate"], ["Wait 24 hours, then look", "wait24"], ["Simple matching, uses the learned range (old reference)", "ref"], ["Simple matching, no model at all (the control)", op["model-free control"]], ["Four checks, fixed range", op["fixed band"]], ["CloudProbe app: four checks, learned range", "app"]];
  const A = sc.app, C = sc[op["model-free control"]], d = T.paired_differences[`app minus ${op["model-free control"]}`], dF = T.paired_differences[`app minus ${op["fixed band"]}`];
  const ew = T.equal_workload["model-free control"], ewF = T.equal_workload["fixed band"], flag = T.app_plus_recent_alert_flag, pp = (v) => `${Math.round(v * 100)}%`, pts = (c) => `${Math.round(c[0] * 100)} to ${Math.round(c[1] * 100)} points`;
  const edge = ew.app_minus_rival_repeats_per_close_ci95[1] < 0, tie = ewF.app_minus_rival_repeats_per_close_ci95[0] <= 0 && ewF.app_minus_rival_repeats_per_close_ci95[1] >= 0;
  const more = d.repeat_per_100_ci95[0] > 0, quieter = d.quiet_per_100_ci95[0] > 0;
  const verdict = `Planned comparison: against the model-free control, the app closed ${quieter ? "more" : "about the same number"} alerts quietly (${f1(d.quiet_per_100)} more per 100), and ${more ? "also accepted more repeat stops" : "did not clearly accept more repeat stops"} (${f1(d.repeat_per_100)} more per 100, interval ${ci(d.repeat_per_100_ci95)}). ${more ? "So on the question “more resolved without more repeats?” the answer here is no." : ""} The two do not close the same number of cases, which is why a second comparison below looks at equal volume.`;
  return h("div", { class: "page evidence" }, h("h1", {}, "Retest study, version 4"),
    h("p", { class: "quiet" }, h("b", {}, "Experimental. "), "This is a separate study. The demo cases and the retest rule (policy 3) are unchanged and frozen. A person decides every alert. Nothing on this page closes one."),
    h("div", { class: "answer" },
      h("div", {}, h("h2", {}, "Short answer"), h("p", {}, verdict), h("p", {}, `Per 100 stops that looked cleared, the app closed ${f1(A.quiet_per_100)} with seven quiet days after and ${f1(A.repeat_per_100)} that stopped again. The control as tuned closes far fewer (${f1(C.quiet_per_100)} quiet, ${f1(C.repeat_per_100)} stopped again), so a different-workload comparison is shown below, labelled as added later.`)),
      h("div", {}, h("h2", {}, "What this does not show"), h("p", {}, "One farm in California, one stretch of later dates, no maintenance logs, no operator and no student user yet. Most alerts stay open under every method, and most closes still stop again. This is not a safety result and not a savings result."))),
    h("section", { class: "band" }, h("h2", {}, "The held-out comparison"),
      h("p", {}, `${T.blocks.test} returned stop episodes on later dates than anything used to choose a setting. Settings were frozen on earlier dates before this block was scored (${T.blocks.train} train, ${T.blocks.tune} tune, ${T.blocks.purged} dropped as a gap).`),
      table("Held-out block, per 100 stop episodes", ["Method", "Closed", "Quiet 7 days after", "Stopped again", "Follow-up unknown", "Left open for a person", "Median hours to close"], rows.map(([name, k]) => { const x = sc[k]; return [name, String(x.closed), `${f1(x.quiet_per_100)}  (${ci(x.quiet_per_100_ci95)})`, `${f1(x.repeat_per_100)}  (${ci(x.repeat_per_100_ci95)})`, String(x.unknown), String(x.open), x.median_hours_to_close == null ? "n/a" : f1(x.median_hours_to_close)]; }), "nums"),
      h("p", { class: "quiet" }, `“Stopped again” counts any new stop run in the week after the close. ${A.continued} of the app's ${A.repeat} were the original stop continuing without a documented return to normal output, and ${A.new_episode} were a new episode after one. Follow-up is unknown when the week has too few strong-light readings or too many gaps; those are not counted as quiet.`),
      h("div", { class: "notes flat" },
        h("div", {}, h("h3", {}, "Added after the held-out block was first scored: equal review volume"), h("p", {}, `${edge ? "At about the same number of closes the app's closes stopped again a little less often than the control's. " : ""}${tie ? "The learned range itself added nothing over a fixed range. " : ""}Not planned in advance. The control setting that closes nearest as many cases as the app (${ew.closed} against ${ew.app_closed}, chosen by counts only) saw ${pp(ew.repeats_per_close)} of its closes stop again; the app, ${pp(ew.app_repeats_per_close)}. Difference ${pts(ew.app_minus_rival_repeats_per_close_ci95)} (resampling inverters). Against the four checks with a fixed range (${ewF.closed} closes) it was ${pp(ewF.repeats_per_close)} against ${pp(ewF.app_repeats_per_close)}, difference ${pts(ewF.app_minus_rival_repeats_per_close_ci95)}.`)),
        h("div", {}, h("h3", {}, "App minus the model-free control, as tuned"), h("p", {}, `Quiet closes per 100: ${f1(d.quiet_per_100)} (${ci(d.quiet_per_100_ci95)}). Repeat stops per 100: ${f1(d.repeat_per_100)} (${ci(d.repeat_per_100_ci95)}). The control's two tolerances were tuned on earlier dates, never on this block.`)),
        h("div", {}, h("h3", {}, "Does the learned range matter?"), h("p", {}, `App minus the same four checks with a fixed range: quiet ${f1(dF.quiet_per_100)} (${ci(dF.quiet_per_100_ci95)}), repeats ${f1(dF.repeat_per_100)} (${ci(dF.repeat_per_100_ci95)}).`)))),
    h("section", { class: "band" }, h("h2", {}, "Does an inverter's recent history help?"),
      h("p", {}, "Among the app's closes on the held-out block, split by whether the same inverter had another stop episode begin within the 30 days before."),
      table("Recent-alert flag, held-out block", ["Group", "Closes with a known outcome", "Stopped again", "Share"], Object.entries(hi.groups).map(([k, v]) => [k, String(v.closes), String(v.repeat), pc(v.repeat_share)])),
      hi.leave_one_inverter_out_gap_points ? h("p", { class: "quiet" }, `Gap between the two groups, leaving each inverter out in turn: ${f1(hi.leave_one_inverter_out_gap_points[0])} to ${f1(hi.leave_one_inverter_out_gap_points[1])} points. That is a sensitivity check, not a confidence interval.`) : null,
      h("p", {}, "This is a description. Several stops in a row on one inverter can be one fault seen again and again, so the flag shows risk, not cause. It is shown to a person; it never closes or reopens anything.")),
    h("section", { class: "band" }, h("h2", {}, "Ranking cases for review"), rank(rk),
      h("p", {}, `Holding back every close the flag marks leaves ${flag.still_closed} of the app's ${flag.app_closed} closes, ${flag.quiet} quiet and ${flag.repeat} stopped again. That is ${f1(flag.quiet_per_100)} quiet and ${f1(flag.repeat_per_100)} repeats per 100, at the cost of sending ${flag.withheld_by_flag} cases to a person.`)),
    h("section", { class: "band" }, h("h2", {}, "Where a person stays in charge"), h("ul", { class: "plain" }, [
      "CloudProbe says “recovery unverified, show to a person”. It never says “repaired”. The simulated closure on this page is a scoring device, not a button in the app.",
      "Cases left open are the ones the method could not test. They are a work list, not a failure to hide.",
      "A person should read the original loss, the retest readings and the history flag, then decide. If the flag is on, check the inverter's event log first.",
      "The study cannot see why an inverter stopped. A repeat stop can be a new problem or the old one.",
    ].map((t) => h("li", {}, t)))),
    h("section", { class: "band" }, h("h2", {}, "Limits"), h("ul", { class: "plain" }, [
      `One site and one owner. ${T.returned_episodes_total} stop episodes on 24 inverters over six years, many from the same long outages. Inverters, not episodes, are the unit that is resampled.`,
      "An “episode” and a “repeat” are definitions chosen for this study (see the study notes). A different restart rule moves the counts. The rules were fixed before the held-out block was scored, but after development data showed a weaker rule counted cloud-hidden clearings as new stops.",
      "The learned range (Model B) was trained on this farm's earlier years. The held-out block is later in time, but the farm is not new to it. Georgia is the only site it has never seen, and Georgia is exploratory here.",
      "Brightness is now scaled from the neighbours' past 60 days only. That changes counts against the frozen benchmark, so the two are reported apart and are not comparable.",
      "No maintenance log confirms any repair or any cause.",
    ].map((t) => h("li", {}, t)))),
    h("section", { class: "band" }, h("h2", {}, "Georgia, exploratory only"), h("p", {}, "The 30-day history idea came from looking at Georgia, so Georgia cannot confirm it. The settings above were not changed for Georgia."),
      ga ? table("Georgia with the same definitions and California settings", ["Method", "Closed", "Quiet", "Stopped again", "Unknown"], rows.map(([name, k]) => { const x = ga.v4_definitions_scores[k]; return x ? [name, String(x.closed), String(x.quiet), String(x.repeat), String(x.unknown)] : null; }).filter(Boolean)) : h("p", {}, "Not run.")),
    h("section", { class: "band" }, h("h2", {}, "Not done yet"), h("ul", { class: "plain" }, [
      "An independent site (PVDAQ 1202, then 1203). The protocol is written and empty. Eligibility is unchecked.",
      "A conversation with an operator, to set the acceptable repeat rate and review workload.",
      "A test with real users. The checklist is written; nobody has used it.",
    ].map((t) => h("li", {}, t))), h("ul", { class: "plain" }, file("V4_STUDY.md", "Study notes: design, results, limits, what changed"), file("V4_SITE_PROTOCOL.md", "Independent-site protocol (template)"), file("V4_USER_TEST_CHECKLIST.md", "Real-user test checklist (template)"), file("AUTHORSHIP.md", "Who did what"))));
}

function rank(rk) {
  if (!rk.fitted) return h("div", {}, h("p", {}, "No ranking model was fitted. There was too little independent history."), h("p", { class: "quiet" }, `Needed ${JSON.stringify(rk.gate)}; had ${JSON.stringify(rk.have)}. The history flag above is shown as a description only.`));
  const t = rk.test; if (!t) return h("p", {}, "Fitted on earlier dates, not yet scored on the held-out block.");
  const lo = t.model_minus_flag_repeats_caught_ci95;
  return h("div", {}, h("p", {}, `A small regularised model (five history numbers, no inverter or site names) ranked the held-out closes for review. At the flag's workload, ${t.review_count_flag} of ${t.review_count_flag + (rk.have.test_closed - t.review_count_flag)} cases held back, it caught ${t.repeats_caught_by_model_same_count} of the ${t.repeats_in_test} repeats; the flag caught ${t.repeats_caught_by_flag}. That comparison is close to uninformative, because the flag already holds back most closes.`),
    h("p", {}, `Model minus flag: ${t.repeats_caught_by_model_same_count - t.repeats_caught_by_flag}, interval ${lo[0]} to ${lo[1]} (resampling inverters). ${lo[0] > 0 ? "The model is better." : "The interval includes zero, so the model is not shown to be better and is not kept."}`),
    h("p", { class: "quiet" }, "It ranks cases for a person. Its scores are not probabilities and nothing is validated as a fault probability."));
}
