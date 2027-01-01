// Stacked traces on one time axis, crossed by one cursor. Values past `shownTo` are never written into the page.
import { h, s } from "./dom.js";
const ok = Number.isFinite;

/**
 * panels: [{ title, unit, max, min?, grow?, ref?: {v, label}, series: [{ name, cls, v: [], area? }], read?: (i) => string }]
 * time(i, long) formats a tick. veil() returns nodes placed over the hidden part.
 */
export function stackChart({ t, panels, time, tick, label, onCursor, compact = false }) {
  const root = h("div", { class: "chart", role: "group", "aria-label": label });
  let W = 0, H = 0, cur = 0, shown = t.length - 1, marks = [];
  const M = { l: 46, r: 14, t: 48, b: 24, gap: compact ? 22 : 30 };
  const X = (i) => M.l + ((W - M.l - M.r) * i) / Math.max(1, t.length - 1);
  const veil = h("div", { class: "veil" });

  function draw() {
    const box = root.getBoundingClientRect(); W = Math.max(280, box.width); H = Math.max(200, box.height);
    const g = panels.reduce((a, p) => a + (p.grow ?? 1), 0), free = H - M.t - M.b - M.gap * (panels.length - 1);
    const svg = s("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}`, "aria-hidden": "true", focusable: "false" });
    const n = t.length, bottom = H - M.b;
    const every = tick ?? 1, minGap = 64;
    let last = -1e9;
    for (let i = 0; i < n; i++) if ((t[i] - t[0]) % every === 0 || every === 1) {
      if (X(i) - last < minGap) continue; last = X(i);
      svg.append(s("line", { class: "grid", x1: X(i), x2: X(i), y1: M.t, y2: bottom }), s("text", { class: "tick", x: X(i), y: H - 6, "text-anchor": i === 0 ? "start" : X(i) > W - 40 ? "end" : "middle" }, time(i)));
    }
    let y0 = M.t;
    for (const p of panels) {
      const ph = (free * (p.grow ?? 1)) / g, min = p.min ?? 0, top = y0, Y = (v) => top + ph - (ph * (Math.min(p.max, Math.max(min, v)) - min)) / (p.max - min);
      for (const v of p.ticks ?? [min, p.max]) svg.append(s("line", { class: "grid", x1: M.l, x2: W - M.r, y1: Y(v), y2: Y(v) }), s("text", { class: "tick", x: M.l - 7, y: Y(v) + 4, "text-anchor": "end" }, String(v)));
      svg.append(s("text", { class: "ptitle", x: M.l, y: top - 9 }, p.title, s("tspan", { class: "punit", dx: 6 }, p.unit)));
      if (p.ref) svg.append(s("line", { class: "ref", x1: M.l, x2: W - M.r, y1: Y(p.ref), y2: Y(p.ref) }));
      p._busy = [];
      if (p.empty) svg.append(s("text", { class: "none", x: M.l + 10, y: top + ph / 2 + 5 }, p.empty));
      for (const q of p.series ?? []) {
        let d = "", pen = false, seg = [];
        const flush = () => { if (q.area && seg.length > 1) svg.append(s("path", { class: `area ${q.cls}`, d: `M${X(seg[0])},${Y(min)}` + seg.map((i) => `L${X(i)},${Y(q.v[i])}`).join("") + `L${X(seg.at(-1))},${Y(min)}Z` })); seg = []; };
        for (let i = 0; i <= shown; i++) {
          if (!ok(q.v[i])) { pen = false; flush(); continue; }
          d += `${pen ? "L" : "M"}${X(i).toFixed(1)},${Y(q.v[i]).toFixed(1)}`; pen = true; seg.push(i);
        }
        flush();
        svg.append(s("path", { class: `trace ${q.cls}`, d }));
        if (q.label && ok(q.v[q.at])) {   // named where the two lines are furthest apart, above the upper one and below the lower one
          const x = Math.min(X(q.at), W - 120), yv = Y(q.v[q.at]), y = yv + ((q.under && yv + 26 < top + ph) || yv - 24 < top ? 22 : -13);
          svg.append(s("circle", { class: `key ${q.cls}`, cx: x + 5, cy: y - 4, r: 4 }), s("text", { class: "slabel", x: x + 14, y }, q.label)); p._busy.push([x, y - 14, x + 100, y + 5]);
        }
        if (q.points !== false && n <= 40) for (let i = 0; i <= shown; i++) if (ok(q.v[i])) svg.append(s("circle", { class: `pt ${q.cls}`, cx: X(i), cy: Y(q.v[i]), r: 1.8 }));
      }
      const gap = p.series?.at(-1).v; let g0 = -1;   // name a long hole in the readings, so it is not taken for a line that stopped
      if (gap) for (let i = 0; i <= shown + 1; i++) { if (i <= shown && !ok(gap[i])) { if (g0 < 0) g0 = i; continue; } if (g0 > 0 && i <= shown && X(i) - X(g0 - 1) > 84) svg.append(s("text", { class: "none", x: (X(i) + X(g0 - 1)) / 2, y: top + ph - 8, "text-anchor": "middle" }, "No readings")); g0 = -1; }
      p._Y = Y; p._top = top; p._h = ph; y0 += ph + M.gap;
    }
    for (const m of marks) if (m.i <= shown) svg.append(s("line", { class: "mark", x1: X(m.i), x2: X(m.i), y1: M.t - 6, y2: bottom }), s("text", { class: "marklabel", x: X(m.i) + (X(m.i) > W - 130 ? -5 : 5), y: bottom - 6, "text-anchor": X(m.i) > W - 130 ? "end" : "start" }, m.text));
    const cg = s("g", { class: "cursor" }), x = X(cur), flip = x > Math.min(W * 0.72, W - (compact ? 175 : 0)) || (shown < n - 1 && X(shown) - x < 90 && x > 170);
    cg.append(s("line", { class: "meridian", x1: x, x2: x, y1: 16, y2: bottom }), s("path", { class: "handle", d: `M${x - 9},1h18v9l-9,9l-9,-9z` }), s("text", { class: "clock", x: x + (flip ? -14 : 14), y: 15, "text-anchor": flip ? "end" : "start" }, time(cur, true)));
    for (const p of panels) for (const q of p.series ?? []) if (ok(q.v[cur]) && cur <= shown) {
      const y = p._Y(q.v[cur]); cg.append(s("circle", { class: `dot ${q.cls}`, cx: x, cy: y, r: 5 }));
      if (q.text) { const [vx, vy, left] = place(p, x, y, q.text(cur), flip, bottom); cg.append(s("text", { class: "value", x: vx, y: vy, "text-anchor": left ? "end" : "start" }, q.text(cur))); }
    }
    svg.append(cg);
    root.replaceChildren(svg, veil);
    veil.hidden = shown >= n - 1;
    veil.style.left = `${X(shown) + 1}px`; veil.style.top = `${M.t}px`; veil.style.bottom = `${M.b}px`; veil.style.right = "0";
  }
  /** The spot beside the cursor where the reading covers the fewest lines and labels. */
  function place(p, x, y, text, flip, bottom) {
    const w = text.length * (compact ? 10 : 11.5) + 4, X1 = W - M.r, hits = (a, t0, b, t1) => {
      let n = 0; for (const [l, t2, r, b2] of p._busy) if (a < r && b > l && t0 < b2 && t1 > t2) n += 6;
      if (marks.length && t1 > bottom - 22) n += 6;
      if (p.ref !== undefined && p._Y(p.ref) > t0 && p._Y(p.ref) < t1) n += 2;
      for (const q of p.series) for (let i = 0; i < shown; i++) { if (!ok(q.v[i]) || !ok(q.v[i + 1]) || X(i + 1) < a || X(i) > b) continue; for (let k = 0; k <= 8; k++) { const px = X(i) + ((X(i + 1) - X(i)) * k) / 8, py = p._Y(q.v[i]) + ((p._Y(q.v[i + 1]) - p._Y(q.v[i])) * k) / 8; if (px > a && px < b && py > t0 && py < t1) n++; } }
      return n; };
    let best = null;
    for (const left of [flip, !flip]) for (const dy of [-12, 28, 44, -30, 60, -48]) {
      const bx = left ? x - 13 - w : x + 13, by = y + dy; if (bx < M.l - 4 || bx + w > X1 + 4 || by - 18 < p._top - 6 || by > p._top + p._h - 2) continue;
      const n = hits(bx - 2, by - 18, bx + w + 2, by + 5); if (!best || n < best[3]) best = [left ? x - 13 : x + 13, by, left, n]; if (!n) return best;
    }
    return best ?? [flip ? x - 13 : x + 13, y - 12, flip];
  }
  const at = (e) => { const b = root.getBoundingClientRect(); return Math.max(0, Math.min(shown, Math.round(((e.clientX - b.left - M.l) / (W - M.l - M.r)) * (t.length - 1)))); };
  let drag = false;
  root.addEventListener("pointerdown", (e) => { if (e.target.closest(".veil button, .veil a")) return; drag = true; root.setPointerCapture?.(e.pointerId); set(at(e)); });
  root.addEventListener("pointermove", (e) => { if (drag) set(at(e)); });
  for (const k of ["pointerup", "pointercancel"]) root.addEventListener(k, () => { drag = false; });
  function set(i) { if (i === cur) return; cur = i; draw(); onCursor?.(i); }
  new ResizeObserver(() => root.isConnected && draw()).observe(root);
  return { root, veil, draw, get cursor() { return cur; }, show(to, i = cur) { shown = to; cur = Math.min(i, to); draw(); }, move(i) { cur = Math.max(0, Math.min(shown, i)); draw(); }, mark(m) { marks = m; draw(); } };
}
