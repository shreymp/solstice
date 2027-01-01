// The four-minute route. Every step sets its whole state, so going back always lands in the same place.
import { announce, h, icon } from "../dom.js";
import { loadCase, reset } from "../cases.js";
import { stackChart } from "../chart.js";
const fresh = async (id, more = {}) => { const c = await loadCase(id); Object.assign(c, { revealed: false, shown: c.k, cur: c.k, method: "si", pick: null, locked: {} }, more); return c; };
const shown = async (id) => { const c = await fresh(id); Object.assign(c, { revealed: true, shown: c.end, cur: c.end }); return c; };
const lock = (c) => { c.locked.si = new Date().toISOString(); };

export const STEPS = [
  { at: "0:00", sec: 25, name: "The alert that cleared", go: async () => "#/present/scene" },
  { at: "0:25", sec: 10, name: "A measured case, paused", go: async () => { await fresh("md-shadow"); return "#/case/md-shadow"; } },
  { at: "0:35", sec: 15, name: "What happened next", go: async () => { await fresh("md-shadow"); return "#/case/md-shadow"; }, then: () => document.getElementById("reveal")?.click() },
  { at: "0:50", sec: 30, name: "A cloud is a natural experiment", go: async () => { const c = await shown("md-shadow"); c.pick = c.s.t.findIndex((t) => t >= c.s.now + 3 * 86400 - 14400); return "#/case/md-shadow/retest"; } },
  { at: "1:20", sec: 15, name: "Is heat the answer?", go: async () => "#/heat" },
  { at: "1:35", sec: 25, name: "Choose the retest blind", go: async () => { await shown("md-shadow"); return "#/case/md-shadow/retest"; } },
  { at: "2:00", sec: 10, name: "Prove it cannot peek", go: async () => { await shown("md-shadow"); return "#/case/md-shadow/retest"; }, then: () => { [...document.querySelectorAll("#peek button")].at(0)?.click(); for (const ms of [0, 400, 900]) later(() => document.getElementById("peek")?.scrollIntoView({ block: "center", behavior: "instant" }), ms); /* the chart above settles its height after its first draw */ } },
  { at: "2:10", sec: 25, name: "Show the readings", go: async () => { lock(await shown("md-shadow")); return "#/case/md-shadow/retest"; } },
  { at: "2:35", sec: 30, name: "A site it had never seen", go: async () => "#/evidence" },
  { at: "3:05", sec: 25, name: "Georgia, where it was wrong", go: async () => { lock(await shown("ga-miss")); return "#/case/ga-miss/retest"; } },
  { at: "3:30", sec: 25, name: "Back to the operator", go: async () => { lock(await shown("md-shadow")); return "#/case/md-shadow/record"; } },
];
const waiting = []; function later(fn, ms) { waiting.push(setTimeout(fn, ms)); }
let on = -1, elapsed = 0, since = null, tick = null;
export const presenting = () => on >= 0;
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`, total = () => elapsed + (since ? (Date.now() - since) / 1000 : 0);

let hop = 0;
async function goto(i) {
  waiting.splice(0).forEach(clearTimeout); const mine = ++hop; if (i > 0 && !since && !elapsed) since = Date.now();   // the clock starts with the first Next
  on = Math.max(0, Math.min(STEPS.length - 1, i)); const st = STEPS[on], to = await st.go(); if (mine !== hop) return;
  if (location.hash === to) dispatchEvent(new HashChangeEvent("hashchange")); else location.hash = to;
  renderBar(); announce(`Step ${on + 1} of ${STEPS.length}. ${st.name}.`);
  if (st.then) later(st.then, 700);
}
function toggle() { if (since) { elapsed = total(); since = null; } else since = Date.now(); renderBar(); }
function stop() { hop++; waiting.splice(0).forEach(clearTimeout); on = -1; elapsed = 0; since = null; clearInterval(tick); tick = null; reset(); renderBar(); location.hash = "#/"; }

export function renderBar() {
  const el = document.getElementById("presenter"); document.body.classList.toggle("presenting", on >= 0);
  if (on < 0) { el.replaceChildren(); return; }
  const st = STEPS[on], time = h("span", { class: "clock" }), paint = () => { time.textContent = `${clock(total())} / planned ${st.at}`; }; paint();
  clearInterval(tick); tick = setInterval(paint, 500);
  const keep = document.activeElement?.dataset?.k, b = (k, ic, text, fn, dis) => h("button", { class: `btn${k === "next" ? " primary" : ""}`, "data-k": k, "aria-disabled": dis ? "true" : null, onclick: () => !dis && fn() }, icon(ic), h("span", {}, text));
  el.replaceChildren(h("section", { class: "deck", "aria-label": "Presentation controls" }, h("p", {}, h("b", {}, `${on + 1} of ${STEPS.length}`), ` ${st.name}`), time,
    h("div", { class: "row" }, b("back", "back", "Back", () => goto(on - 1), on === 0), b("next", "next", "Next", () => goto(on + 1), on === STEPS.length - 1), b("pause", since ? "pause" : "play", since ? "Pause clock" : "Start clock", toggle), b("reset", "restart", "Reset", () => { reset(); elapsed = 0; since = null; goto(0); }), b("exit", "cross", "Exit", stop))));
  if (keep) el.querySelector(`[data-k=${keep}]`)?.focus();
}
addEventListener("keydown", (e) => {
  if (on < 0 || e.altKey || e.ctrlKey || e.metaKey) return;
  const field = /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName);
  if (e.key === "PageDown" || (e.key === "ArrowRight" && !field)) { e.preventDefault(); goto(on + 1); }
  if (e.key === "PageUp" || (e.key === "ArrowLeft" && !field)) { e.preventDefault(); goto(on - 1); }
});

export async function present(part) {
  if (on < 0 || part !== "scene") { on = 0; if (part !== "scene") { history.replaceState(null, "", "#/present/scene"); reset(); elapsed = 0; since = null; } }
  if (on > 0 && part === "scene") { waiting.splice(0).forEach(clearTimeout); hop++; on = 0; renderBar(); }   // the browser's own Back button
  // Made-up numbers on the real chart, so the audience learns to read the cursor before any measurement appears.
  const t = Array.from({ length: 31 }, (_, i) => i * 60), dip = (i) => (i < 14 ? 1 : i < 20 ? 1 - (i - 14) / 9 : .38), peer = t.map((_, i) => 10 * dip(i)), own = peer.map((v) => Math.min(5.5, v * .97)), ratio = own.map((v, i) => (100 * v) / peer[i]);
  const at = (i) => `2:${String(i).padStart(2, "0")} PM`, stops = [0, 17, 30];
  const ch = stackChart({ t, tick: 300, time: at, compact: innerWidth < 720, label: "Illustration with made-up numbers. One circuit against its neighbors for 30 minutes.", panels: [
    { title: "Compared with its neighbors", unit: "percent", max: 130, ticks: [0, 50, 100], ref: 100, series: [{ cls: "target", v: ratio, points: false, text: (i) => `${Math.round(ratio[i])}%` }] },
    { title: "Actual power", unit: "kW", max: 12, ticks: [0, 6, 12], series: [{ cls: "peer", v: peer, label: "Neighbors", at: 5, points: false }, { cls: "target", v: own, label: "This circuit", at: 5, under: true, points: false }] }] });
  const beats = h("ol", { class: "beats" }, [["2:00 PM. An alert.", "One circuit makes about half of what its neighbors make."], ["2:17 PM. A cloud.", "The neighbors drop. This circuit barely does."], ["2:30 PM. It matches.", "An alert rule that watches only the ratio closes the case."]].map(([a, b]) => h("li", {}, h("b", {}, a), h("span", {}, b))));
  const mark = (i) => [...beats.children].forEach((li, k) => li.classList.toggle("on", i >= stops[k]));
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches; ch.show(30, calm ? 30 : 0); mark(calm ? 30 : 0);
  if (!calm) { let i = 0, hold = 8; const run = setInterval(() => { if (!ch.root.isConnected) { if (i) clearInterval(run); return; } if (stops.includes(i) && hold-- > 0) return; hold = 8; if (i >= 30) return clearInterval(run); ch.move(++i); mark(i); }, 220); }
  return h("div", { class: "page scene" }, h("h1", {}, "An alert clears by itself. Would you close it?"), h("div", { class: "stage" }, ch.root), beats,
    h("p", {}, "Large solar farms made 296,000 GWh of U.S. electricity in 2025, 34% more than the year before. Someone has to decide which alerts at those farms are really over."),
    h("p", { class: "quiet" }, "The chart is an illustration with made-up numbers. Everything after this screen uses recorded measurements. Generation figures: U.S. Energy Information Administration, March 2026."));
}
