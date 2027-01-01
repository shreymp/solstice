// The recovery timeline. Daylight only, nights folded away. Nothing to the right of the cursor is drawn: it has not happened yet.
import { h, s as S } from "../dom.js";
const ok = Number.isFinite;

export function timeline(v, { onPick }) {
  const { s, F, view } = v, root = h("div", { class: "week v5time", role: "group", "aria-label": "Output since the alert. Use the slider below to move through time." }), days = [...new Set(view.map((i) => s.day[i]))]; let xs, now = null;
  const by = days.map((d) => view.filter((i) => s.day[i] === d)), rt = v.b.rt("learned", 2).all, top = Math.max(0.4, ...view.map((i) => Math.max(ok(s.m[i]) ? s.m[i] : 0, ok(s.y[i]) ? s.y[i] : 0))) * 1.05;
  function paint() {
    if (now === null || !root.isConnected) return;
    const W = Math.max(300, root.clientWidth), slim = W < 700, L = slim ? 12 : 190, R = 14, T = 40, P = slim ? 130 : 170, gap = slim ? 3 : 7, row = slim ? 40 : 32, y0 = T + P + (slim ? 20 : 26), H = y0 + 3 * row + 8, w = (W - L - R - gap * (days.length - 1)) / days.length;
    xs = new Map(); by.forEach((ix, k) => ix.forEach((i, j) => xs.set(i, L + k * (w + gap) + (w * (j + 0.5)) / ix.length)));
    const Y = (q) => T + P - (P * Math.min(top, Math.max(0, q))) / top, g = S("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}`, "aria-hidden": "true", focusable: "false" }), past = view.filter((i) => i < now), xc = past.length ? xs.get(past.at(-1)) : L;
    days.forEach((d, k) => { const a = L + k * (w + gap), t = s.t[by[k][0]], full = v.day(t), short = full.split(" ")[1]; g.append(S("rect", { class: "daybg", x: a, y: T, width: w, height: H - T - 4 }), S("text", { class: "tick", x: a, y: 16 }, w >= 46 || !k ? full : k === 1 ? "" : short)); });
    const line = (a) => { let d = "", pen = false, day; for (const i of past) { if (!ok(a[i])) { pen = false; continue; } if (s.day[i] !== day) pen = false; day = s.day[i]; d += `${pen ? "L" : "M"}${xs.get(i).toFixed(1)},${Y(a[i]).toFixed(1)}`; pen = true; } return d; };
    g.append(S("path", { class: "trace peer solid", d: line(s.m) }), S("path", { class: "trace target", d: line(s.y) }));
    const name = (t, y, cls = "rowname") => g.append(S("text", { class: cls, x: slim ? L + 4 : 0, y }, t));
    if (slim) { g.append(S("text", { class: "hiddennote plain", x: L + 4, y: T + 14 }, `Orange: this ${v.noun}. Blue: neighbors`)); } else { name("Output", T + 14, "ptitle"); g.append(S("circle", { class: "key target", cx: 5, cy: T + 34, r: 4 }), S("text", { class: "rowname", x: 15, y: T + 38 }, `This ${v.noun}`), S("circle", { class: "key peer", cx: 5, cy: T + 54, r: 4 }), S("text", { class: "rowname", x: 15, y: T + 58 }, "Neighbors")); }
    // the hidden future
    days.forEach((d, k) => { const a = L + k * (w + gap), from = Math.max(a, xc + 1); if (from < a + w) g.append(S("rect", { class: "ahead", x: from, y: T, width: a + w - from, height: H - T - 4 })); });
    const lane = (k, title, draw) => { const y = y0 + k * row; name(title, y + (slim ? 10 : 15)); draw(y + (slim ? 24 : 11)); };
    lane(0, "Full stops", (y) => { for (const i of past) if (F.stop[i]) { const x = xs.get(i); g.append(S("path", { class: "stopmark", d: `M${x - 6},${y - 6}l12,12M${x + 6},${y - 6}l-12,12` })); } for (const t of v.c.hidden_stops ?? []) { const i = past.findLast((k) => s.t[k] < t); if (i !== undefined && s.t[past.at(-1)] + s.step >= t && s.t[i] + s.step >= t) g.append(S("rect", { class: "hiddenstop", x: xs.get(i) - 5, y: y - 5, width: 10, height: 10 })); } });
    lane(1, F.stop.slice(F.f0, F.c0).some(Boolean) ? "As bright as when it stopped" : "As bright as in the alert", (y) => { let a = null, b = null; const put = () => { if (a !== null) g.append(S("rect", { class: "can", x: xs.get(a), y: y - 4, width: Math.max(1.5, xs.get(b) - xs.get(a)), height: 8 })); a = null; }; for (const i of past) { if (F.demanding[i]) { if (a !== null && (s.day[a] !== s.day[i] || i !== b + 1)) put(); a ??= i; b = i; } else put(); } put(); });
    lane(2, "Fair retests", (y) => { for (const r of rt) if (r.end < now) { const x = (xs.get(r.from) + xs.get(r.end)) / 2; if (x) g.append(S("circle", { class: `test ${r.verdict}`, cx: x, cy: y, r: 7 }), r.verdict === "back" ? S("path", { class: "tick2", d: `M${x - 3},${y}l2.4,2.6l4,-5` }) : r.verdict === "low" ? S("path", { class: "tick2 inv", d: `M${x - 3},${y - 3}l6,6M${x + 3},${y - 3}l-6,6` }) : null); } });
    const clear = xs.get(view.find((i) => i >= F.c0)); if (clear) g.append(S("line", { class: "mark", x1: clear, x2: clear, y1: T, y2: T + P + 18 }), S("text", { class: "marklabel", x: clear + 5, y: T + P + 15 }, slim ? "Cleared" : "Alert seemed to clear"));
    g.append(S("line", { class: "meridian", x1: xc, x2: xc, y1: T - 8, y2: H - 4 }), S("path", { class: "handle", d: `M${xc - 9},${T - 19}h18v7l-9,9l-9,-9z` }));
    const last = past.at(-1); if (last !== undefined && ok(s.y[last])) g.append(S("circle", { class: "dot target", cx: xc, cy: Y(s.y[last]), r: 5 }));
    root.style.height = `${H}px`; root.replaceChildren(g);
  }
  const pick = (e) => { const x = e.clientX - root.getBoundingClientRect().left; let best = null, d = 1e9; for (const [i, q] of xs) if (Math.abs(q - x) < d) { d = Math.abs(q - x); best = i; } onPick(best + 1); }; let drag = false;
  root.addEventListener("pointerdown", (e) => { drag = true; root.setPointerCapture?.(e.pointerId); pick(e); }); root.addEventListener("pointermove", (e) => drag && pick(e)); for (const k of ["pointerup", "pointercancel"]) root.addEventListener(k, () => { drag = false; });
  if (globalThis.ResizeObserver) new ResizeObserver(paint).observe(root);
  return { root, draw: (d) => { now = d; paint(); } };
}
