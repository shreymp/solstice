// Commit a retest, lock it, reveal it. The times are locked before this device's later readings are drawn, exported or read by a rule.
import { announce, h, icon } from "../dom.js";
import { stackChart } from "../chart.js";
import { get } from "../cases.js";
import { cases, openCase, span } from "./data.js";
import { bar, LIMIT, save, table, us } from "./parts.js";
import { alertOf, commit, pending, reached, reveal, SAYS } from "./plan.js";
import { buildV6 } from "./record.js";
const VERDICT = { back: "Normal", low: "Low again", mixed: "Mixed", missing: "Readings missing. Not counted" };

export async function retest(key) {
  const list = await cases(), study = (await get("data/v6/summary.json")).retest_note, v = await openCase(key), { c, s, state: st } = v, noun = c.noun, page = (title, say, ...more) => h("div", { class: "case v5 v6" }, bar("retest", list, key), h("div", { class: "lede" }, h("h1", {}, title), h("p", { class: "state" }, say)), ...more);
  const back = h("div", { class: "page" }, h("a", { class: "btn primary", href: `#/v6/case/${key}` }, "Back to the scan"));
  if (!st.done) return page("Scan it first.", "The retest starts from what happened in the recording. Give your answer there, then come back.", back);
  const A = alertOf(v);
  if (!A) return page("Nothing to retest.", c.P ? "No alarm fired in this recording." : "This recording is too short for a retest, and it has only one neighbor to compare with.", back);
  if (A.clear === null) return page("It never seemed to clear.", `The loss was still showing when the recording ends, so there is no clearing to test. ${LIMIT}`, back);
  const now = s.t[0] + A.clear * s.step, first = s.t.findIndex((t) => t >= now - 86400 && v.slot(s.t.indexOf(t)) < s.step), a = Math.max(0, first), ix = []; for (let k = a; k < s.t.length && s.t[k] < now + 7 * 86400; k++) if (v.slot(k) >= 21600 && v.slot(k) < 72000) ix.push(k);
  const h1 = h("h1"), text = h("p", { class: "state" }), side = h("section", { class: "commit" }), rows = h("div"), holder = h("div", { class: "v6chart" }), note = h("p", { role: "status" }), R = () => (st.shown ? reveal(v, st.plan) : null);
  const upto = () => Math.max(now, reached(v)), settled = () => st.shown > 0 && !pending(v);
  let chart;
  function draw() {
    const T = upto(), pick = (f) => ix.map((k) => { const x = f(k); return x === null || x === undefined ? NaN : x * 100; });
    // The neighbours go last: a hidden stretch of this device must not be labelled as missing readings.
    chart = stackChart({ t: ix.map((k) => s.t[k]), tick: 86400, time: (i, long) => (long ? v.when(s.t[ix[i]] + s.step) : v.day(s.t[ix[i]])), label: `This ${noun} and its neighbors since the loss seemed to clear`, onCursor: () => read(),
      panels: [{ title: "Output", unit: "% of rated power", max: 110, ticks: [0, 50, 100], series: [{ name: `this ${noun}`, cls: "target", v: pick((k) => (s.t[k] < T ? s.y[k] : null)), text: (i) => (s.t[ix[i]] < T && s.y[ix[i]] !== null ? `${Math.round(100 * s.y[ix[i]])}%` : "") }, { name: "neighbors", cls: "peer", v: pick((k) => s.ref[k]) }] }] });
    const pos = (t) => Math.max(0, ix.findIndex((k) => s.t[k] >= t)); holder.replaceChildren(chart.root); chart.show(ix.length - 1, pos(Number.isFinite(T) ? T - s.step : s.t[ix.at(-1)])); const wins = (st.plan?.windows ?? []).map((w, j) => ({ i: pos(w.from), text: String(j + 1) })), same = wins[0] && wins[0].i - pos(now) < ix.length * 0.05; chart.mark([{ i: pos(now), text: same ? "" : "Clear" }, ...wins]); chart.draw(); read();
  }
  const slider = h("input", { type: "range", min: 0, max: ix.length - 1, step: 1, "aria-label": "Time on the chart", oninput: (e) => { chart.move(+e.target.value); read(); } }), readout = h("p", { class: "readout" });
  function read() { const k = ix[chart.cursor], hid = s.t[k] >= upto(), y = s.y[k], r = s.ref[k], say = `This ${noun}: ${hid ? "hidden" : y === null ? "no reading" : `${Math.round(100 * y)}%`}. Neighbors: ${r === null ? "no reading" : `${Math.round(100 * r)}%`}`; slider.value = chart.cursor; slider.setAttribute("aria-valuetext", `${v.when(s.t[k] + s.step)}. ${say}`); readout.replaceChildren(h("b", {}, v.when(s.t[k] + s.step)), h("span", {}, say)); }
  const lock = () => { st.plan = { ...commit(v), locked: true }; paint(); focus(); }, next = () => { st.shown = Math.min(st.plan.windows.length, st.shown + 1); paint(); focus(); }, focus = () => { const t = side.querySelector("h2"); t.setAttribute("tabindex", "-1"); t.focus(); announce(t.textContent); };
  function scramble() { const q = commit(v, () => Math.random()), same = JSON.stringify(q.windows) === JSON.stringify(st.plan.windows); note.replaceChildren(h("b", {}, same ? "Same times." : "The times moved. That is a fault, please report it."), ` We swapped every later reading of this ${noun} for a random number and picked again.`); }
  function paint() {
    const p = st.plan, r = R(), end = settled(), n = p?.windows.length ?? 0, seen = r ? r.log.filter((x) => x.kind === "retest" && x.t <= upto()) : [];
    h1.textContent = !p ? "Did it really clear?" : p.abstain ? "No fair retest exists here." : end ? `${SAYS[r.action]}.` : "The times are locked.";
    text.textContent = !p ? `${A.by === "v6" ? "The ordinary alarm never fired. v6 raised an alarm" : "The ordinary alarm fired"} ${v.when(s.t[A.alert] + s.step)}. ${span(now - s.t[A.alert] - s.step)} later this ${noun} kept up with its neighbors for 15 minutes. That can be a real return, or light in which the loss does not show.` : p.abstain ? us(p.abstain.detail) : end ? us(r.reason.replace(/^[^.]*\. /, "")) : "The rule chose them from the sun and the neighbors. It has not read what this circuit did next, and neither have you.";
    const acts = [];
    if (!p) acts.push(h("h2", {}, "Choose before you look"), h("p", {}, `The rule takes the first half hour each day in which every known form of the loss would show. Two normal retests on different days are needed.`), h("p", { class: "later" }, study), h("button", { class: "btn primary", onclick: lock }, icon("lock"), "Lock the retest"));
    else if (p.abstain) acts.push(h("h2", {}, "The honest answer is “cannot judge”"), h("p", {}, "Leave the alert open. A person decides what to do."));
    else if (!end) acts.push(h("h2", {}, st.shown ? `Retest ${st.shown}: ${VERDICT[seen.at(-1)?.verdict] ?? "not counted"}` : `Retest 1 of ${n}: ${v.when(p.windows[0].from)}`), h("p", {}, st.shown ? `Next: ${v.when(p.windows[st.shown].from)}.` : us(p.windows[0].why)), h("button", { class: "btn primary", onclick: next }, `Reveal retest ${st.shown + 1}`));
    else acts.push(h("h2", {}, `${SAYS[r.action]}, ${v.when(r.at)}`), h("p", {}, `${span(r.at - now)} after it seemed to clear. ${LIMIT}`), h("p", { class: "later" }, h("b", {}, "The label: "), truth(r)), h("a", { class: "btn", href: `#/v6/case/${key}` }, "Back to the scan"));
    if (p) acts.push(h("div", { class: "acts noprint" }, h("button", { class: "btn", onclick: async () => save(`cloudprobe-v6-${key}.json`, await buildV6(v)) }, icon("down"), "Export"), h("button", { class: "btn", onclick: () => window.print() }, icon("print"), "Print"), h("button", { class: "btn", onclick: () => { st.plan = null; st.shown = 0; note.replaceChildren(); paint(); } }, icon("restart"), "Reset")));
    side.replaceChildren(...acts);
    rows.replaceChildren(h("div", { class: "notes" }, p && !p.abstain ? h("div", {}, h("h2", {}, "Locked times"), h("ol", { class: "ledger" }, p.windows.map((w, j) => { const got = seen.find((x) => x.from === w.from); return h("li", {}, h("time", {}, `${j + 1}. ${v.when(w.from)}`), h("span", {}, j < st.shown ? VERDICT[got?.verdict] ?? "Not needed. The watch had ended" : "Hidden")); }))) : h("div", {}),
      h("div", {}, h("h2", {}, "Can it peek?"), h("p", {}, `No. The times are picked from a copy in which this ${noun}'s later readings are blank. A reading that is missing stays missing. It is never replaced by a better one. In live use each time becomes known only as its half hour ends, because the rule waits for the neighbors to show enough light.`), p ? h("button", { class: "btn noprint", onclick: scramble }, `Scramble the later readings`) : null, note),
      end ? h("div", { class: "wide" }, h("h2", {}, "Against simple rules"), table(`What each would have said about this alert. One alert proves nothing. The study is under “Does it work?”`, ["Rule", "Says", "When", "Against the label"], [["v6 fair retests", SAYS[r.action], v.when(r.at), judge(r.action, r.at)], ...r.simple.map(([name, x]) => [name, SAYS[x.action], v.when(x.at), judge(x.action, x.at)])], "v5cmp"), h("p", {}, study)) : null));
    draw();
  }
  const lossAt = (t) => c.label.start !== null && t >= c.label.start && t < c.label.end;
  function judge(action, t) { if (c.label.evidence === "none") return "No label"; if (c.label.start !== null && !c.label.restored && t >= c.label.end) return "Cannot say. The day of the return is not confirmed"; if (action === "clear" || action === "close") return lossAt(t) ? "Wrong. The loss was still there" : "Agrees. DC current was normal by then"; if (action === "hold") return lossAt(t) ? "Agrees. The loss was still there" : "Too careful. DC current was normal"; return "No answer"; }
  function truth() { const L = c.label; return L.evidence === "none" ? "your file has none, so nobody can say who was right." : L.start === null ? "nothing was labelled wrong on this inverter in this period." : L.restored ? `DC current was back to normal from ${v.day(L.restored)}, by three healthy days in a row. No repair record exists.` : "the day it came back is not confirmed."; }
  const node = page("", "", h("div", { class: "v5bench" }, h("div", { class: "weekbox" }, holder, h("p", { class: "quiet" }, `Orange: this ${noun}, up to what has been revealed. Blue dashes: neighbors. First line: when it seemed to clear. Numbered lines: locked retests.`), h("div", { class: "v5controls noprint" }, readout, slider)), side), rows); node.querySelector(".lede").replaceChildren(h1, text);
  paint(); requestAnimationFrame(() => chart.draw()); return node;
}
