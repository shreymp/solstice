// Scan one recording. The visitor goes first and sees only what has happened. Then the methods, the explanations and the label open.
import { announce, h, icon } from "../dom.js";
import { recording } from "./chart6.js";
import { cases, openCase, span } from "./data.js";
import { facts as read, weigh } from "./evidence.js";
import { bar, EVIDENCE, exportButtons, facts, LIMIT, TYPES, us } from "./parts.js";
import { clocks } from "./clocks.js";
import { alertOf, labelOf, limit, pending, restart } from "./plan.js";
import { showNow } from "./map.js";

export async function scan(key) {
  const list = await cases(), v = await openCase(key), me = list.find((c) => c.key === key), { c, s, view, state: st } = v, last = view.length - 1, noun = c.noun;
  if (last < 0) return h("div", { class: "case v5 v6" }, bar("scan", list, key), h("div", { class: "lede" }, h("h1", {}, "Nothing to show."), h("p", { class: "state" }, "These days hold no reading between 6:00 and 20:00. Pick other days.")), h("div", { class: "page" }, h("a", { class: "btn primary", href: "#/v6/file" }, "Back to the file")));
  // After the answer the page ends at the apparent clearing until the retest is finished.
  const cap = () => (st.done ? Math.max(0, view.findLastIndex((k) => k < limit(v))) : last);
  const h1 = h("h1"), text = h("p", { class: "state" }), side = h("section", { class: "commit" }), more = h("div"), readout = h("p", { class: "readout" });
  const slider = h("input", { type: "range", min: 0, max: last, step: 1, "aria-label": "Time in the recording", oninput: () => { halt(); go(+slider.value); } }), holder = h("div", { class: "v6chart" }), legend = h("p", { class: "quiet" });
  let timer = null, chart, slow = null, told = null;
  const halt = () => { clearInterval(timer); timer = null; playBtn.replaceChildren(icon("play"), "Play"); };
  const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches, leap = Math.max(1, Math.round(view.length / 24));
  const play = () => {
    if (timer) return halt(); if (st.cur >= cap()) return;
    if (calm()) return go(st.cur + leap);                    // reduced motion: one jump per press
    playBtn.replaceChildren(icon("pause"), "Pause"); const from = st.cur, t0 = performance.now(), rate = view.length / 24000;    // the whole recording takes 24 seconds
    timer = setInterval(() => { if (!holder.isConnected) return halt(); go(from + Math.floor((performance.now() - t0) * rate)); if (st.cur >= cap()) halt(); }, 50);
  };
  const playBtn = h("button", { class: "btn", onclick: play }, icon("play"), "Play"), step = h("button", { class: "btn", onclick: () => { halt(); go(st.cur + leap); } }, `Next ${span(leap * s.step)}`, icon("next")), again = h("button", { class: "btn", onclick: reset }, icon("restart"), "Reset");
  function reset() { halt(); restart(v); scan(key).then((n) => node.replaceWith(n)); }
  function go(i) { st.cur = Math.max(0, Math.min(cap(), i)); if (!st.done) st.far = Math.max(st.far, st.cur); paint(); }
  function answer(mark) { halt(); st.done = true; st.mark = mark; const a = clocks(v); st.cur = Math.min(cap(), pos(a.v6?.k ?? a.ordinary?.k ?? (mark === null ? view.at(-1) : view[mark]))); open(); paint(); side.querySelector("h2")?.focus(); announce(h1.textContent); }
  const pos = (k) => { const i = view.findIndex((x) => x >= k); return i < 0 ? last : i; };
  const hold = () => { st.cur = Math.min(st.cur, cap()); };      // a retest that starts over moves the end back, so the old place may be past it
  function open() { hold();
    const end = st.done ? Math.min(limit(v), v.to) : Infinity, pts = st.done ? v.seen(end - 1).points : null; chart = recording(v, view, { pts, end, onCursor: (i) => { halt(); st.cur = i; paint(); } }); holder.replaceChildren(chart.root); legend.textContent = `Top: output of this ${noun}, % of rated power.${st.done ? " Orange: measured. Blue dashes: expected. Dotted: normal range." : ""} Bottom: ${c.light_kind.replace(/^./, (x) => x.toLowerCase())}.`;
    slider.setAttribute("max", cap()); if (st.done) { chart.veil.replaceChildren(h("p", {}, "Hidden until the retest is finished")); chart.show(cap(), st.cur); chart.mark(marks()); told = clocks(v); verdict(); } else chart.veil.replaceChildren(h("p", {}, "Not reached yet"));
  }
  /** Marks that would sit on top of each other share one line. */
  function marks() {
    const a = clocks(v), end = view[cap()], m = [["You", a.you], ["v6", a.v6], ["Ordinary alarm", a.ordinary], ["Label", a.label]].filter(([, x]) => x && x.k <= end).map(([n, x]) => ({ i: pos(x.k), text: n })).sort((p, q) => p.i - q.i), out = [];
    for (const x of m) { const p = out.at(-1); if (p && x.i - p.i < view.length * 0.2) p.text += `, ${x.text[0] === "O" || x.text[0] === "L" ? x.text.toLowerCase() : x.text}`; else out.push(x); }
    return [...out, ...m.filter((x) => !out.includes(x)).map((x) => ({ i: x.i, text: "" }))];   // every clock keeps its own line
  }
  function paint() { hold();
    const k = view[st.cur]; if (!st.done) chart.show(st.cur, st.cur); else if (chart.cursor !== st.cur) chart.move(st.cur);
    slider.value = st.cur; slider.setAttribute("aria-valuetext", `${v.when(s.t[k] + s.step)}. ${s.y[k] === null ? "No reading" : `${Math.round(100 * s.y[k])}% of rated power`}`);
    readout.replaceChildren(h("b", {}, v.when(s.t[k] + s.step)), h("span", {}, s.y[k] === null ? "No reading" : `${Math.round(100 * s.y[k])}% of rated power`));
    if (!st.done) { h1.textContent = me?.clocks ? "Can you spot the defect before the alarm?" : "Would this loss be visible right now?"; text.textContent = `This is one ${noun}, as measured. Press Play and watch its output. If you think something breaks, say so at once. Some recordings are healthy.`; ask(); return; }
    h1.textContent = told.title; text.textContent = told.lead; clearTimeout(slow); slow = setTimeout(explain, timer ? 400 : 60); if (!more.kids?.length && !more.childNodes?.length) explain();
  }
  const wrong = h("button", { class: "btn primary", onclick: () => answer(st.cur) }, "Something is wrong now"), fine = h("button", { class: "btn", onclick: () => answer(null) }, "Nothing looks wrong"), hint = h("p", { class: "quiet", role: "status" }); let asked = false;
  function ask() {   // built once, so focus stays on the button while time moves
    if (!asked) side.replaceChildren(h("h2", {}, "You go first"), h("p", {}, "The rest of the recording is hidden. The methods have not been shown to you."), h("div", { class: "acts" }, wrong, fine), hint); asked = true;
    fine.disabled = st.far < last; const t = st.far < last ? "“Nothing looks wrong” opens when you reach the end." : "You have seen all of it. Choose one."; if (hint.textContent !== t) hint.textContent = t;
  }
  function verdict() {
    const a = told, k = limit(v);
    side.replaceChildren(...[h("h2", { tabindex: -1 }, "Who noticed, and when"), h("dl", { class: "v6clocks" }, a.rows.map(([n, when, note]) => h("div", {}, h("dt", {}, n), h("dd", {}, h("b", {}, when), note ? h("span", {}, note) : null)))),
      pending(v) && k < v.to ? h("p", { class: "later" }, `This page stops at ${v.when(s.t[0] + k * s.step)}, when the loss seemed to clear. The rest opens when the retest is finished.`) : null,
      alertOf(v) ? h("a", { class: "btn primary", href: `#/v6/retest/${c.key}` }, "Plan a retest") : h("a", { class: "btn primary", href: `#/v6/case/${list[(list.findIndex((x) => x.key === key) + 1) % list.length].key}` }, "Next recording"),
      ...exportButtons(v), h("p", { class: "quiet" }, LIMIT)].filter(Boolean));
  }
  function explain() {
    const k = view[st.cur], d = v.seen(k), f = read(s, k), L = labelOf(v), shut = pending(v), ranked = d.hypotheses.slice().sort((p, q) => q.score - p.score); if (!ranked.some((x) => x.id === "unknown")) ranked.push({ id: "unknown", name: "Unknown", score: null, why: "" });
    more.replaceChildren(h("div", { class: "notes" },
      h("section", { class: "wide" }, h("h2", {}, `What could explain it at ${v.when(s.t[k] + s.step)}`), h("p", {}, `Move the slider and this list is worked out again, from readings up to that point only. The rank is the detector's. The reasons compare the last ${f.minutes === 1 ? "minute" : `${f.minutes} minutes`}.`), basis(d),
        h("ol", { class: "v6why" }, ranked.map((x) => { const w = weigh(x.id, f), li = (t, a) => (a.length ? h("div", {}, h("dt", {}, t), h("dd", {}, a.join(" "))) : null); return h("li", {}, h("h3", {}, TYPES[x.id] ?? x.name), x.why ? h("p", {}, us(x.why)) : null, x.id === "unknown" ? h("p", {}, "Always possible. Power readings show that output fell. They do not show the part that failed.") : h("dl", {}, li("For", w.for), li("Against", w.against), li("Not measured", w.unmeasured))); }))),
      h("section", { class: "wide" }, h("h2", {}, "Would this loss show right now?"), showable(k)),
      h("section", { class: "wide" }, h("h2", {}, "Where this comes from"), facts([["Source", h("a", { href: c.url, target: "_blank", rel: "noreferrer" }, c.source)], ["License", c.licence], ["Place", `${c.site}, ${noun} ${c.unit}`], ["Readings", c.resolution], ["Method", c.method], ["Left out", c.exclusions], ["Label", L.title], ["Kind of evidence", shut && L.start === null ? null : EVIDENCE[L.evidence]], ["Start of the loss", L.start === null ? (shut ? "Nothing labelled up to here" : "None labelled") : `${c.tz ? v.day(L.start) : v.when(L.start)}. ${L.onset}`], ["About the label", L.note], ["What could be wrong", L.uncertainty], ["Wait and recovery", L.wait]]))));
  }
  /** How old the evidence is. A ranking made at night rests on the afternoon, so it says so. */
  function basis(d) {
    const e = d.evidence, say = (t) => v.when(t + s.step), out = []; if (e.last_usable === null) return h("p", { class: "later" }, "No reading so far could be judged.");
    if (e.age_s > 0) out.push(`Based on readings up to ${say(e.last_usable)}, ${span(e.age_s)} earlier.`); if (!d.stage.judged) out.push("The reading at this moment cannot be judged, so nothing here says how it is now.");
    if (e.longest_gap_s > 86400) out.push(`Those readings have a gap of ${span(e.longest_gap_s)} in them.`); if (e.missing_since !== null) out.push(`This ${noun} has sent no reading since ${v.when(e.missing_since)}.`); return out.length ? h("p", { class: "later" }, out.join(" ")) : null;
  }
  const showable = (k) => { try { return showNow(v, k); } catch (e) { return h("p", {}, `This part is not available. ${e.message}.`); } };
  const node = h("div", { class: "case v5 v6" }, bar("scan", list, key), h("div", { class: "lede" }, h1, text), h("div", { class: "v5bench" }, h("div", { class: "weekbox" }, holder, legend, h("div", { class: "v5controls noprint" }, playBtn, step, again, readout, slider)), side), more);
  open(); paint(); requestAnimationFrame(() => { chart.draw(); }); return node;
}
