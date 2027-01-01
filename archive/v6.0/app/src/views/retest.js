// Step two: choose when to look again, from the neighbors, the sun and the light. The circuit's own later readings stay out.
import { announce, h, icon } from "../dom.js";
import { loadCase, wait } from "../cases.js";
import { caseBar } from "../casebar.js";
import { weekChart } from "../weekchart.js";
import { choose, OUTCOMES, starts } from "../lib/decide.js";
import { EXPLANATIONS, matches, predictedLoss, SUN_NEAR } from "../lib/policy.js";
const pc = (v) => `${Math.round(v * 100)}%`;
export const METHODS = { si: "SI range, four checks", match: "Simple rule: same sun, same power" };

/** Four ranges against the healthy range: could this moment tell a continuing loss from a recovery? */
function moment(c, p, i) {
  const s = c.s, usable = s.good0[i];
  if (!usable) return h("p", { class: "quiet" }, s.el[i] <= 5 ? "The sun is too low here for a fair reading." : "The neighbors have no usable output here.");
  const L = predictedLoss(p.ev, s, i), m = s.m[i], lo = s.lo[i] / m, hi = s.hi[i] / m, X = (v) => `${Math.max(0, Math.min(1, v / 1.3)) * 100}%`, test = p.tests[i];
  const bar = (cls, a, b) => h("span", { class: cls, style: `left:${X(a)};width:calc(${X(b)} - ${X(a)})` });
  const row = (k) => {
    const v = L[k], known = Number.isFinite(v), show = known && (1 - v) * s.hi[i] < s.lo[i];
    const why = !known ? (k === 1 ? `never seen with the sun within ${SUN_NEAR}° of here` : "no loss to scale from") : show ? "would show" : "would hide";
    return h("li", { class: show ? "yes" : "no" }, h("div", { class: "who" }, h("b", {}, EXPLANATIONS[k].name), h("span", {}, EXPLANATIONS[k].example)),
      h("div", { class: "track", "aria-hidden": "true" }, bar("healthy", lo, hi), known ? bar("lossy", (1 - v) * lo, (1 - v) * hi) : null),
      h("div", { class: "says" }, icon(!known ? "unknown" : show ? "check" : "cross"), h("span", {}, why, known ? h("span", { class: "visually-hidden" }, `. Expected ${pc((1 - v) * lo)} to ${pc((1 - v) * hi)} of neighbors, healthy ${pc(lo)} to ${pc(hi)}.`) : null)));
  };
  return h("div", {}, h("ul", { class: "explain" }, [0, 1, 2, 3].map(row)),
    h("p", { class: "scale", "aria-hidden": "true" }, h("span", { class: "k healthy" }), ` a healthy circuit here (${pc(lo)} to ${pc(hi)} of neighbors)`, h("span", { class: "k lossy" }), " if the loss were still there"),
    h("p", { class: "verdict" }, test.every(Boolean) ? "Any of the four would show here. This half hour can be fair." : `Not fair here. ${EXPLANATIONS.filter((_, k) => !test[k]).map((e) => e.short).join(", ")} could still be hiding.`));
}
function matchMoment(c, p, i) {
  if (!c.s.good0[i]) return h("p", { class: "quiet" }, "The neighbors have no usable output here.");
  return h("p", { class: "verdict" }, matches(p.ev, c.s, i) ? "The sun and the neighbors’ power are both close to a moment when the loss was visible. The simple rule would accept this reading." : "The sun or the neighbors’ power is too different from when the loss was visible. The simple rule waits.");
}

export async function retest(id) {
  const c = await loadCase(id), s = c.s, commit = h("section", { class: "commit" }), look = h("section", { class: "moment" }), slider = h("input", { type: "range", min: 0, step: 1, class: "unseen", "aria-label": "Time during the week", onfocus: () => chart.root.classList.add("held"), onblur: () => chart.root.classList.remove("held") });
  const chart = weekChart(c, { onPick: (i) => { c.pick = i; paint(); } });
  const vis = chart.visible;
  slider.max = vis.length - 1;
  slider.addEventListener("input", () => { c.pick = vis[+slider.value]; paint(); });
  const seg = h("fieldset", { class: "seg" }, h("legend", { class: "visually-hidden" }, "Method"), Object.entries(METHODS).filter(([k]) => k === "match" || !c.onlySimple).map(([k, name]) => h("label", {}, h("input", { type: "radio", name: "method", value: k, checked: c.method === k, onchange: () => { c.method = k; c.pick = null; paint(); announce(chosenText()); } }), h("span", {}, name))));
  const proof = h("p", { role: "status" });

  function chosenText() {
    const w = c.plan().windows;
    if (!w.length) return c.result().why;
    const a = starts(s, w[0]);
    return `First fair half hour: ${c.date(s.t[a])}, ${c.clock(s.t[a])} to ${c.clock(s.t[w[0]] + s.step)}. ${wait(s.t[a] - s.now)} after the ratio recovered.`;
  }
  function paint() {
    const p = c.plan(), w = p.windows, done = c.locked[c.method], r = done ? c.result() : null;
    const i = c.pick ?? (w.length ? w[0] - 2 : vis.find((j) => s.t[j] >= s.now && s.good0[j]) ?? vis[0]);
    chart.draw(p, i, r);
    slider.value = Math.max(0, vis.indexOf(i));
    const words = `${c.date(s.t[i])}, ${c.clock(s.t[i])}`;
    slider.setAttribute("aria-valuetext", words + (c.method === "si" ? `. ${p.tests[i].filter(Boolean).length} of 4 explanations would show.` : p.q[i] ? ". Accepted." : ". Not accepted."));
    const put = (el, ...k) => el.replaceChildren(...k.flat().filter(Boolean));
    put(look, h("h2", {}, words), h("p", { class: "quiet" }, s.t[i] < s.now ? "This is before the retest search begins." : "Tap or drag anywhere on the week to test another moment."), p.ev.length ? (c.method === "si" ? moment(c, p, i) : matchMoment(c, p, i)) : h("p", { class: "quiet" }, "There is no clear loss in the alert window to test against."));
    put(commit, r ? verdict(r) : [h("h2", {}, w.length ? "The retest, chosen blind" : "No fair retest"), h("p", {}, chosenText()),
        w.length ? h("p", { class: "quiet" }, w.length > 1 ? `If that reading is good, the next is ${c.date(s.t[w[1]])}. Two good days are needed.` : "It is the only one in seven days, and two good days are needed.") : null,
        h("button", { class: "btn primary", onclick: () => { c.locked[c.method] = new Date().toISOString(); c.pick = null; paint(); const x = c.result(); announce(`${OUTCOMES[x.outcome].name}. ${x.why}`); commit.querySelector("h2")?.focus({ preventScroll: true }); } }, icon("lock"), w.length ? "Lock the time, show the readings" : "Close the search and record why")]);
  }
  function verdict(r) {
    const o = OUTCOMES[r.outcome], word = { low: "low", back: "normal", mixed: "mixed", missing: "missing" };
    return [h("h2", { class: `outcome ${r.outcome}`, tabindex: -1 }, o.name), c.later ? h("p", { class: "later" }, h("b", {}, "But then: "), c.later) : null, h("p", {}, r.why),
      r.reads.length ? h("ol", { class: "reads" }, r.reads.map((x) => { const ys = s.y.slice(x.from, x.end + 1).filter(Number.isFinite), ms = s.m.slice(x.from, x.end + 1); const q = ys.length ? ys.reduce((a, b) => a + b) / ys.length / (ms.reduce((a, b) => a + b) / ms.length) : NaN; return h("li", {}, h("b", {}, `${c.date(s.t[x.from])}, ${c.clock(s.t[x.from])}`), ` ${Number.isFinite(q) ? pc(q) + " of neighbors" : "no readings"}, ${word[x.verdict]}`); })) : null,
      h("p", {}, h("b", {}, "Next: "), r.next ?? o.next), h("a", { class: "btn primary", href: `#/case/${c.id}/record` }, "Open the record", icon("next")),
      h("button", { class: "btn", onclick: () => { delete c.locked[c.method]; paint(); announce("Readings hidden again."); } }, icon("restart"), "Hide the readings")];
  }
  const el = h("article", { class: "case" }, caseBar(c, 1),
    h("header", { class: "lede" }, h("h1", {}, "When could we have caught it?"), h("div", {}, h("p", { class: "state" }, "A good reading only counts if the old problem would have shown at that moment. So we test each moment against four things that could still be wrong, before looking at this circuit again."), seg, h("p", { class: "quiet define" }, `SI, Super Intelligence, is the federal term for AI. Here it ${c.lightKind === "model" ? "estimates how much light comes straight from the sun, and " : ""}learned how far a healthy circuit can sit from its neighbors. The four checks are written rules.`))),
    h("div", { class: "bench" }, h("div", { class: "weekbox" }, chart.root, slider), commit, look),
    h("section", { class: "notes" },
      h("div", { id: "peek" }, h("h2", {}, "Can it peek?"), h("p", {}, "The choice uses the alert, the neighbors, the sun’s position and the light. Try it: fill the hidden readings with random numbers and choose again."),
        h("button", { class: "btn", onclick: () => {
          const y = s.y.map((v, i) => (s.t[i] >= s.now ? Math.random() * 1.2 : v)), a = c.plan().windows, b = choose({ ...s, y }, c.method).windows, same = a.length === b.length && a.every((v, i) => v === b[i]);
          proof.textContent = same ? `Same choice. ${s.y.filter((_, i) => s.t[i] >= s.now).length.toLocaleString()} later readings were replaced and ${a.length ? "no retest time moved" : "there was still no fair retest"}.` : "The choice changed. That is a bug, please report it.";
        } }, "Scramble the hidden readings"), proof),
      h("div", {}, h("h2", {}, "What the light line means"), h("p", {}, c.lightKind === "model" ? "The share of light arriving straight from the sun, estimated by Model A from the other circuits’ power and the sun’s position. This is a stored prediction. A cautious lower estimate is used when planning. The retest never sees the measured direct beam. Two total-light sensors are used only to correct for panels that face different ways."
        : c.lightKind === "measured" ? "The share of light arriving straight from the sun, from the two light columns in your file." : "A brightness index: the neighbors’ output against a clear sky. No light split was measured here and the sunlight model was not validated here, so we make no claim about direct light. That makes the shadow row weaker at this site."))));
  paint(); return el;
}
