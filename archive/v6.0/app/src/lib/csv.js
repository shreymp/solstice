// An operator's file: read it, say what is wrong with it, and build the same case object the measured cases use.
// Gaps stay gaps. Nothing here sends anything anywhere.
import { clearPoa, position } from "./solar.js";
import { buildSeries } from "./series.js";
import { median, peersOf, quantile } from "./expected.js";
import { HORIZON } from "./policy.js";
const fin = Number.isFinite;
export const ROLES = { time: "Timestamp", power: "Circuit power", global: "Total light on the tilted panels, W/m²", diffuse: "Diffuse light on the same tilt, W/m²", module_temp: "Panel temperature", ambient_temp: "Air temperature", wind: "Wind", voltage: "Voltage", current: "Current", skip: "Do not use" };
export const UNUSED = ["module_temp", "ambient_temp", "wind", "voltage", "current"];

export function parse(text) {
  const rows = []; let row = [], cell = "", q = false; text = text.replace(/^\uFEFF/, "");
  const head = text.slice(0, text.search(/\r?\n|$/)), sep = [",", ";", "\t"].sort((a, b) => head.split(b).length - head.split(a).length)[0];
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) { if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += ch; }
    else if (ch === '"') q = true; else if (ch === sep) { row.push(cell); cell = ""; }
    else if (ch === "\n") { row.push(cell.replace(/\r$/, "")); rows.push(row); row = []; cell = ""; } else cell += ch;
  }
  if (cell || row.length) { row.push(cell.replace(/\r$/, "")); rows.push(row); }
  const [h = [], ...body] = rows.filter((r) => r.some((x) => x.trim()));
  return { header: h.map((x) => x.trim()), rows: body, sep };
}

export const guessRole = (name) => {
  const n = name.toLowerCase();
  return /time|date/.test(n) ? "time" : /diffuse|dhi|dti/.test(n) ? "diffuse" : /irradiance|global|poa|gti/.test(n) ? "global" : /module.?temp|panel.?temp|cell.?temp/.test(n) ? "module_temp" : /temp/.test(n) ? "ambient_temp" : /wind/.test(n) ? "wind" : /volt/.test(n) ? "voltage" : /curr|amp/.test(n) ? "current"
    : /plant|meter|total|yield|energy|kwh|mwh|poi\b|status|state|fault|alarm|freq|kvar|reactive|factor/.test(n) ? "skip"
    : /power|kw|circuit|inv|string|comb|pcs|sma|mppt|\bcb|^c?\d+$/.test(n) ? "power" : "skip";
};

const wall = new Map();
function offset(unix, tz) {   // seconds the zone is ahead of UTC at this moment
  if (!wall.has(tz)) wall.set(tz, new Intl.DateTimeFormat("en-US", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric", second: "numeric" }));
  const p = Object.fromEntries(wall.get(tz).formatToParts(unix * 1000).map((x) => [x.type, +x.value]));
  return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) / 1000 - unix;
}
export function wallToUnix(y, mo, d, h, mi, s, tz) { const w = Date.UTC(y, mo - 1, d, h, mi, s) / 1000; const a = w - offset(w, tz); return w - offset(a, tz); }

/** Which comes first in 01/07/2020? The file answers if any part is over 12. Otherwise null, and the operator must say. */
export function dateOrder(cells) {
  const m = cells.map((x) => (x ?? "").trim().match(/^(\d\d?)\/(\d\d?)\/\d{4}/)).filter(Boolean); if (!m.length) return "mdy";
  const day1 = m.some((x) => +x[1] > 12), day2 = m.some((x) => +x[2] > 12); return day1 && !day2 ? "dmy" : day2 ? "mdy" : null;
}

/** ISO dates, with or without an offset, or slashed dates in the order given. Anything else is refused, never guessed. */
export function parseTime(x, tz, order = "mdy") {
  x = x.trim(); let m = x.match(/^(\d{4})-(\d\d?)-(\d\d?)[T ](\d\d?):(\d\d)(?::(\d\d)(?:\.\d+)?)?\s*(Z|[+-]\d\d:?\d\d)?$/i), v;
  if (m) {
    v = m.slice(1, 7).map((k) => +(k ?? 0));
    if (m[7]) { const o = /z/i.test(m[7]) ? 0 : (m[7][0] === "-" ? -1 : 1) * (+m[7].slice(1, 3) * 3600 + +m[7].slice(-2) * 60); return good(v) ? Date.UTC(v[0], v[1] - 1, ...v.slice(2)) / 1000 - o : NaN; }
  } else {
    m = x.match(/^(\d\d?)\/(\d\d?)\/(\d{4})[ ,]+(\d\d?):(\d\d)(?::(\d\d))?\s*(AM|PM)?$/i); if (!m) return NaN;
    let h = +m[4]; if (m[7]) h = (h % 12) + (/pm/i.test(m[7]) ? 12 : 0); v = [+m[3], +m[order === "dmy" ? 2 : 1], +m[order === "dmy" ? 1 : 2], h, +m[5], +(m[6] ?? 0)];
  }
  if (!good(v) || !tz) return NaN;
  const u = wallToUnix(...v, tz); return offset(u, tz) + u === Date.UTC(v[0], v[1] - 1, ...v.slice(2)) / 1000 ? u : NaN;   // a wall time skipped by daylight saving does not exist
}
const good = ([y, mo, d, h, mi, s]) => mo >= 1 && mo <= 12 && d >= 1 && d <= new Date(Date.UTC(y, mo, 0)).getUTCDate() && h < 24 && mi < 60 && s < 60;

const BLANK = /^(|na|n\/a|nan|null|none|missing|-+)$/i;
const FACTOR = { kW: 1, W: 0.001, MW: 1000 };
/** set: { roles[], unit, tz, dates, lat, lon, tilt, azimuth, capacity: {column: kW|null}, refDays } */
export function tidy(table, set) {
  const flags = [], stop = (t) => flags.push({ level: "stop", text: t }), warn = (t) => flags.push({ level: "warn", text: t }), cannot = (t) => flags.push({ level: "cannot", text: t });
  const tc = set.roles.indexOf("time"), pcs = set.roles.flatMap((r, i) => (r === "power" ? [i] : [])), out = { flags, names: pcs.map((i) => table.header[i]) };
  if (tc < 0) stop("Choose which column holds the time."); if (set.roles.filter((r) => r === "time").length > 1) stop("Only one column can hold the time.");
  if (pcs.length < 4) stop(`A fair comparison needs one circuit and at least three neighbors. This file has ${pcs.length} power column${pcs.length === 1 ? "" : "s"}.`);
  if (!set.unit) stop("Say which unit the power columns use."); if (!set.tz) stop("Say which time zone the timestamps use.");
  if (!fin(set.lat) || !fin(set.lon) || Math.abs(set.lat) > 90 || Math.abs(set.lon) > 180) stop("Enter the site’s latitude and longitude. The sun’s position decides when a shadow could show.");
  if (!fin(set.tilt) || !fin(set.azimuth) || set.tilt < 0 || set.tilt > 90 || set.azimuth < 0 || set.azimuth > 360) stop("Enter the panel tilt (0 to 90) and the direction they face (0 to 360).");
  const twice = out.names.filter((n, i) => out.names.indexOf(n) !== i); if (twice.length) stop(`Two power columns are both named “${twice[0]}”. Give each circuit its own name.`);
  const order = tc < 0 ? "mdy" : dateOrder(table.rows.map((r) => r[tc])) ?? set.dates; out.askDates = tc >= 0 && !dateOrder(table.rows.map((r) => r[tc]));
  if (!order) stop(`Dates like ${(table.rows.find((r) => r[tc]?.trim())?.[tc] ?? "these").trim().split(/[ ,]/)[0]} can be read two ways. Say whether the month or the day comes first.`);
  const bare = out.names.filter((n) => !(set.capacity?.[n] > 0)); if (bare.length) stop(`Enter the rated power of ${bare.length === out.names.length ? "every circuit" : bare.join(", ")}. Without it, later readings would set the scale and could sway the retest.`);
  if (flags.length) return out;
  const time = table.rows.map((r) => parseTime(r[tc] ?? "", set.tz, order)), bad = time.filter((t) => !fin(t)).length;
  if (bad > time.length * .02 || time.length - bad < 24) { stop(`${bad} of ${time.length} timestamps could not be read. Use 2024-06-30 14:05 or 6/30/2024 2:05 PM.`); return out; }
  if (bad) warn(`${bad} ${bad === 1 ? "row" : "rows"} had an unreadable or impossible time and ${bad === 1 ? "was" : "were"} left out.`);
  const first = new Map(); let dup = 0, mixed = 0, prev = -Infinity;
  time.forEach((t, i) => { if (!fin(t)) return; if (t < prev) mixed++; prev = t; first.has(t) ? dup++ : first.set(t, i); });
  if (dup) warn(`${dup} repeated timestamps. The first reading was kept each time.`); if (mixed) warn("Some rows were out of order and were sorted.");
  const ts = [...first.keys()].sort((a, b) => a - b), gaps = ts.slice(1).map((t, i) => t - ts[i]), every = median(gaps), step = [60, 300, 900].find((s) => Math.abs(every - s) <= s * .1);
  if (!step) { stop(`Readings come every ${Math.round(every / 6) / 10} minutes. One, five and fifteen minutes are supported.`); return out; }
  // Loggers drift by seconds. Readings within a tenth of a step (half a minute at one-minute data) snap to the regular time.
  const w = (2 * Math.PI) / step, sum = (f) => ts.reduce((a, t) => a + f((t % step) * w), 0), mean = Math.round(Math.atan2(sum(Math.sin), sum(Math.cos)) / w), minute = Math.round(mean / 60) * 60, phase = Math.abs(mean - minute) <= 10 ? minute : mean;   // average place on the clock face, taken as a whole minute when close to one
  const slot = (t) => Math.round((t - phase) / step), fits = (t) => Math.abs(t - phase - slot(t) * step) <= Math.max(30, step * .1), on = ts.filter(fits), off = ts.length - on.length;
  if (off > ts.length * .05) { stop(`${off} of ${ts.length} readings do not fall on a regular ${step / 60}-minute clock. Export the file at one steady interval.`); return out; }
  const k0 = slot(on[0]), t0 = k0 * step + Math.round(phase / 60) * 60, n = slot(on.at(-1)) - k0 + 1, rowAt = new Map(); for (const t of on) if (!rowAt.has(slot(t))) rowAt.set(slot(t), first.get(t));
  if (n > 600000) { stop("This file covers too long a span. Cut it to the weeks around the alert."); return out; }
  if (rowAt.size < on.length) warn(`${on.length - rowAt.size} readings landed on the same ${step / 60}-minute mark as another. The first was kept.`);
  if (off) warn(`${off} readings fall between the regular times and were left out.`);
  const grid = (c, f = 1) => {
    const a = new Array(n).fill(NaN); let odd = 0, eg = "";
    for (const [k, i] of rowAt) {
      let x = (table.rows[i][c] ?? "").trim(); if (BLANK.test(x)) continue;
      if (table.sep !== ";" && /^-?\d{1,3}(,\d{3})+(\.\d+)?$/.test(x)) x = x.replaceAll(",", "");   // 1,234 in a comma file must have been quoted, so the comma marks thousands
      const v = Number(x); if (fin(v)) a[k - k0] = v * f; else { odd++; eg ||= x; }
    }
    if (odd > rowAt.size * .01) stop(`${table.header[c]}: ${odd} readings are not plain numbers, for example “${eg.slice(0, 20)}”. Use a point for decimals and leave out units.`); else if (odd) warn(`${table.header[c]}: ${odd} readings were not numbers and stay blank.`);
    return a; };
  const kw = pcs.map((c) => grid(c, FACTOR[set.unit])), names = out.names, t = Array.from({ length: n }, (_, i) => t0 + i * step), sun = t.map((x) => position(x + step / 2, set.lat, set.lon)), light = sun.map((p) => p.el > 5);
  let neg = 0; kw.forEach((a, k) => a.forEach((v, i) => { if (v < 0) { const real = light[i] && v < -.01 * set.capacity[names[k]]; if (real) neg++; a[i] = real ? NaN : 0; } }));   // a stopped inverter draws a little power
  if (neg) warn(`${neg} negative daytime readings were treated as missing.`);
  const dayN = light.filter(Boolean).length || 1;
  const cap = [], blanks = new Map();
  kw.forEach((a, k) => {
    const day = a.filter((v, i) => light[i]), miss = day.filter((v) => !fin(v)).length, v = day.filter(fin).sort((x, y) => x - y), top = v.length ? quantile(v, .995) : NaN;
    if (miss > dayN * .3) warn(`${names[k]}: ${miss} of ${dayN} daytime readings are missing. They stay blank.`); else if (miss) blanks.set(miss, [...(blanks.get(miss) ?? []), names[k]]);
    const c = set.capacity[names[k]];
    if (top > c * 1.5) stop(`${names[k]} reads up to ${round(top).toLocaleString("en-US")} kW but is rated ${c} kW. Check the unit or the rating.`);
    else if (top < c * .005) warn(`${names[k]} reads zero in every daytime reading. If that is the right column, it was off for the whole file.`);
    else if (top < c * .05) warn(`${names[k]} never passes ${round(top)} kW against a rating of ${c} kW. Check the unit, or the circuit was off.`);
    cap.push(c);
  });
  for (const [miss, who] of blanks) flags.push({ level: "note", text: `${who.join(", ")}: ${miss} of ${dayN} daytime readings are missing${who.length > 1 ? " on each" : ""}. They stay blank.` });
  const N = kw.map((a, k) => a.map((v) => v / cap[k])), all = t.map((_, i) => median(N.map((a) => a[i])));
  const tops = cap.map((_, k) => quantile(N[k].filter(fin).sort((a, b) => a - b), .98)), mid = median(tops); tops.forEach((v, k) => { if (mid > 0 && v > mid * 5) stop(`${names[k]} is on a different scale from the others (${round(v / mid)} times as high). Its unit may be different.`); else if (v > .005 && v < mid / 5) warn(`${names[k]} makes only ${Math.round((v / mid) * 100)}% of what the others make at their best. That is a severe loss, or a wrong unit. Check which.`); });
  // A circuit whose readings line up better when moved is probably on a different clock.
  const L = Math.max(1, Math.round(900 / step)), miss = (a, l) => {   // 1 minus correlation, so a circuit of another size is not mistaken for a late one
    let c = 0, sx = 0, sy = 0, xx = 0, yy = 0, xy = 0;
    for (let i = 4 * L; i < n - 4 * L; i++) { const x = a[i + l], y = all[i]; if (!light[i] || !fin(x) || !fin(y)) continue; c++; sx += x; sy += y; xx += x * x; yy += y * y; xy += x * y; }
    return 1 - (c * xy - sx * sy) / Math.sqrt((c * xx - sx * sx) * (c * yy - sy * sy));
  };
  N.forEach((a, k) => { const zero = miss(a, 0); let best = 0, err = zero; for (let l = -4 * L; l <= 4 * L; l += L) { const e = miss(a, l); if (e < err) { err = e; best = l; } } if (best && err < zero * .5) stop(`${names[k]} looks ${Math.abs(best * step) / 60} minutes ${best > 0 ? "late" : "early"} against the others. Fix its clock first.`); });
  const cen = {}; t.forEach((x, i) => { if (light[i] && fin(all[i])) { const d = Math.floor((x + set.lon * 240) / 86400), c = (cen[d] ??= [0, 0, 0]); c[0] += all[i]; c[1] += all[i] * ((x + set.lon * 240) % 86400); c[2]++; } });
  const shift = median(Object.values(cen).filter((c) => c[2] > 14400 / step && c[0] > 0).map((c) => c[1] / c[0] / 60 - 720));
  if (fin(shift) && Math.abs(shift) > 50 && Math.abs((set.azimuth ?? 180) - 180) < 30) warn(`Output peaks ${Math.round(Math.abs(shift))} minutes ${shift > 0 ? "after" : "before"} solar noon. The time zone or daylight saving setting may be wrong.`);
  const dead = t.filter((_, i) => sun[i].el > 10 && N.every((a) => !(a[i] > .005)) && N.some((a) => fin(a[i]))).length; if (dead) warn(`Every circuit read zero at once for ${Math.round(dead * step / 60)} daytime minutes. That is a shared outage or curtailment, not a circuit fault.`);
  const peak = all.reduce((p, v) => (v > p ? v : p), 0); let flat = 0; for (let i = 2; i < n; i++) if (all[i] > .985 * peak && Math.abs(all[i] - all[i - 1]) < .002 && Math.abs(all[i] - all[i - 2]) < .002) flat++; if (flat > dayN * .03) warn("Output sits flat at the top for long stretches, which looks like inverter clipping or curtailment. A small loss can hide there.");
  const gi = set.roles.indexOf("global"), di = set.roles.indexOf("diffuse"), G = gi >= 0 ? grid(gi) : null, D = di >= 0 ? grid(di) : null;
  if (G) { const k = all.map((v, i) => (G[i] > 300 ? v * 1000 / G[i] : NaN)), md = median(k), low = k.filter((v) => v < md * .6).length; if (low) warn(`Output was far below what the light allowed for ${Math.round(low * step / 60)} minutes on most circuits. That can be curtailment.`); } else cannot("Curtailment. There is no light column to compare output with.");
  if (!G || !D) cannot("Sunlight type. Without total and diffuse light on the same tilt, CloudProbe uses a brightness index and cannot rule out a shadow.");
  cannot("Panel direction. Circuits facing different ways look like losses at some hours. Choose neighbors that face the same way.");
  if (step === 900) warn("Fifteen-minute readings are too slow for the learned range. Only the simple matching rule is available.");
  return Object.assign(out, { t0, step, t, kw, N, cap, names, sun, light, scaled: "ratings you entered", global: G, diffuse: D, all });
}
const round = (v) => (v >= 10 ? Math.round(v) : Math.round(v * 100) / 100);

/** First lasting loss on a circuit, and when it seemed to clear. */
export function suggest(q, k, peers) {
  const m = q.t.map((_, i) => median(peers.map((p) => q.N[p][i]))), need = Math.max(1, Math.round(900 / q.step)), r = q.N[k].map((v, i) => (m[i] >= .2 ? v / m[i] : NaN));
  for (let i = need - 1; i < r.length; i++) if (r.slice(i - need + 1, i + 1).every((v) => v <= .9)) {
    for (let j = i + 1, up = 0; j < r.length; j++) { const v = m[j] > .05 ? q.N[k][j] / m[j] : NaN; up = v >= .95 ? up + 1 : 0; if (up * q.step >= Math.min(600, 2 * q.step)) return { from: q.t[i - need + 1], clear: q.t[j] }; }
    return { from: q.t[i - need + 1], clear: null };
  }
  return null;
}

/** The case object. Series is five-minute (or fifteen) and starts on the day of the alert. */
export function toCase(q, set, k, peers, from, clear, model) {
  const site = { name: "Your file", place: "your site", lat: set.lat, lon: set.lon, tzLabel: "local" }, slow = q.step === 900, S = slow ? 900 : 300, f = S / q.step;
  const g0 = f === 1 ? q.t0 : Math.ceil(q.t0 / S) * S, sh = (g0 - q.t0) / q.step, day0 = Math.floor((from - g0 - 10800) / S), a = Math.max(0, day0), len = Math.min(Math.floor((q.t.length - sh) / f) - a, Math.ceil(((clear ?? from) + HORIZON - g0) / S) - a + 1);
  const down = (x) => Array.from({ length: len }, (_, i) => { const w = x.slice(sh + (a + i) * f, sh + (a + i + 1) * f).filter(fin); return w.length >= Math.ceil(f * .8) ? w.reduce((p, v) => p + v) / w.length : NaN; });
  const P = peers.map((p) => down(q.N[p])), y = down(q.N[k]), t0 = g0 + a * S, el = [], cl = [];
  for (let i = 0; i < len; i++) { const p = position(t0 + i * S + S / 2, set.lat, set.lon); el.push(p.el); cl.push(clearPoa(p.el, p.az, set.tilt ?? 20, set.azimuth ?? 180)); }
  let beam, kind = "brightness";
  if (q.global && q.diffuse) { const G = down(q.global), D = down(q.diffuse); beam = G.map((g, i) => (g > 20 ? Math.max(0, Math.min(1, 1 - D[i] / g)) : NaN)); kind = "measured"; }
  else { const m = P[0].map((_, i) => median(P.map((p) => p[i]))), kk = m.map((v, i) => v * 1000 / Math.max(cl[i], 20)), s = kk.filter((v, i) => fin(v) && el[i] > 20).sort((x, y2) => x - y2), top = s.length ? quantile(s, .95) : NaN; beam = kk.map((v) => Math.max(0, Math.min(1, v / top))); }
  // An averaged step that holds the clearing moment also holds later minutes. Leave it out, so nothing after the pause can count as evidence.
  if (clear !== null) y.forEach((_, i) => { const b = t0 + i * S; if (b < Math.ceil(clear / S) * S && b + S > clear) y[i] = NaN; });
  const s = buildSeries({ t0, step: S, P, y, beam, site, tz: set.tz, model });
  if (slow) { s.win = 4; s.need = 3; s.run = 2; s.lo = s.m.map((v) => .95 * v); s.hi = s.m.map((v) => 1.05 * v); }
  const ia = Math.round((from - q.t0) / q.step), ic = clear === null ? null : Math.round((clear - q.t0) / q.step), i0 = ic === null ? ia : Math.max(ia, ic - Math.max(8, Math.round(7200 / q.step))), iz = Math.min(q.t.length - 1, ic === null ? ia + Math.round(21600 / q.step) : ic + Math.max(6, Math.round(3600 / q.step))), ix = Array.from({ length: iz - i0 + 1 }, (_, i) => i0 + i);
  const m = ix.map((i) => median(peers.map((p) => q.N[p][i]))), val = (v) => (fin(v) ? v : null);
  if (clear === null) {   // no clearing time: believe it only if the circuit is still low in the last usable hour of the file
    const last = []; for (let i = q.t.length - 1; i >= 0 && last.length < Math.max(4, 3600 / q.step); i--) { const v = median(peers.map((p) => q.N[p][i])); if (v >= .2) last.push(q.N[k][i] / v); }   // a blank reading is not a low one
    s.ongoing = true; s.stillLow = last.length >= 4 && last.filter((v) => v <= .9).length >= last.length * .8;
  } else { const end = q.t.at(-1) + q.step; if (end < clear + HORIZON) s.ends = end; }
  return [{ id: "yours", site: "yours", siteInfo: site, evaluation: false, cap: q.cap[k], circuit: q.names[k], circuitName: `${q.names[k]}, compared with ${peers.map((p) => q.names[p]).join(", ")}`, peers: peers.map((p) => q.names[p]), tz: set.tz, step: q.step, from, t: ix.map((i) => q.t[i]), ratio: ix.map((i, j) => val(m[j] > .02 ? q.N[k][i] / m[j] : NaN)), kw: ix.map((i) => val(q.kw[k][i])), peer: m, peer_kw: m.map((v) => val(v * q.cap[k])),
    light: q.global ? { poa: ix.map((i) => val(q.global[i])) } : {}, pause: clear ?? q.t[iz], lightKind: kind, onlySimple: slow, scaling: q.scaled, flags: q.flags.map((x) => `${x.level === "cannot" ? "Not checked: " : ""}${x.text}`) }, s];
}
export { peersOf };
