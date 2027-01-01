// One real Monday. Seven inverters, a few minutes, and a person who decides. Shows only what was known at 8:00 that morning.
import { announce, h, icon } from "../dom.js";
import { get } from "../cases.js";
import { count, loadV5, span } from "./data.js";
import { progress, REASONS } from "./engine.js";
import { adopted } from "./methods.js";
import { bar, save } from "./parts.js";
import { buildV5 } from "./record.js";

export const ORDERS = { rate: "Stops per bright hour", count: "Stops in 30 days", oldest: "Oldest first" };
/** Tickets in review order. Ties: oldest, then inverter number. Every order sees the same tickets. */
export const order = (rows, by) => [...rows].sort((p, q) => (by === "rate" ? q.rate - p.rate : by === "count" ? q.recent - p.recent : 0) || p.clear - q.clear || p.unit - q.unit);
/** Tickets whose latest alerts came within 15 minutes of each other, linked in a chain. */
export function together(rows) { const left = new Set(rows), out = []; for (const r of rows) { if (!left.has(r)) continue; const g = [r]; left.delete(r); for (let k = 0; k < g.length; k++) for (const x of [...left]) if (Math.abs(g[k].alert - x.alert) <= 900) { g.push(x); left.delete(x); } out.push(g); } return out; }
const my = { by: "rate", slots: 1, group: true, seen: false, picks: {} };

export async function rowsAt() {
  const Q = await get("data/v5/queue.json");
  const rows = await Promise.all(Q.tickets.map(async (t) => { const v = await loadV5(t.key), d = v.s.t.findIndex((x) => x >= Q.session), r = adopted(v.b), known = r.index <= d, past = v.c.past.filter((e) => e.doc <= v.c.now), n = (days) => past.filter((e) => e.doc > v.c.now - days * 86400).length; return { ...t, v, d, p: progress(v.s, v.F, d, v.b.rt("learned", 2).all), state: known ? r.action : "watching", r, recent: n(30), rate: (100 * n(90)) / Math.max(v.c.bright_hours_90d, 1) }; }));
  return { Q, rows };
}
export async function queue() {
  const { Q, rows } = await rowsAt(), list = h("div"), ready = rows.filter((r) => r.state === "close"), watching = rows.filter((r) => r.state === "watching"), held = rows.filter((r) => r.state === "hold");
  const seg = (name, opts, cur, set) => h("fieldset", { class: "seg v5seg" }, h("legend", { class: "visually-hidden" }, name), opts.map(([k, t]) => h("label", {}, h("input", { type: "radio", name, value: k, checked: k === cur(), onchange: () => { set(k); paint(); } }), h("span", {}, t))));
  const names = (g) => g.map((r) => r.unit).sort((p, q) => p - q).join(", ").replace(/, (\d+)$/, " and $1");
  const later = (r) => { const T = Q.session, n = r.v.c.stops_after.find((x) => x.t > T && x.t <= T + 7 * 86400); return n ? `Stopped again ${span(n.t - T)} after this session.` : "No stop in the next seven days."; };
  function ticket(r, k) {
    const pick = my.picks[r.unit], need = r.state === "close", over = need && k >= my.slots;
    const say = { close: "Ready for you to close", hold: "Stopped again: needs a person", watching: `Still watching, day ${Math.floor((Q.session - r.clear) / 86400) + 1} of 5` }[r.state];
    return h("li", { class: `ticket ${r.state}${over ? " over" : ""}` }, h("div", { class: "tid" }, h("b", {}, `Inverter ${r.unit}`), h("a", { href: `#/v5/case/${r.key}`, "aria-label": `Open the timeline for inverter ${r.unit}` }, "Open timeline")),
      h("div", { class: "tsay" }, h("b", {}, say), h("span", {}, `${span(r.p.hours * 3600)} since it cleared${r.p.stops ? "" : ", no new stop"}. ${span(r.p.creditedMin * 60)} normal in strong light. ${r.stops_in_ticket > 1 ? `${r.stops_in_ticket} stops already on this ticket.` : "One stop on this ticket."}`), my.seen ? h("span", { class: "later" }, later(r)) : null),
      h("div", { class: "thist" }, h("b", {}, count(r.recent, "stop")), h("span", {}, `in 30 days. ${r.rate.toFixed(1)} per 100 bright hours`)),
      h("div", { class: "tact" }, need ? ["Close", "Keep open"].map((x) => h("button", { class: "btn", "aria-pressed": String(pick === x), onclick: () => { my.picks[r.unit] = pick === x ? undefined : x; paint(); announce(`Inverter ${r.unit}: ${pick === x ? "undecided" : x}`); document.querySelector(`[data-t="${r.unit}${x}"]`)?.focus(); }, "data-t": `${r.unit}${x}` }, x)) : h("span", { class: "quiet" }, "No decision needed yet")));
  }
  function block(title, about, rs) {
    if (!rs.length) return null; const sorted = order(rs, my.by), groups = my.group ? together(sorted).filter((g) => g.length > 1) : [], inG = new Set(groups.flat()); let k = 0;
    const line = (r) => { const out = ticket(r, k); k++; return out; }, seq = []; const done = new Set();
    for (const r of sorted) { if (done.has(r)) continue; const g = inG.has(r) ? groups.find((x) => x.includes(r)) : [r]; g.forEach((x) => done.add(x)); seq.push(g.length > 1 ? h("li", { class: "tgroup" }, h("p", {}, h("b", {}, `Inverters ${names(g)} stopped within 15 minutes of each other. `), "Look for something they share before treating them one by one."), h("ol", {}, g.map(line))) : line(r)); }
    return h("section", { class: "band" }, h("h2", {}, title), h("p", { class: "quiet" }, about), h("ol", { class: "tickets" }, seq));
  }
  function paint() {
    list.replaceChildren(...[block("Ready for a person", ready.length > my.slots ? `You have time for ${my.slots}. The striped ones wait and stay open.` : "You have time for all of these.", ready), block("Stopped again", "The watch ended early. These need a look at the event log.", held), block("Still watching", "Nothing to do. The watch goes on.", watching)].filter(Boolean));
    reveal.textContent = my.seen ? "Hide what happened next" : "Show what happened next"; sum.textContent = `${count(Object.values(my.picks).filter(Boolean).length, "decision")} made in this session. Nothing is sent anywhere.`;
  }
  const reveal = h("button", { class: "btn", onclick: () => { my.seen = !my.seen; paint(); } }), sum = h("p", { class: "quiet", role: "status" });
  const out = h("button", { class: "btn", onclick: () => save("cloudprobe-v5-queue.json", { format: "cloudprobe-v5-queue-1", session: new Date(Q.session * 1000).toISOString(), order: ORDERS[my.by], slots: my.slots, tickets: order(rows, my.by).map((r) => ({ inverter: r.unit, state: r.state, human_decision: my.picks[r.unit] ?? null, record: buildV5(r.v, r.d) })) }) }, icon("down"), "Export the session");
  paint();
  return h("div", { class: "v5" }, bar("queue"), h("div", { class: "page v5page" }, h("div", { class: "lede" }, h("h1", {}, "Monday, 8:00 AM. Seven inverters open."), h("p", { class: "state" }, `August 22, 2022, at a real farm in Arbuckle, California. ${count(ready.length, "ticket")} can be decided now. This page knows only what was known that morning.`)),
    h("div", { class: "v5opts" }, h("div", {}, h("p", {}, h("b", {}, "Look first at")), seg("Review order", Object.entries(ORDERS), () => my.by, (k) => { my.by = k; })), h("div", {}, h("p", {}, h("b", {}, "Time for")), seg("Reviews you have time for", [1, 2, 3, 5].map((n) => [n, String(n)]), () => my.slots, (k) => { my.slots = k; })), h("label", { class: "v5check" }, h("input", { type: "checkbox", checked: my.group, onchange: (e) => { my.group = e.target.checked; paint(); } }), "Group stops that began together")),
    list, h("section", { class: "band" }, h("div", { class: "acts" }, reveal, out), sum, h("p", { class: "quiet" }, `${Q.picked} The order is a priority, not a probability. In the study, looking first at the inverters that stop most per bright hour found more of the closes that later failed than oldest first did, but only clearly when there was time for one case a week.`))));
}
export const resetQueue = () => Object.assign(my, { by: "rate", slots: 1, group: true, seen: false, picks: {} });
