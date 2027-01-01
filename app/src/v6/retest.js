// Lock a retest, let time pass, then open the label. Until then nothing of this device or its neighbors after the cut is drawn, listed, exported or read by a rule.
import { announce, h, icon } from "../dom.js";
import { stackChart } from "../chart.js";
import { get } from "../cases.js";
import { cases, openCase, span } from "./data.js";
import { bar, exportButtons, LIMIT, table, us } from "./parts.js";
import { again, alertOf, alerts, commit, finish, limit, lock, mode, next, SAYS, simple, stateOf } from "./plan.js";
const VERDICT = { back: "Normal", low: "Low again", mixed: "Mixed", missing: "Readings missing. Not counted" };

export async function retest(key) {
  const list = await cases(), study = (await get("data/v6_1/summary.json")).retest_note, v = await openCase(key), { c, s, state: st } = v, noun = c.noun, page = (title, say, ...more) => h("div", { class: "case v5 v6" }, bar("retest", list, key), h("div", { class: "lede" }, h("h1", {}, title), h("p", { class: "state" }, say)), ...more);
  const back = h("div", { class: "page" }, h("a", { class: "btn primary", href: `#/v6/case/${key}` }, "Back to the scan"));
  if (!st.done) return page("Scan it first.", "The retest starts from what happened in the recording. Give your answer there, then come back.", back);
  const A = alertOf(v);
  if (!A) return page("Nothing to retest.", c.P ? "No alarm fired in this recording." : "This recording is too short for a retest, and it has only one neighbor to compare with.", back);
  if (A.clear === null) return page("It never seemed to clear.", `The loss was still showing when the recording ends, so there is no clearing to test. ${LIMIT}`, back);
  try { v.E.recover; } catch (e) { return page("The retest cannot start.", `${e.message}. The scan still works.`, back); }
  // The axis is always seven days after the clearing, even where the recording is shorter.
  const at = (k) => s.t[0] + k * s.step, now = at(A.clear), day = Math.round(86400 / s.step), ix = []; let a = Math.max(0, A.clear - day); while (a < A.clear && v.slot(a) >= s.step) a++; for (let k = a; k < A.clear + 7 * day; k++) if (v.slot(k) >= 21600 && v.slot(k) < 72000) ix.push(k);
  /** Why there are no more readings. An upload loads at most 14 days past the scan. */
  const ended = () => { const f = c.follow, t = v.when(at(s.t.length)); return !f ? `This recording ends ${t}.` : f.ends < f.wanted ? `The file itself ends ${t}. A file with later readings could finish the watch.` : `The part of the file that was loaded ends ${t}. Anything later in the file was not read. Scan later days to use it.`; };
  const h1 = h("h1"), text = h("p", { class: "state" }), side = h("section", { class: "commit" }), rows = h("div"), holder = h("div", { class: "v6chart" }), note = h("p", { role: "status" });
  const pos = (k) => Math.max(0, ix.findLastIndex((x) => x <= k)), end = () => pos(limit(v) - 1); let chart;
  function draw(r) {
    const last = end(), pick = (a) => ix.map((k, i) => (i <= last && Number.isFinite(a[k]) ? a[k] * 100 : NaN));
    chart = stackChart({ t: ix.map(at), tick: 86400, time: (i, long) => (long ? v.when(at(ix[i]) + s.step) : v.day(at(ix[i]))), label: `This ${noun} and its neighbors since the loss seemed to clear`, onCursor: () => read(),
      panels: [{ title: "Output", unit: "% of rated power", max: 110, ticks: [0, 50, 100], series: [{ name: `this ${noun}`, cls: "target", v: pick(s.y), text: (i) => (i <= last && s.y[ix[i]] !== null ? `${Math.round(100 * s.y[ix[i]])}%` : "") }, { name: "neighbors", cls: "peer", v: pick(s.ref) }] }] });
    holder.replaceChildren(chart.root); chart.veil.replaceChildren(h("p", {}, "Not reached yet")); chart.show(last, last); slider.max = last; slider.setAttribute("max", last);
    const wins = (r?.windows ?? []).map((w, j) => ({ i: pos(w.index - 6), text: String(j + 1) })), zero = pos(A.clear - 1); chart.mark([{ i: zero, text: wins[0] && wins[0].i - zero < ix.length * 0.05 ? "" : "Clear" }, ...wins]); chart.draw(); read();
  }
  const slider = h("input", { type: "range", min: 0, max: ix.length - 1, step: 1, "aria-label": "Time on the chart, up to what has been revealed", oninput: (e) => { chart.move(+e.target.value); read(); } }), readout = h("p", { class: "readout" });
  function read() { const k = ix[chart.cursor], one = (x) => (Number.isFinite(x) ? `${Math.round(100 * x)}%` : "no reading"), say = `This ${noun}: ${one(s.y[k])}. Neighbors: ${one(s.ref[k])}`; slider.value = chart.cursor; slider.setAttribute("aria-valuetext", `${v.when(at(k) + s.step)}. ${say}`); readout.replaceChildren(h("b", {}, v.when(at(k) + s.step)), h("span", {}, say)); }
  const focus = () => { const t = side.querySelector("h2"); t.setAttribute("tabindex", "-1"); t.focus(); announce(t.textContent); }, act = (f) => () => { f(v); note.replaceChildren(); paint(); focus(); };
  function scramble() { const cut = st.cut, q = commit(v, (x, k) => (k >= cut ? Math.random() : x)), same = JSON.stringify(stateOf(v, cut, q)) === JSON.stringify(stateOf(v)); note.replaceChildren(h("b", {}, same ? "Same answer." : "The answer changed. That is a fault, please report it."), ` We swapped every reading of this ${noun} and its neighbors after ${v.when(at(cut))} for a random number and ran the rule again up to that time.`); }
  const choose = () => { const all = alerts(v); return all.length < 2 ? null : h("div", { class: "field" }, h("label", { for: "v6alert" }, st.final ? "Test another alert" : "Alert to test"), h("select", { id: "v6alert", onchange: async (e) => { again(v, e.target.value); node.replaceWith(await retest(key)); document.getElementById("v6alert")?.focus?.(); } }, all.map((x) => h("option", { value: x.id, selected: x.id === A.id }, `${v.when(at(x.alert + 1))}, ${x.by}`))), h("small", {}, st.final ? "You have seen what came next, so another run is marked as a second look." : "The earliest alert is taken unless you pick another. Later alerts are not listed until this retest is finished.")); };
  function paint() {
    const p = st.plan, r = p ? stateOf(v) : null, done = r?.phase === "decided", seen = r ? r.log.filter((x) => x.kind === "retest") : [], T = r?.through, why = r?.reason?.replace(/^[^.]*\. /, "").replace(/([^.])$/, "$1."), later = mode(v) === "retrospective";
    h1.textContent = !p ? "Did it really clear?" : done ? `${SAYS[r.action]}.` : "The rule is locked.";
    text.textContent = !p ? `${A.by === "v6" ? "v6 raised an alarm" : "The ordinary alarm fired"} ${v.when(at(A.alert + 1))}. ${span(now - at(A.alert + 1))} later this ${noun} had kept up with its neighbors for 15 minutes. That can be a real return, or light in which the loss does not show.` : done ? us(why) : p.kind === "retest" ? "Part of the output went missing, so the rule waits for light that would show it. It has read nothing after this point, and neither have you." : `This ${noun} stopped completely, so there is no special light to wait for. The rule watches for another stop until strong light has been read on five days.`;
    const acts = [];
    if (!p) acts.push(h("h2", {}, "Choose before you look"), choose(), h("p", {}, `After a partial loss, the rule takes the first half hour each day in which every known form of it would show. Two normal retests on different days are needed. After a full stop it watches five days instead.`), h("p", { class: "later" }, study), h("button", { class: "btn primary", onclick: act(lock) }, icon("lock"), "Lock the retest"));
    else if (!done) { const x = seen.at(-1); acts.push(h("h2", {}, x?.t === T ? `Retest ${seen.length}: ${VERDICT[x.verdict]}` : T === now ? "Nothing has been revealed yet" : `Nothing new up to ${v.when(T)}`), h("p", {}, "Time moves to the next retest, a decision, or one day, whichever comes first."), h("button", { class: "btn primary", onclick: act(next) }, icon("next"), "Keep watching")); }
    else if (!st.final) acts.push(h("h2", {}, `${SAYS[r.action]}, ${v.when(r.at)}`), h("p", {}, r.kind === "cannot_judge" ? "Leave the alert open. A person decides what to do." : `${span(r.at - now)} after it seemed to clear. ${LIMIT}`), r.action === "incomplete" ? h("p", {}, ended()) : null, h("button", { class: "btn primary", onclick: act(finish) }, "Show the label and later readings"));
    else acts.push(h("h2", {}, `${SAYS[r.action]}, ${v.when(r.at)}`), h("p", {}, LIMIT), r.action === "incomplete" ? h("p", {}, ended()) : null, h("p", { class: "later" }, h("b", {}, "The label: "), truth()), choose(), h("a", { class: "btn", href: `#/v6/case/${key}` }, "Back to the scan"));
    if (later) acts.push(h("p", { class: "quiet" }, `You had already seen this ${noun} past this clearing. The record says so: this is a second look, not a first.`));
    if (p) acts.push(...exportButtons(v), h("button", { class: "btn noprint", onclick: act(again) }, icon("restart"), "Reset"));
    side.replaceChildren(...acts.filter(Boolean));
    const about = (id, t) => judge({ clear: "clear", hold: "hold" }[id], t), others = done ? simple(v) : [];
    rows.replaceChildren(h("div", { class: "notes" }, p?.kind === "retest" ? h("div", {}, h("h2", {}, "Retests so far"), r.windows.length ? h("ol", { class: "ledger" }, r.windows.map((w, j) => h("li", {}, h("time", {}, `${j + 1}. ${v.when(w.from)}`), h("span", {}, VERDICT[seen.find((x) => x.from === w.from)?.verdict] ?? "Not needed. The watch had ended")))) : h("p", {}, "None. A retest gets its time only when its half hour ends, because the rule waits for the neighbors to show enough light.")) : h("div", {}),
      h("div", {}, h("h2", {}, "Can it peek?"), h("p", {}, `No. The rule gets a copy of the readings that ends where this page ends. A reading that is missing stays missing. It is never replaced by a better one.`), p && !st.final ? h("button", { class: "btn noprint", onclick: scramble }, "Scramble the later readings") : null, note),
      done ? h("div", { class: "wide" }, h("h2", {}, "Against simple rules"), table(`What each says about this alert${st.final ? "" : ` by ${v.when(T)}`}. One alert proves nothing. The study is under “Does it work?”`, ["Rule", "Says", "When", ...(st.final ? ["Against the label"] : [])], [["v6 fair retests", SAYS[r.action], v.when(r.at), about(r.action, r.at)], ...others.map((x) => [x.name, SAYS[x.action], x.at === null ? "" : v.when(x.at), about(x.action, x.at)])].map((x) => (st.final ? x : x.slice(0, 3))), "v5cmp"), h("p", {}, study)) : null));
    draw(r);
  }
  const lossAt = (t) => c.label.start !== null && t > c.label.start && t <= c.label.end;
  function judge(action, t) { if (!action) return "No answer"; if (c.label.evidence === "none") return "No label"; if (c.label.start !== null && !c.label.restored && t > c.label.end) return "Cannot say. The day of the return is not confirmed"; if (action === "clear") return lossAt(t) ? "Wrong. The loss was still there" : "Agrees. DC current was normal by then"; return lossAt(t) ? "Agrees. The loss was still there" : "Too careful. DC current was normal"; }
  function truth() { const L = c.label; return L.evidence === "none" ? "your file has none, so nobody can say who was right." : L.start === null ? "nothing was labelled wrong on this inverter in this period." : L.restored ? `DC current was back to normal from ${v.day(L.restored)}, by three healthy days in a row. No repair record exists.` : "the day it came back is not confirmed."; }
  const node = page("", "", h("div", { class: "v5bench" }, h("div", { class: "weekbox" }, holder, h("p", { class: "quiet" }, `Orange: this ${noun}. Blue dashes: neighbors. Both stop where the reveal stops. First line: when it seemed to clear. Numbered lines: retests that have ended.`), h("div", { class: "v5controls noprint" }, readout, slider)), side), rows); node.querySelector(".lede").replaceChildren(h1, text);
  paint(); requestAnimationFrame(() => chart.draw()); return node;
}
