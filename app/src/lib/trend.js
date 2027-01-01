// Is a circuit slowly losing output against its neighbors? Pure, no DOM. Ageing shared by every circuit is invisible here.
// r: one number per calendar day, this circuit over its neighbors, null where a day could not be compared.
import { median, quantile } from "./expected.js";
const ok = Number.isFinite, DAY = 86400e3, MONTH_DAYS = 10, STEP = 0.05, YEAR = 12;
export const RULES = { least: 12, clear: -0.5, fast: -2, fault: 0.9, ahead: 12 };      // months, % a year, % a year, share of the baseline, months
export const WANDER = 0.0084;      // how far recorded circuits drifted off a 12-month forecast, 80% of months, sudden drops aside. Measured by tools/trend_check.mjs on an earlier year
const range = (n) => [...Array(n).keys()], at = (a, q) => quantile([...a].sort((x, y) => x - y), q);
export const dateOf = (start, i) => new Date(Date.parse(start) + i * DAY).toISOString().slice(0, 10);

/** Median of each calendar month with at least ten usable days, NaN otherwise. */
export function monthly(start, r) {
  const by = new Map(); r.forEach((x, i) => { const k = dateOf(start, i).slice(0, 7); if (!by.has(k)) by.set(k, []); if (ok(x)) by.get(k).push(x); });
  return [...by].map(([name, v]) => ({ name, v: v.length >= MONTH_DAYS ? median(v) : NaN }));
}

/** Months where the level jumps by 5% or more between the three usable months before and the three from there on. A slow decline cannot do that. */
export function steps(m) {
  const mid = median(m), jump = m.map((_, i) => { const a = m.slice(0, i).filter(ok).slice(-3), b = m.slice(i).filter(ok).slice(0, 3); return ok(m[i]) && a.length === 3 && b.length === 3 ? (median(b) - median(a)) / mid : 0; }), out = [];
  for (const i of range(m.length).sort((a, b) => Math.abs(jump[b]) - Math.abs(jump[a]) || a - b)) if (Math.abs(jump[i]) >= STEP && out.every((o) => Math.abs(o.i - i) > 3)) out.push({ i, by: jump[i] });
  return out.sort((a, b) => a.i - b.i);
}

/** Median slope per month. Whole-year pairs when there are enough, so a yearly cycle cancels. Otherwise every pair. */
function slopeOf(m) {
  const whole = [], every = [];
  for (let a = 0; a < m.length; a++) if (ok(m[a])) for (let b = a + 1; b < m.length; b++) if (ok(m[b])) { const s = (m[b] - m[a]) / (b - a); every.push(s); if ((b - a) % YEAR === 0) whole.push(s); }
  return median(whole.length >= YEAR ? whole : every);
}

/** Slope in % a year with a range, and the months ahead with a band. Both come from refitting on reshuffled three-month blocks of the misses. The band is never narrower than WANDER. */
export function fit(m, ahead = RULES.ahead, runs = 200) {
  const mid = median(m), line = (x) => { const k = slopeOf(x), base = median(x.map((v, i) => v - k * i)); return { k, base }; }, { k, base } = line(m), miss = m.map((v, i) => v - base - k * i).filter(ok), n = m.length;
  let seed = 1; const rand = (top) => { seed = (seed * 48271) % 2147483647; return seed % top; };      // fixed, so the same file always gives the same answer
  const deal = (len) => { const out = []; while (out.length < len) { const s = rand(Math.max(1, miss.length - 2)); out.push(...miss.slice(s, s + 3)); } return out.slice(0, len); };
  const slopes = [], paths = range(ahead).map(() => []);
  for (let j = 0; j < runs; j++) { const e = deal(n), f = line(m.map((v, i) => (ok(v) ? base + k * i + e[i] : NaN))), next = deal(ahead); slopes.push(f.k); paths.forEach((p, a) => p.push(f.base + f.k * (n + a) + next[a])); }
  const pct = (x) => (x * YEAR * 100) / mid;
  return { slope: pct(k), lo: pct(at(slopes, 0.1)), hi: pct(at(slopes, 0.9)), line: m.map((_, i) => base + k * i), next: paths.map((p, a) => { const v = base + k * (n + a); return { v, lo: Math.min(at(p, 0.1), v - WANDER * mid), hi: Math.max(at(p, 0.9), v + WANDER * mid) }; }) };
}

/** Spells at least 10% under the median of the 90 usable days before. Breaks of up to two days do not split a spell. */
export function faults(r) {
  const past = [], base = [], out = []; let last = -9;
  r.forEach((x, i) => { const b = past.length >= 30 ? median(past) : NaN; base.push(b); if (!ok(x)) return; if (x < RULES.fault * b) { if (i - last > 3) out.push(i); last = i; } past.push(x); if (past.length > 90) past.shift(); });
  const edge = r.length - 365, before = edge / 365;
  return { base, spells: out, recent: out.filter((i) => i >= edge).length, usual: before >= 1 ? out.filter((i) => i < edge).length / before : null };
}

/** Everything the page says about one circuit. v: the same kind of series for voltage, if recorded. */
export function analyze(start, r, v = null) {
  const months = monthly(start, r), m = months.map((x) => x.v), jumps = steps(m), last = jumps.at(-1), from = last?.i ?? 0, part = m.slice(from), usable = part.filter(ok).length, f = faults(r), why = [];
  const trend = usable >= RULES.least ? fit(part) : null, vm = v && monthly(start, v).map((x) => x.v).slice(from), volts = trend && vm && vm.filter(ok).length >= RULES.least ? fit(vm) : null;
  const clear = trend && trend.hi < RULES.clear, often = f.usual !== null && f.recent >= 3 && f.recent >= 2 * f.usual, fell = last && last.by < 0 && m.length - last.i <= YEAR;
  const end = part.findLastIndex(ok), now = trend && end >= 0 ? part[end] / trend.line[end] - 1 : 0, low = now <= -STEP;
  if (clear) why.push(`Output is falling ${Math.abs(trend.slope).toFixed(1)}% a year against its neighbors.`);
  if (often) why.push(`${f.recent} low spells in the last 12 months, against ${f.usual.toFixed(1)} a year before.`);
  if (fell) why.push(`Output dropped ${Math.round(-100 * last.by)}% in one step around ${months[last.i].name}. That is a fault to look for, not slow wear.`);
  if (low) why.push(`The latest full month, ${months[from + end].name}, is ${Math.round(-100 * now)}% under this circuit's own trend. One month cannot say if that will last.`);
  const verdict = (clear && trend.slope <= RULES.fast) || often || fell || low ? "sooner" : clear ? "plan" : trend ? "none" : "short";
  if (verdict === "short") why.push(`${usable} usable months ${last ? "since the last sudden step" : "in the file"}. A trend needs ${RULES.least}.`);
  if (verdict === "none") why.push("The likely range of the trend does not rule out normal, slow change.");
  return { months, jumps, from, trend, volts, faults: f, verdict, why };
}

/** Is this slope unusual beside the other circuits' slopes? null with under four of them. */
export function unusual(slope, others) {
  const o = others.filter(ok); if (o.length < 4 || !ok(slope)) return null; const mid = median(o), spread = Math.max(0.25, 1.4826 * median(o.map((x) => Math.abs(x - mid))));
  return { mid, odd: slope < mid - 3 * spread };
}

/** A table of daily energy: YYYY-MM-DD, then one column per circuit -> { start, circuits: [{ name, r }] }. Throws a sentence the page can show. */
export function fromTable({ header, rows }) {
  const names = header.slice(1).map((x, i) => x.trim() || `Column ${i + 2}`); rows = rows.filter((r) => r.some((x) => x?.trim()));
  if (names.length < 4) throw new Error("It needs a date column and at least four circuit columns.");
  const day = rows.map((r) => { const x = (r[0] ?? "").trim(), t = /^\d{4}-\d{2}-\d{2}$/.test(x) ? Date.parse(x) : NaN; if (!ok(t) || new Date(t).toISOString().slice(0, 10) !== x) throw new Error(`“${x}” is not a date like 2024-06-30.`); return t / DAY; });
  if (new Set(day).size !== day.length) throw new Error("A date appears more than once. Use one row per day.");
  if (!day.length) throw new Error("It has no rows."); const first = day.reduce((a, b) => Math.min(a, b)), n = day.reduce((a, b) => Math.max(a, b)) - first + 1; if (n > 15000) throw new Error("It covers more than 40 years. Check the dates.");
  const E = names.map((_, c) => { const a = Array(n).fill(NaN); rows.forEach((r, i) => { const x = r[c + 1]?.trim() ? Number(r[c + 1]) : NaN; a[day[i] - first] = x >= 0 ? x : NaN; }); const mid = median(a.filter((x) => x > 0)); return a.map((x) => x / mid); });
  const bad = names.filter((_, c) => !E[c].some(ok)); if (bad.length) throw new Error(`No numbers were found under ${bad.join(", ")}.`);
  return { start: new Date(first * DAY).toISOString().slice(0, 10), circuits: names.map((name, c) => ({ name, r: range(n).map((i) => { const o = E.filter((_, j) => j !== c).map((e) => e[i]).filter(ok), ref = o.length >= 3 ? median(o) : NaN; return ref >= 0.2 && ok(E[c][i]) ? E[c][i] / ref : null; }) })) };
}
