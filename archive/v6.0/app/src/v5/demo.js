// One alert, watched forward in time. The visitor decides first. Then the watch runs, and the future appears only as it is reached.
import { announce, h, icon } from "../dom.js";
import { choose } from "../lib/decide.js";
import { count, DEMO, loadV5, span } from "./data.js";
import { progress, REASONS } from "./engine.js";
import { adopted } from "./methods.js";
import { buildV5, METHODS } from "./record.js";
import { bar, questions, save } from "./parts.js";
import { timeline } from "./timeline.js";

const STORY = {
  march: { end: "It stopped again 45 minutes later.", mid: "That settles it for now: the ticket stays open. Play on to see what the retests say.", tell: "Both fair retests over the next two days passed. Version 4 would have closed this alert on March 23, with a second stop already on record. A good test does not cancel a stop." },
  may: { end: "Two good tests. Then it stopped.", mid: "Two fair retests had passed three days earlier. Time caught what the tests could not.", tell: "The five-day watch was still open when the inverter stopped on day six, with little to spare. Look at May 19 too. The inverter was down that day, but so were most of its neighbors. They are the yardstick, so no stop was counted." },
  miss: { end: "v5 said ready. It was wrong.", tell: "Five days without a full stop, and then another less than two days later. The only hints were brief dips on the first afternoon, too short to count, and a history of three stops in the month before. We picked this case by rule: it is the first one in the study that v5 got wrong." },
  shadow: { end: "The sun came back. So did the loss.", mid: "The first fair retest had direct sun, and the circuit was low again. The learned range helped find that time.", tell: "Here time is the wrong test. A building shades this circuit, and nothing ever stops, so a five-day watch would close it. A fair retest needs direct sun, and that is where the learned range earns its place." },
};

export async function demo(key = "march") {
  const v = await loadV5(key), { c, b, s, F, state: st, view } = v, story = STORY[key], rec = adopted(b, { trace: true }), rt = b.rt("learned", 2).all, queue = key.startsWith("queue-"), noun = v.noun;
  const others = METHODS.map(([name, m, o]) => ({ name, m, r: b.run(m, o) })), last = view.at(-1) + 1, nextStop = (t) => c.stops_after.find((x) => x.t > t && x.t <= t + 7 * 86400);
  if (queue && !st.answer) { st.answer = "queue"; const q = c.session ?? Date.UTC(2022, 7, 22, 15) / 1000; st.cur = Math.min(last, s.t.findIndex((t) => t >= q)); }
  const h1 = h("h1"), text = h("p", { class: "state" }), qs = h("div"), commit = h("section", { class: "commit", "aria-live": "polite" }), led = h("ol", { class: "ledger" }), cmp = h("div"), slider = h("input", { type: "range", min: 0, max: view.length - 1, step: 1, class: "unseen", "aria-label": "Time since the alert", onfocus: () => chart.root.classList.add("held"), onblur: () => chart.root.classList.remove("held") }), read = h("p", { class: "readout" }), box = h("div", { class: "weekbox" });
  const chart = timeline(v, { onPick: (d) => st.answer && go(d) }); let timer = null;
  const events = [...new Set([F.doc, ...F.stop.flatMap((x, i) => (x && i >= F.c0 ? [i + 1] : [])), ...rt.map((r) => r.end + 1), ...others.map((o) => o.r.index), rec.index, last])].filter((d) => d > F.c0 && d <= last).sort((p, q) => p - q);
  const go = (d) => { st.cur = Math.max(F.c0, Math.min(last, d)); if (st.cur === last) st.played = true; paint(); };
  slider.addEventListener("input", () => { halt(); go(view[+slider.value] + 1); });
  const halt = () => { clearInterval(timer); timer = null; playBtn.replaceChildren(icon("play"), "Play"); };
  const play = () => {
    if (timer) return halt(); if (st.cur >= last) st.cur = F.c0;
    const goal = st.cur < rec.index ? Math.min(rec.index, last) : last;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return go(goal);
    playBtn.replaceChildren(icon("pause"), "Pause"); const steps = view.filter((i) => i >= st.cur && i < goal), t0 = performance.now(), lasts = Math.min(5000, 700 + steps.length * 8);
    timer = setInterval(() => { const k = Math.floor((steps.length * (performance.now() - t0)) / lasts); if (!chart.root.isConnected) return halt(); if (k >= steps.length) { halt(); go(goal); say(); } else go(steps[k] + 1); }, 40);
  };
  const say = () => announce(`${v.when(s.t[0] + st.cur * s.step)}. ${commit.querySelector("h2")?.textContent ?? ""}`);
  const playBtn = h("button", { class: "btn", onclick: play }, icon("play"), "Play"), nextBtn = h("button", { class: "btn", onclick: () => { halt(); go(events.find((d) => d > st.cur) ?? last); say(); } }, "Next event", icon("next")), again = h("button", { class: "btn", onclick: () => { halt(); Object.assign(st, { answer: queue ? "queue" : null, cur: F.c0, decision: null, played: false, scrambles: 0 }); note.replaceChildren(); paint(); h1.focus?.(); } }, icon("restart"), "Restart"), controls = h("div", { class: "v5controls" }, playBtn, nextBtn, again, read, slider);
  const answer = (a) => { st.answer = a; paint(); play(); };
  const note = h("p", { role: "status" }), scr = h("button", { class: "btn", onclick: scramble }, "Scramble this " + noun + "’s later readings");
  function scramble() {
    const base = b.series("learned"), y = base.y.map((q, i) => (s.t[i] >= c.now ? Math.random() * 1.1 : q)), x = { ...base, y, good: base.good0.map((g, i) => g && Number.isFinite(y[i])) }, mine = b.planOf("learned").windows, now = choose(x, "si").windows, same = mine.length === now.length && mine.every((e, i) => e === now[i]); st.scrambles++;
    note.replaceChildren(h("b", {}, same ? "Same times." : "The times moved. That is a fault, please report it."), ` We replaced ${y.filter((_, i) => s.t[i] >= c.now).length.toLocaleString("en-US")} later readings with random numbers and ran the real selector again. It chose ${count(now.length, "retest")}${same ? ", all at the same minutes" : ""}. Scrambled ${count(st.scrambles, "time")}.`);
  }
  const back = view.filter((i) => i < F.c0).findLast((i) => F.low[i]) ?? F.f0;
  function paint() {
    const d = st.cur, T = s.t[0] + d * s.step, p = progress(s, F, d, rt), done = rec.index <= d, seenAll = d >= last || (story && c.stops_after.length && done && T >= (nextStop(rec.t) ?? { t: 0 }).t && rec.action === "close") || (done && rec.action === "hold");
    chart.draw(d); slider.value = Math.max(0, view.findLastIndex((i) => i < d)); slider.setAttribute("aria-valuetext", `${v.when(T)}. This ${noun}: ${v.level(d - 1)}`);
    read.replaceChildren(h("b", {}, v.when(T)), h("span", {}, `${span(T - c.now)} since it seemed to clear`)); if (d === F.c0) read.lastChild.textContent = "the moment it seemed to clear";
    for (const x of [playBtn, nextBtn, slider]) x.disabled = !st.answer;
    h1.textContent = !st.answer ? "Would you close this alert?" : queue ? `Inverter ${c.unit}, week of August 22` : seenAll && story ? story.end : "Nobody knows yet. Keep watching.";
    const was = v.kind === "stop" ? `At ${v.clock(s.t[back])} this ${noun} made nothing while its neighbors ran.` : `During the alert this ${noun} made ${v.level(back === F.f0 ? F.f0 + 1 : back)}.`;
    text.textContent = !st.answer || (queue && d <= F.c0) ? `${was} By ${v.clock(c.now)} on ${v.day(c.now)} it had kept up with them for half an hour. The alert has cleared itself.` : seenAll && story ? (d < last && story.mid && rec.action === "hold" ? story.mid : story.tell) : done ? REASONS[rec.code][1] : v.kind === "stop" ? "The original loss was a full stop. It can return at any time, so the watch runs for five days." : "The original loss was partial. It can hide in weak light, so the watch waits for two fair retests.";
    qs.replaceChildren(questions(v, p, d));
    const items = rec.ledger.filter((x) => x.t <= T).concat((c.hidden_stops ?? []).filter((t) => t <= T).slice(0, 3).map((t) => ({ t, kind: "hidden" }))).concat(d > rec.index ? F.stop.flatMap((q, i) => (q && i + 1 > rec.index && i < d ? [{ t: s.t[0] + (i + 1) * s.step, kind: "stop" }] : [])) : []).sort((x, y) => x.t - y.t);
    const words = { clear: "The alert seemed to clear", return: "Normal output in strong light for 30 minutes: a clear return", stop: "Full stop confirmed: three readings near zero while neighbors ran", hidden: "Down, but most neighbors were down too. Not counted: the yardstick had failed", close: "Recommendation: ready for a person to close", hold: `Recommendation: keep open. ${REASONS[rec.code][0]}`, wait: "Seven days passed without enough evidence" };
    led.replaceChildren(...items.slice(0, 14).map((x) => h("li", { class: x.kind }, h("time", {}, v.when(x.t)), h("span", {}, x.kind === "retest" ? `Fair retest: ${{ back: "normal", low: "low again", mixed: "mixed", missing: "reading missing" }[x.verdict]}` : words[x.kind] ?? x.kind))), items.length > 14 ? h("li", {}, h("span", {}, `and ${items.length - 14} more stops`)) : "");
    cmp.replaceChildren(table());
    decision(p, done, seenAll);
  }
  function table() {
    const d = st.cur, T = s.t[0] + d * s.step, fate = (r) => { if (r.action !== "close" || r.index > d) return ""; if (v.kind === "partial") return d >= last ? "Wrong. The shadow was still there" : ""; if (c.stops_after.some((x) => x.t <= r.t)) return "Wrong. It had already stopped again"; const n = nextStop(r.t); return n && n.t <= T ? `Wrong. It stopped ${span(n.t - r.t)} later` : ""; };
    return h("div", { class: "tablewrap free", tabindex: 0, role: "region", "aria-label": "What each method says so far" }, h("table", { class: "text v5cmp" }, h("caption", {}, `What each method would have said by ${v.when(T)}`), h("thead", {}, h("tr", {}, ["Method", "Says", "Then"].map((x) => h("th", { scope: "col" }, x)))), h("tbody", {}, others.map(({ name, m, r }) => { const mine = m === (v.kind === "stop" ? "W5" : "learned") && !(name.includes("v4")); return h("tr", { class: mine ? "mine" : null }, h("th", { scope: "row" }, name, mine ? h("small", {}, "v5 uses this one here") : null), h("td", {}, r.index <= d ? `${{ close: "Close", hold: "Keep open", wait: "Undecided" }[r.action]}, ${v.when(r.t)}` : "Still watching"), h("td", {}, fate(r))); }))));
  }
  function decision(p, done, seenAll) {
    const put = (...k) => commit.replaceChildren(...k.flat().filter(Boolean));
    if (!st.answer) return put(h("h2", {}, "Your call first"), h("p", {}, "You have only what is on the chart. Everything later is hidden, from you and from the method."), h("div", { class: "acts" }, h("button", { class: "btn primary", onclick: () => answer("close") }, "Close it"), h("button", { class: "btn", onclick: () => answer("open") }, "Keep it open")));
    const mine = st.answer === "queue" ? null : h("p", { class: "quiet" }, st.answer === "close" ? "You closed it." : "You kept it open.", seenAll && story ? (st.answer === "close" ? " The loss came back." : " That was right, though nobody could prove it then.") : "");
    if (!done) return put(h("h2", {}, "Still watching"), h("p", {}, v.kind === "stop" ? `${span(p.hours * 3600)} without another stop. Five days are needed.` : `${p.passed ? `${count(p.passed, "fair retest")} passed.` : "No fair retest yet."} Two good ones on different days are needed.`), mine);
    const next = rec.action === "close" ? "Read the history below, then close it or keep it open." : rec.code === "stopped" ? "Open the inverter’s event log around the times in the ledger. Look for a fault code before anyone resets it." : v.kind === "partial" ? "Look for shade at this hour first. Then check the strings." : "Decide whether to visit or to keep watching.";
    put(h("h2", {}, REASONS[rec.code][0]), h("p", {}, next), h("p", { class: "quiet" }, `Recommended ${v.when(rec.t)}, ${span(rec.t - c.now)} after it seemed to clear.`), mine, st.decision ? h("p", { class: "later" }, h("b", {}, `Saved: ${st.decision.choice}.`), st.decision.reason ? ` ${st.decision.reason}` : "") : form(), h("button", { class: "btn", onclick: () => save(`cloudprobe-v5-${key}.json`, buildV5(v, st.cur, st.decision)) }, icon("down"), "Export the record"), h("p", { class: "quiet" }, "Experimental. v5 never closes a ticket by itself."));
  }
  function form() {
    const against = (x) => (rec.action === "close") !== (x === "Close the ticket"), why = h("input", { id: "v5why", type: "text", maxlength: 200, autocomplete: "off" }), need = h("p", { class: "problem", role: "alert" }), pick = h("fieldset", { class: "choices" }, h("legend", {}, "You decide"), ["Keep it open", "Close the ticket"].map((x) => h("label", {}, h("input", { type: "radio", name: "v5pick", value: x }), x)));
    return h("form", { class: "v5form", onsubmit: (e) => { e.preventDefault(); const x = pick.querySelector("input:checked")?.value; if (!x) return void (need.textContent = "Choose one."); if (against(x) && !why.value.trim()) { need.textContent = "This goes against the recommendation. Say why, for the record."; return why.focus(); } st.decision = { choice: x, reason: why.value.trim() || null, against_recommendation: against(x), recorded_at: new Date().toISOString() }; paint(); announce(`Saved: ${x}`); } }, pick, h("label", { for: "v5why" }, "Reason"), why, need, h("button", { class: "btn primary", type: "submit" }, "Save my decision"));
  }
  box.append(chart.root, controls); requestAnimationFrame(paint);
  const node = h("div", { class: "case v5" }, bar(queue ? "queue" : "watch", key), h("div", { class: "lede" }, h1, text), h("div", { class: "v5bench" }, box, commit, h("section", { class: "v5qs" }, qs)),
    h("div", { class: "notes" }, h("div", {}, h("h2", {}, "What the watch recorded"), led), h("div", {}, h("h2", {}, "Can it peek?"), h("p", {}, `No. Fair retests are picked from the sun and the neighbors, before this ${noun} is read. Try to break that:`), scr, note), h("div", { class: "wide" }, h("h2", {}, "Side by side"), cmp)));
  paint(); return node;
}
