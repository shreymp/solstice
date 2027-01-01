// The scores, in the order the protocol fixed before scoring, so a loss sits exactly where a win would. tools/v6_export.mjs writes every word and number.
import { h } from "../dom.js";
import { get } from "../cases.js";
import { bar, LIMIT, table, us } from "./parts.js";

export async function results() {
  const S = await get("data/v6_1/summary.json"), T = (t) => (t ? table(us(t.caption), t.head, t.rows, "v5cmp") : null), P = (t) => (t ? h("p", {}, us(t)) : null);
  return h("div", { class: "v5 v6" }, bar("results"), h("div", { class: "page v6results" },
    h("h1", {}, S.headline), h("p", { class: "state" }, us(S.lead)), h("p", { class: "later" }, h("b", {}, S.status_note)),
    S.questions.map((q) => h("section", { class: "band", "aria-labelledby": `q-${q.id}` }, h("h2", { id: `q-${q.id}` }, q.ask), h("p", { class: "v6answer" }, h("b", {}, q.answer)), P(q.say), T(q.table), P(q.range), P(q.note), T(q.more))),
    h("section", { class: "band" }, h("h2", {}, "Each site, and the weakest"), P(S.weakest), T(S.sites)),
    S.removed ? h("section", { class: "band" }, h("h2", {}, "What each part adds"), P(S.removed.say), T(S.removed)) : null,
    h("section", { class: "band" }, h("h2", {}, "What this cannot show"), h("ul", {}, S.limits.map((x) => h("li", {}, us(x)))), h("p", {}, LIMIT)),
    h("section", { class: "band" }, h("h2", {}, "Where the numbers come from"), h("p", {}, "This page only prints them. Each file is fingerprinted, so a changed number can be traced."), T(S.sources))));
}
