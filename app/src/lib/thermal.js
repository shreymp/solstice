// Thermal photo check: cut a photo into modules, name each with the small trained network, outline what is hot. Pure, no DOM.
// Brightness stands in for heat. An ordinary image holds colors, not temperatures, so nothing here is in degrees.
import { median } from "./expected.js";

export const NAMES = { normal: "Normal", cell: "Hotspot or suspected defective cell", part: "Part of the module is hot, as with a bypass diode", whole: "Whole module is hot, so it may be inactive", surface: "Shade, dirt, plants or cracking", spot: "Hot spot found by brightness, which the model passed as normal", warm: "Hotter than the other modules" };
const CONTRAST = 12, SPREAD = 5, WARM = 30;      // 0 to 255 brightness steps
const SURE = 0.02;      // a model mark is strong when "normal" scores under this. About 1 in 100 good validation modules does, against 1 in 10 for any mark, so weak marks alone never call a photo abnormal

/** The part x0..x1, y0..y1 of a w-wide photo, averaged down (or repeated up) to W by H. */
export function resize(gray, w, [x0, y0, x1, y1], W, H) {
  const out = new Float64Array(W * H);
  for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
    const a = Math.floor(x0 + (c * (x1 - x0)) / W), b = Math.max(a + 1, Math.floor(x0 + ((c + 1) * (x1 - x0)) / W)), p = Math.floor(y0 + (r * (y1 - y0)) / H), q = Math.max(p + 1, Math.floor(y0 + ((r + 1) * (y1 - y0)) / H));
    let sum = 0; for (let y = p; y < q; y++) for (let x = a; x < b; x++) sum += gray[y * w + x]; out[r * W + c] = sum / ((b - a) * (q - p));
  }
  return out;
}

/** One module's pixels, already model.w by model.h, 0 to 255 -> a score for each class. Mirrors scale() and proba() in science/thermal_train.py. */
export function classify(px, model) {
  const n = px.length, mean = px.reduce((a, b) => a + b, 0) / n, sd = Math.max(4, Math.sqrt(px.reduce((a, b) => a + (b - mean) ** 2, 0) / n)), x = Array.from(px, (v) => (model.scale === "raw" ? v / 255 - 0.5 : (v - mean) / sd));
  const layer = (v, w, b) => b.map((k, j) => v.reduce((s, xi, i) => s + xi * w[i][j], k)), z = layer(layer(x, model.w1, model.b1).map((v) => Math.max(0, v)), model.w2, model.b2), top = Math.max(...z), e = z.map((v) => Math.exp(v - top)), sum = e.reduce((a, b) => a + b, 0);
  return Object.fromEntries(model.classes.map((c, i) => [c, e[i] / sum]));
}

/** Touching pixels well above the middle brightness of a w by h block, as boxes [x0, y0, x1, y1], largest first. Specks are dropped. */
export function findHot(gray, w, h) {
  const mid = median(Array.from(gray)), spread = Math.max(SPREAD, 1.4826 * median(Array.from(gray, (v) => Math.abs(v - mid)))), cut = mid + Math.max(20, 3 * spread), seen = new Uint8Array(w * h), out = [], least = Math.max(4, w * h * 0.004);
  for (let s = 0; s < w * h; s++) {
    if (seen[s] || gray[s] < cut) continue;
    const stack = [s]; seen[s] = 1; let n = 0, x0 = w, y0 = h, x1 = 0, y1 = 0;
    while (stack.length) {
      const i = stack.pop(), x = i % w, y = (i - x) / w; n++; x0 = Math.min(x0, x); x1 = Math.max(x1, x + 1); y0 = Math.min(y0, y); y1 = Math.max(y1, y + 1);
      for (const [j, on] of [[i - 1, x > 0], [i + 1, x < w - 1], [i - w, y > 0], [i + w, y < h - 1]]) if (on && !seen[j] && gray[j] >= cut) { seen[j] = 1; stack.push(j); }
    }
    if (n >= least) out.push({ box: [x0, y0, x1, y1], n });
  }
  return out.sort((a, b) => b.n - a.n).map((r) => r.box);
}

/** gray: one 0 to 255 number per pixel, bright = hot. -> { state: "normal" | "abnormal" | "uncertain", modules: [{ row, col, box, kind, score, strong, hot[] }]. No modules: too little contrast to judge. Uncertain with modules: weak marks only } */
export function inspect(gray, w, h, across, down, model) {
  const sorted = Float64Array.from(gray).sort(), range = sorted[Math.floor(sorted.length * 0.995)] - sorted[Math.floor(sorted.length * 0.005)];
  if (range < CONTRAST) return { state: "uncertain", modules: [] };
  const modules = [];
  for (let row = 0; row < down; row++) for (let col = 0; col < across; col++) {
    const box = [Math.floor((col * w) / across), Math.floor((row * h) / down), Math.floor(((col + 1) * w) / across), Math.floor(((row + 1) * h) / down)], mw = box[2] - box[0], mh = box[3] - box[1];
    const block = resize(gray, w, box, mw, mh), p = classify(resize(gray, w, box, model.w, model.h), model), kind = model.classes.reduce((a, b) => (p[b] > p[a] ? b : a));
    modules.push({ row: row + 1, col: col + 1, box, kind, score: p[kind], strong: p.normal < SURE, mid: median(Array.from(block)), hot: findHot(block, mw, mh).map(([a, b, c, d]) => [a + box[0], b + box[1], c + box[0], d + box[1]]) });
  }
  // The model misses some plain hot spots. One clear of the module's edge is marked anyway: on validation photos that found 17 more bad cells for 2 more false marks in 1,500.
  for (const m of modules) if (!m.strong && m.hot.some(([a, b, c, d]) => a > m.box[0] && b > m.box[1] && c < m.box[2] && d < m.box[3])) Object.assign(m, { strong: true }, m.kind === "normal" && { kind: "spot", score: null });
  if (modules.length >= 4) for (const m of modules) if (!m.strong && m.mid - median(modules.filter((o) => o !== m).map((o) => o.mid)) >= WARM) Object.assign(m, { strong: true }, m.kind === "normal" && { kind: "warm", score: null });
  return { state: modules.some((m) => m.kind !== "normal" && m.strong) ? "abnormal" : modules.some((m) => m.kind !== "normal") ? "uncertain" : "normal", modules };
}

const ADVICE = {
  normal: { normal: "No anomaly observed", abnormal: "Possible localized issue", uncertain: "Take a clearer thermal photo" },
  abnormal: { normal: "Investigate environmental or electrical causes", abnormal: "Higher-priority inspection", uncertain: "Investigate the electrical loss and take a clearer thermal photo" },
  uncertain: { normal: "No thermal anomaly seen. The electrical side is still open", abnormal: "Additional measurements recommended", uncertain: "Neither side can be judged yet" },
};
export const combine = (electrical, thermal) => ADVICE[electrical][thermal];
/** What the v6 detector's last state says about the circuit. A stop is a loss even though the detector does not score it. */
export const electricalOf = (d) => (d.stage.abnormal_output || d.state === "loss" || d.state === "stopped" ? "abnormal" : d.state === "watching" ? "normal" : "uncertain");
