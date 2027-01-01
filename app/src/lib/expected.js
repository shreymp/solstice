// Model B in the browser: neighbours in, expected range out. Mirror of science/features.py and science/model_b.py.
// The target circuit is never an argument to anything in this file.
export const MIN_PEER = 0.05, MIN_EL = 5, MIN_PEERS = 3;
const ok = Number.isFinite;

/** Linear-interpolated quantile, the numpy default. */
export function quantile(sorted, q) {
  const h = (sorted.length - 1) * q, i = Math.floor(h);
  return i + 1 < sorted.length ? sorted[i] + (h - i) * (sorted[i + 1] - sorted[i]) : sorted[i];
}
export const median = (a) => { const s = a.filter(ok).sort((x, y) => x - y); return s.length ? quantile(s, 0.5) : NaN; };

/** Up to `count` circuits nearest by number, target excluded. Ties go to the lower number. */
export function peersOf(i, n, count = 8) {
  return [...Array(n).keys()].filter((j) => j !== i).sort((a, b) => Math.abs(a - i) - Math.abs(b - i) || a - b).slice(0, count).sort((a, b) => a - b);
}

/** P: array of peers, each an array of normalized power on one complete regular grid (gaps are null). */
export function features(P, stepMin = 5) {
  const n = P[0].length, f = { m: [], iqr: [], lo: [], hi: [], d5: [], d10: [], d15: [], sd30: [], rng30: [], count: [] };
  for (let i = 0; i < n; i++) {
    const v = P.map((p) => p[i]).filter(ok).sort((a, b) => a - b), good = v.length >= MIN_PEERS, m = good ? quantile(v, 0.5) : NaN;
    f.count.push(v.length); f.m.push(m);
    f.iqr.push(v.length ? quantile(v, 0.75) - quantile(v, 0.25) : NaN);
    f.lo.push(v.length ? v[0] - m : NaN); f.hi.push(v.length ? v[v.length - 1] - m : NaN);
    for (const k of [5, 10, 15]) { const j = i - Math.round(k / stepMin); f["d" + k].push(j >= 0 ? m - f.m[j] : NaN); }
    const w = f.m.slice(Math.max(0, i - Math.round(30 / stepMin)), i + 1).filter(ok);
    if (w.length >= Math.max(3, Math.round(20 / stepMin))) {
      const mu = w.reduce((a, b) => a + b) / w.length;
      f.sd30.push(Math.sqrt(w.reduce((a, b) => a + (b - mu) ** 2, 0) / w.length)); f.rng30.push(Math.max(...w) - Math.min(...w));
    } else { f.sd30.push(NaN); f.rng30.push(NaN); }
  }
  return f;
}

function runTrees({ base, trees }, x) {
  let s = base;
  for (const [feat, val, left, right, missLeft] of trees) {
    let i = 0;
    while (feat[i] >= 0) { const v = x[feat[i]]; i = (Number.isNaN(v) ? missLeft[i] : v <= val[i]) ? left[i] : right[i]; }
    s += val[i];
  }
  return s;
}

/** Healthy range of the target at each interval, from neighbours only. NaN where the neighbours cannot support one. */
export function expectedRange(model, f, el) {
  const lo = [], hi = [];
  for (let i = 0; i < f.m.length; i++) {
    const m = f.m[i];
    if (!(el[i] > MIN_EL && m > MIN_PEER && f.count[i] >= MIN_PEERS)) { lo.push(NaN); hi.push(NaN); continue; }
    const x = model.features.map((k) => Math.fround(f[k][i]));
    const [a, b, c] = ["0.05", "0.5", "0.95"].map((q) => runTrees(model.q[q], x)).sort((p, q) => p - q);
    const h = Math.max((c - a) / 2, 0.002) * model.conformal;
    lo.push(m + Math.min(a - h, b)); hi.push(m + Math.max(c + h, b));
  }
  return { lo, hi };
}
