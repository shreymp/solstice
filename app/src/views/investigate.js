// Step one: a real alert, paused at the moment it seems to have cleared.
import { announce, h, icon } from "../dom.js";
import { stackChart } from "../chart.js";
import { loadCase } from "../cases.js";
import { caseBar } from "../casebar.js";
import { siteFacts } from "../facts.js";
const fin = Number.isFinite, up = (v, step) => Math.ceil(v / step) * step;
const max = (...a) => Math.max(...a.flat().filter(fin));

export function panelsFor(c, compact) {
  // Axes come from readings up to the pause, or for a file from its rated power, so an axis cannot hint at what comes next.
  const seen = (a, top = 0) => Math.max(top, 1.1 * max(a.slice(0, c.k + 1)));
  const kw = seen(c.kw.map((v, i) => max(v ?? 0, c.peer_kw[i] ?? 0)), c.cap), top = kw <= 1.5 ? up(kw, 0.25) : kw <= 15 ? up(kw, 2) : up(kw, 10);
  // Labels sit where the lines are furthest apart before the pause, so their place gives nothing away.
  let at = 0; for (let i = 0; i <= Math.floor(c.k * .6); i++) if (Math.abs(c.peer_kw[i] - c.kw[i]) > Math.abs(c.peer_kw[at] - c.kw[at]) * 1.05) at = i;
  const lower = c.kw[at] <= c.peer_kw[at];
  const list = [
    { title: "Compared with its neighbors", unit: compact ? "%" : "percent. The dashed line means equal", max: 130, ticks: [0, 50, 100], grow: 1.15, ref: 100, series: [{ name: "This circuit", cls: "target", v: c.ratio.map((v) => (v === null ? NaN : v * 100)), text: (i) => c.pct(i) }] },
    { title: "Actual power", unit: compact ? "kW, scaled" : `kW, neighbors scaled to the same size${c.site === "md_canopy" ? " and tilt" : ""}`, max: top, ticks: [0, top / 2, top], grow: 1.25, series: [{ name: "Neighbors", cls: "peer", v: c.peer_kw, label: "Neighbors", at, under: !lower }, { name: "This circuit", cls: "target", v: c.kw, label: "This circuit", at, under: lower, text: (i) => `${c.own(i)} kW` }] },
  ];
  if (c.light?.beam) list.push({ title: "Direct sunlight", unit: compact ? "W/m²" : "W/m², measured by a separate instrument", max: up(seen(c.light.beam), 100), ticks: [0, up(seen(c.light.beam), 100)], grow: .7, series: [{ name: "Direct sunlight", cls: "sun", v: c.light.beam, area: true }] });
  else if (c.light?.amps) { const a = up(seen(c.light.amps), 20); list.push({ title: "Panel current", unit: compact ? "amps" : "amps. Direct sunlight was not measured at this site", max: a, ticks: [0, a], grow: .6, series: [{ name: "Panel current", cls: "ink", v: c.light.amps }] }); }
  else if (c.light?.poa) { const a = up(seen(c.light.poa, 1200), 200); list.push({ title: "Light on the panels", unit: "W/m², measured", max: a, ticks: [0, a], grow: .7, series: [{ name: "Light", cls: "sun", v: c.light.poa, area: true }] }); }
  return list;
}

export async function investigate(id) {
  const c = await loadCase(id), title = h("h1"), text = h("p", { class: "state" }), act = h("div", { class: "acts" }), narrow = innerWidth < 720;
  const ch = stackChart({ t: c.t, tick: c.step === 60 ? 300 : 900, time: (i, long) => c.at(i) + (long ? ` ${c.siteInfo.tzLabel}` : ""), panels: panelsFor(c, narrow), compact: narrow, onCursor: sync, label: `${c.name}. Relative output, actual power${c.light?.beam ? " and direct sunlight" : ""} on one time axis. The same readings are in the table below.` });
  const range = h("input", { type: "range", min: 0, step: 1, id: "scrub", class: "unseen", onfocus: () => ch.root.classList.add("held"), onblur: () => ch.root.classList.remove("held"), "aria-label": "Time", oninput: () => { stop(); ch.move(+range.value); sync(); } });
  const playBtn = h("button", { class: "btn icon-only", onclick: () => (timer ? stop() : play()) }), table = h("div", { class: "tablewrap", tabindex: 0, role: "region", "aria-label": "Readings" });
  const read = h("p", { class: "readout" });
  let timer = null, run = null;

  function sync() {
    c.cur = ch.cursor; range.max = c.shown; range.value = c.cur;
    const words = `${c.at(c.cur)}. ${c.pct(c.cur)} of neighbors. This circuit ${c.own(c.cur)} kW, neighbors ${c.peer(c.cur)} kW.`;
    range.setAttribute("aria-valuetext", words);
    read.replaceChildren(...[h("b", {}, c.at(c.cur)), h("span", {}, `${c.pct(c.cur)} of neighbors`), h("span", {}, `${c.own(c.cur)} kW here`), h("span", {}, `${c.peer(c.cur)} kW neighbors`), c.light?.beam ? h("span", {}, `${Math.round(c.light.beam[c.cur])} W/m² direct sun`) : null].filter(Boolean));
  }
  function stop() { clearInterval(timer); timer = null; playBtn.replaceChildren(icon("play"), h("span", { class: "visually-hidden" }, "Play")); }
  function play() {
    if (ch.cursor >= c.shown) ch.move(0);
    timer = setInterval(() => { if (!ch.root.isConnected || ch.cursor >= c.shown) return stop(); ch.move(ch.cursor + 1); sync(); }, 320);
    playBtn.replaceChildren(icon("pause"), h("span", { class: "visually-hidden" }, "Pause"));
  }
  const step = (n) => { stop(); ch.move(ch.cursor + n); sync(); announce(range.getAttribute("aria-valuetext")); };

  function paint() {
    title.textContent = c.revealed ? c.title : "Would you close this alert?";
    text.textContent = c.revealed ? c.after(c) : c.before(c);
    if (c.revealed || !narrow) act.replaceChildren(...(c.revealed ? [h("a", { class: "btn primary", href: `#/case/${c.id}/retest` }, "Find a fair time to retest", icon("next"))] : []));
    table.replaceChildren(h("table", {}, h("caption", {}, c.revealed ? "Every reading in this window." : "Readings up to the pause. Later readings stay hidden until you reveal them."),
      h("thead", {}, h("tr", {}, ["Time", "Compared with neighbors", "This circuit, kW", "Neighbors, kW", ...(c.light?.beam ? ["Direct sun, W/m²"] : c.light?.amps ? ["Panel current, A", "Panel voltage, V"] : [])].map((x) => h("th", { scope: "col" }, x)))),
      h("tbody", {}, c.t.slice(0, c.shown + 1).map((_, i) => h("tr", {}, h("th", { scope: "row" }, c.at(i)), h("td", {}, c.pct(i)), h("td", {}, c.own(i)), h("td", {}, c.peer(i)), c.light?.beam ? h("td", {}, String(Math.round(c.light.beam[i]))) : null, c.light?.amps ? [h("td", {}, String(c.light.amps[i] ?? "missing")), h("td", {}, String(c.light.volts?.[i] ?? "missing"))] : null)))));
    more.hidden = !c.revealed; more.replaceChildren(...(c.revealed ? [["What this does not tell us", c.unknown], ["How this case was picked", c.picked]].map(([a, b]) => h("div", {}, h("h2", {}, a), h("p", {}, b))) : [])); sync();
  }
  function reveal() {
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, done = () => { c.shown = c.end; c.revealed = true; ch.mark([{ i: c.k, text: "Paused here" }]); ch.show(c.end, c.end); paint(); announce(`${c.title} ${c.after(c)}`); act.firstChild?.focus({ preventScroll: true }); };
    ch.veil.replaceChildren(); if (narrow) act.replaceChildren(); if (calm) return done();
    let i = c.k; run = setInterval(() => { if (!ch.root.isConnected) { clearInterval(run); if (!c.revealed) c.shown = c.cur = c.k; return; } if (++i >= c.end) { clearInterval(run); return done(); } ch.show(i, i); c.shown = i; sync(); }, 2200 / (c.end - c.k));
  }
  function restart() { stop(); clearInterval(run); c.revealed = false; c.shown = c.k; ch.mark([]); arm(); ch.show(c.k, c.k); paint(); announce("Back at the pause. Later readings are hidden."); el.querySelector("#reveal").focus({ preventScroll: true }); }
  function arm() { const b = h("button", { class: "btn primary big", id: "reveal", onclick: reveal }, "Reveal what happened next"); narrow ? (act.replaceChildren(b), ch.veil.replaceChildren(h("p", {}, "Hidden"))) : ch.veil.replaceChildren(b); }

  const more = h("section", { class: "notes" });
  const el = h("article", { class: "case" }, caseBar(c, 0),
    h("div", { class: "first" },
      h("header", { class: "lede" }, title, h("div", {}, text, act)),
      h("div", { class: "stage" }, ch.root),
      h("div", { class: "controls" }, h("div", { class: "buttons" }, playBtn,
        h("button", { class: "btn icon-only", onclick: () => step(-1) }, icon("back"), h("span", { class: "visually-hidden" }, "Back one reading")),
        h("button", { class: "btn icon-only", onclick: () => step(1) }, icon("next"), h("span", { class: "visually-hidden" }, "Forward one reading")), range), read,
        h("button", { class: "btn", onclick: restart }, icon("restart"), "Restart"))),
    more,
    h("section", { class: "notes" }, h("div", {}, h("h2", {}, "The measurements"), siteFacts(c)), h("details", { class: "readings" }, h("summary", {}, "See the readings as a table"), table)));
  stop(); if (c.revealed) ch.mark([{ i: c.k, text: "Paused here" }]); else arm();
  ch.show(c.shown, c.cur); paint();
  return el;
}
