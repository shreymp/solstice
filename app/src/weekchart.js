// Seven days after the alert, nights folded away. Strips show when each explanation could be told from a recovery.
import { starts } from "./lib/decide.js";
import { h, s as S } from "./dom.js";
import { EXPLANATIONS } from "./lib/policy.js";
const ok = Number.isFinite;

export function weekChart(c, { onPick }) {
  const s = c.s, root = h("div", { class: "week", role: "group", "aria-label": "The week after the alert. Use the slider below to move through it." });
  const visible = s.t.map((_, i) => i).filter((i) => s.el[i] > 0 && s.t[i] >= Math.max(s.from, s.now - 86400) && s.t[i] < s.now + 7 * 86400), days = [...new Set(visible.map((i) => s.day[i]))];
  const M = { l: 14, r: 14, t: 36 }; let last = null, W = 0, xs = null;

  function draw(p, cur, r) { last = [p, cur, r]; if (root.isConnected) paint(); }
  function paint() {
    const [p, cur, r] = last; W = Math.max(280, root.clientWidth); const narrow = W < 640; M.l = narrow ? 14 : 222; const gap = narrow ? 4 : 8;
    const seen = r?.reads.length ? (c.later ? s.t.length - 1 : r.reads.at(-1).end) : -1, rows = p.method === "si" ? 5 : 1, rowH = narrow ? 31 : 27, pinH = 26, P1 = narrow ? 88 : 96, P2 = 30;
    const y2 = M.t + P1 + 28, y3 = y2 + P2 + 36, H = y3 + rows * rowH + pinH + 6;
    const dw = (W - M.l - M.r - gap * (days.length - 1)) / days.length; xs = new Map();
    const nx = narrow ? M.l + 4 : 0, byDay = days.map((d) => visible.filter((i) => s.day[i] === d));
    byDay.forEach((ix, k) => { const a = M.l + k * (dw + gap); ix.forEach((i, j) => xs.set(i, a + (dw * (j + .5)) / ix.length)); });
    const step = (i) => { const k = days.indexOf(s.day[i]); return dw / byDay[k].length; };
    const g = S("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}`, "aria-hidden": "true", focusable: "false" });
    const Y1 = (v) => M.t + P1 - P1 * Math.min(1, v / 1), Y2 = (v) => y2 + P2 - P2 * Math.min(1, Math.max(0, v));
    days.forEach((d, k) => { const a = M.l + k * (dw + gap); g.append(S("rect", { class: "daybg", x: a, y: M.t, width: dw, height: H - M.t - pinH - 4 }), S("text", { class: "tick", x: a, y: 14 }, narrow ? c.date(s.t[byDay[k][0]]).split(/[ ,]+/)[k ? 2 : 1] + (k ? "" : " " + c.date(s.t[byDay[k][0]]).split(" ")[2]) : dw < 76 ? c.date(s.t[byDay[k][0]]).split(", ")[1] : c.date(s.t[byDay[k][0]]))); });
    const line = (v, Y, upto = Infinity) => { let d = "", pen = false, day = null; for (const i of visible) { if (i > upto || !ok(v[i])) { pen = false; continue; } if (s.day[i] !== day) pen = false; day = s.day[i]; d += `${pen ? "L" : "M"}${xs.get(i).toFixed(1)},${Y(v[i]).toFixed(1)}`; pen = true; } return d; };
    const x = xs.get(cur); g.append(S("line", { class: "meridian", x1: x, x2: x, y1: M.t - 6, y2: H - pinH - 6 }), S("path", { class: "handle", d: `M${x - 9},${M.t - 17}h18v7l-9,9l-9,-9z` }));
    g.append(S("path", { class: "trace peer solid", d: line(s.m, Y1) }), S("text", { class: "ptitle", x: nx, y: M.t + 16 }, "Neighbors’ output"));
    // Before the read only the readings up to the alert exist on the page. After it, readings stop at the last retest used.
    const nowI = s.t.findLastIndex((t) => t < s.now);
    g.append(S("path", { class: "trace target", d: line(s.y, Y1, Math.max(nowI, seen)) }));
    const inferred = c.lightKind === "model";
    g.append(S("path", { class: `trace sun ${c.lightKind === "measured" ? "" : "inferred"}`, d: line(s.beam, Y2) }), S("text", { class: "ptitle", x: nx, y: narrow ? y2 - 8 : y2 + 13 }, inferred ? "Direct share of light" : c.lightKind === "measured" ? "Direct share of light" : "Brightness", S("tspan", { class: "punit", ...(narrow ? { dx: 6 } : { x: nx, dy: 16 }) }, inferred ? "estimated by SI" : c.lightKind === "measured" ? "measured" : "index from neighbors")));
    const strip = (name, test, y, all) => {
      g.append(S("text", { class: all ? "ptitle" : "rowname", x: nx, y: y + (narrow ? 12 : 18) }, name));
      let a = null, b = null; const put = () => { if (a !== null) g.append(S("rect", { class: all ? "can all" : "can", x: xs.get(a) - step(a) / 2, y: y + (narrow ? 18 : 10), width: Math.max(1.5, xs.get(b) - xs.get(a) + step(b)), height: all ? 10 : 7 })); a = null; };
      for (const i of visible) { if (test(i)) { if (a !== null && (s.day[i] !== s.day[a] || i !== b + 1)) put(); a ??= i; b = i; } else put(); } put();
    };
    g.append(S("text", { class: "ptitle", x: nx, y: y3 - 6 }, p.method === "si" ? "When would each problem show?" : narrow ? "When does the simple rule accept a reading?" : "When would it accept?"));
    if (p.method === "si") { EXPLANATIONS.forEach((e, k) => strip(e.name, (i) => p.tests[i][k], y3 + k * rowH)); strip("All four at once", (i) => p.q[i], y3 + 4 * rowH, true); }
    else strip(narrow ? "Same sun position and same neighbor power as the loss" : "Same sun, same power", (i) => p.q[i], y3, true);
    p.windows.slice(0, 7).forEach((e, k) => { const x = (xs.get(starts(s, e)) + xs.get(e)) / 2, y = y3 + rows * rowH + 18; if (k < 2 || k < (r?.reads.length ?? 0)) g.append(S("g", { class: "pin" }, S("path", { d: `M${x - 9},${y + 5}h18v-12l-9,-8l-9,8z` }), S("text", { x, y: y + 2, "text-anchor": "middle" }, String(k + 1)))); });
    if (cur <= Math.max(nowI, seen) && ok(s.y[cur])) g.append(S("circle", { class: "dot target", cx: x, cy: Y1(s.y[cur]), r: 5 })); if (ok(s.m[cur])) g.append(S("circle", { class: "dot peer", cx: x, cy: Y1(s.m[cur]), r: 5 }));
    const note = seen < 0 ? ("This circuit: hidden") : c.later ? "This circuit, whole week" : narrow ? "This circuit" : "This circuit, to the last retest";
    if (narrow) g.append(S("text", { class: "hiddennote", x: W - M.r - 6, y: M.t + 16, "text-anchor": "end" }, note));
    else g.append(S("circle", { class: "key peer", cx: 5, cy: M.t + 36, r: 4 }), S("text", { class: "rowname", x: 15, y: M.t + 40 }, "Neighbors"), S("circle", { class: seen < 0 ? "key unknown" : "key target", cx: 5, cy: M.t + 56, r: 4 }), S("text", { class: "rowname", x: 15, y: M.t + 60 }, note));
    if (c.laterAt && seen >= 0) { const k = visible.find((q) => s.t[q] >= c.laterAt), x2 = xs.get(k); if (x2) g.append(S("line", { class: "mark later", x1: x2, x2, y1: M.t, y2: M.t + P1 }), S("text", { class: "marklabel", x: x2 + (x2 > W - 130 ? -5 : 5), y: M.t + P1 + 13, "text-anchor": x2 > W - 130 ? "end" : "start" }, "Stopped again")); }
    root.style.height = `${H}px`; root.replaceChildren(g);
  }
  const nearest = (e) => { const x = e.clientX - root.getBoundingClientRect().left; let best = null, d = 1e9; for (const [i, v] of xs) if (Math.abs(v - x) < d) { d = Math.abs(v - x); best = i; } return best; };
  let drag = false;
  root.addEventListener("pointerdown", (e) => { drag = true; root.setPointerCapture?.(e.pointerId); onPick(nearest(e)); });
  root.addEventListener("pointermove", (e) => drag && onPick(nearest(e)));
  for (const k of ["pointerup", "pointercancel"]) root.addEventListener(k, () => { drag = false; });
  new ResizeObserver(() => last && root.isConnected && paint()).observe(root);
  return { root, draw, visible };
}
