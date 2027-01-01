// CloudProbe v5 recovery watch. EXPERIMENTAL and separate: policy-3, Model B and the v4 study are called, never changed.
// One stop alert goes in as a series. What comes out is a dated ledger and one of three recommendations for a person:
//   close  the evidence asked for arrived and nothing contradicted it     hold  a person should look: here is why     wait  still undecided at day 7
// The walk goes forward one interval at a time. At decision index d it has read intervals before d and nothing else. docs/V5_METHODS.md
import { decide, starts } from "../lib/decide.js";
import { evidence, judge, OK_RATIO } from "../lib/policy.js";

export const VERSION = "v5-watch-1", DAY = 288, HORIZON = 7 * DAY;
export const RULES = { stopLevel: 0.02, stopPeer: 0.3, stopRun: 3, docRatio: 0.8, docPeer: 0.3, docRun: 6, normalRatio: 0.95, normalPeer: 0.2, coverage: 0.8, histDays: 30, passes: 2 };
const ok = Number.isFinite, median = (a) => { const b = a.filter(ok).sort((x, y) => x - y), h = b.length >> 1; return b.length ? (b.length % 2 ? b[h] : (b[h - 1] + b[h]) / 2) : NaN; };

/** Facts every method shares, from raw readings. `ref` is the neighbour median, or the wider site reference when one is given. */
export function facts(s, R = RULES, wide = null) {
  const ref = s.m.map((m, i) => (wide && ok(wide[i]) ? Math.max(ok(m) ? m : -1, wide[i]) : m));
  const low = s.y.map((y, i) => ok(y) && ok(ref[i]) && y < R.stopLevel && ref[i] >= R.stopPeer), c0 = s.t.findIndex((t) => t >= s.now), f0 = s.t.findIndex((t) => t >= s.from);
  const stop = []; for (let i = 0, k = 0; i < low.length; i++) { k = low[i] ? k + 1 : 0; stop.push(k === R.stopRun); }
  let doc = Infinity; for (let i = f0, k = 0; i < s.t.length; i++) { k = ok(s.y[i]) && ok(s.m[i]) && s.m[i] >= R.docPeer && s.y[i] >= R.docRatio * s.m[i] ? k + 1 : 0; if (k === R.docRun) { doc = i + 1; break; } }
  const level = median(s.m.slice(f0, f0 + R.stopRun));   // how hard the neighbours were working when it first stopped
  return { R, low, stop, doc, c0, f0, level, end: Math.min(s.t.length, c0 + HORIZON), demanding: s.m.map((m, i) => i >= c0 && s.good0[i] && m >= level) };
}

/** What a retest method says, using the frozen verdict. passes: how many good retests are needed (2 in the frozen rule). */
export function retests(s, p, passes = 2) {
  const r = decide(s, p, { evaluation: true }), win = s.win ?? 6, need = s.need ?? 5, floor = p.method === "si" ? (i) => s.lo[i] : (i) => OK_RATIO * s.m[i];
  const all = p.windows.map((e) => { const from = starts(s, e); return { from, end: e, verdict: s.y.slice(from, e + 1).filter(ok).length < need ? "missing" : judge(s, floor, p.q, e, win, need) }; });
  const first = passes === 1 ? r.reads.find((x) => x.verdict === "back" && !x.between) : null, fail = r.outcome === "recurred" ? r.reads.at(-1) : null;
  const pass = first ? first.end + 1 : r.outcome === "supported" && passes === 2 ? r.reads.at(-1).end + 1 : Infinity;
  return { outcome: r.outcome, why: r.why, all, pass, fail: fail && !(first && first.end < fail.end) ? fail.end + 1 : Infinity, failKind: fail?.between && fail.verdict !== "low" ? "between" : "low" };
}

/** Distinct earlier episodes whose documented return was already complete at `now`. `past` rows: { alert, doc } in unix seconds. */
export function history(past, now, days = RULES.histDays) {
  const known = (past ?? []).filter((e) => ok(e.doc) && e.doc <= now), recent = known.filter((e) => e.doc > now - days * 86400);
  return { recent: recent.length, last: known.length ? Math.max(...known.map((e) => e.doc)) : null, known: known.length > 0 };
}

/**
 * The watch. ask: { rt: retests() or null, wait: days, minutes, days, hold: earlier episodes that send it straight to a person }.
 * check: false leaves the stop check out (the v4 behaviour, for comparison only). loss: also hold on a visible partial loss (evidence indices).
 */
export function watch(s, F, ask, { check = true, past = null, loss = null, trace = false } = {}) {
  const { R, c0, end } = F, L = [], at = (i) => s.t[0] + i * s.step, log = (i, kind, more) => { if (trace) L.push({ t: at(i), kind, ...more }); };
  const need = ask.minutes ?? 0, needDays = need ? (ask.days ?? 2) : 0, per = s.step / 60, spent = new Set(), rt = ask.rt ?? null, rtAll = rt?.all ?? [];
  let got = 0, strong = 0, seen = 0, normal = 0, from = rt ? rt.pass : c0, gap = 0, longest = 0, blind = 0;
  const wait = (ask.wait ?? 0) * DAY, look = !rt && !need ? true : wait > 0;    // a plain watch, or an extra wait, ends with three normal readings
  const done = (action, i, code, more = {}) => { log(i, action, { code }); return { action, index: i, t: at(i), code, exposure: { need, got, days: spent.size, needDays, level: F.level }, coverage: { strong, seen, share: strong ? seen / strong : null, longestGapMin: longest * per, blindMin: blind * per }, ledger: L, ...more }; };
  log(c0, "clear"); if (F.doc <= c0) log(F.doc, "return");
  if (ask.hold) { const H = history(past, s.now, R.histDays); if (H.recent >= ask.hold) return done("hold", c0, "history", { history: H }); }
  const evAt = loss ? new Set(loss) : null;
  for (let d = c0; d <= end; d++) {
    const i = d - 1;                                             // the newest reading available at decision index d
    if (d > c0) {
      const m = s.m[i], y = s.y[i], sun = s.el[i] > 5;
      if (F.doc === d) log(d, "return");
      if (sun && ok(m) && m >= R.stopPeer) { strong++; if (ok(y)) { seen++; gap = 0; } else longest = Math.max(longest, ++gap); }
      if (sun && !ok(m)) blind++;
      if (F.stop[i]) { log(d, "stop", { after: d - c0 }); if (check) return done("hold", d, "stopped"); }
      if (evAt?.has(i)) return done("hold", d, "loss");
      for (const w of rtAll) if (w.end + 1 === d) { log(d, "retest", { verdict: w.verdict, from: at(w.from) }); if (w.verdict === "low" && (check || d <= rt.pass)) return done("hold", d, "retest-low"); }
      if (rt && rt.fail === d) return done("hold", d, rt.failKind === "between" ? "loss-between" : "retest-low");
      if (F.demanding[i] && ok(y) && y >= R.docRatio * m) { got += per; spent.add(s.day[i]); if (need && got - per < need && got >= need) log(d, "exposure", { minutes: got, days: spent.size }); }
      normal = d - 1 >= from + wait && ok(y) && ok(m) && m >= R.normalPeer && y >= R.normalRatio * m ? normal + 1 : 0;
    }
    if (d < from + wait || (look && normal < 3) || got < need || spent.size < needDays) continue;
    if (check && (F.doc > d || (d > c0 && F.low[i]) || (strong && seen / strong < R.coverage))) continue;
    return done("close", d, "met");
  }
  const code = rt && rt.pass > end ? (rtAll.length ? "no-two-passes" : "no-window") : F.doc > end ? "no-return" : got < need || spent.size < needDays ? "not-exposed" : strong && seen / strong < R.coverage ? "gaps" : "not-normal";
  return done("wait", end, code);
}

/** First moment a partial loss (10% low for 15 minutes) is visible after `now`, for methods without the frozen between-retest check. */
export const lossSeen = (s) => { const e = evidence(s, s.now, s.now + HORIZON * s.step).map((x) => x.i), out = []; for (let k = 2; k < e.length; k++) if (e[k] - e[k - 2] === 2 && !(k > 2 && e[k - 3] === e[k] - 3)) out.push(e[k]); return out; };

export const REASONS = {
  met: ["Ready for a person to close", "Everything this method asks for has been seen, and no stop came in between."],
  stopped: ["Stopped again during the watch", "Another full stop was recorded after the alert seemed to clear. Good retests do not cancel it."],
  "retest-low": ["Low again at a fair retest", "At a time able to show the original loss, output was low again."],
  "loss-between": ["Loss seen between two retests", "Both looks passed, but the loss showed itself in between."],
  loss: ["Loss seen during the watch", "Output was clearly low for 15 minutes after the alert seemed to clear."],
  history: ["This inverter keeps stopping", "It has stopped and returned several times in the last 30 days. Passing tests will not settle that."],
  "no-two-passes": ["Two fair passes were not reached", "The retests in seven days did not give two good answers."],
  "no-window": ["No fair time to test", "In seven days there was no half hour that could have shown the original loss."],
  "no-return": ["No clear return to normal output", "The alert cleared, but 30 minutes of normal output in strong light were never recorded."],
  "not-exposed": ["Not tested hard enough yet", "It has not yet run long enough at the output level where it first stopped."],
  gaps: ["Too many missing readings", "Too much of the strong-light time went unread. Missing readings are not good news."],
  "not-normal": ["Never quite normal", "It did not reach three normal readings in a row before day 7."],
};

/** What is known at decision index d, for the screen. Reads intervals before d only. */
export function progress(s, F, d, windowsRead = []) {
  const { R, c0 } = F, days = new Set(); let demanding = 0, credited = 0, strong = 0, seen = 0, stops = 0;
  for (let i = c0; i < d; i++) {
    if (F.stop[i]) stops++;
    if (s.el[i] > 5 && ok(s.m[i]) && s.m[i] >= R.stopPeer) { strong++; if (ok(s.y[i])) seen++; }
    if (F.demanding[i]) { demanding++; if (ok(s.y[i]) && s.y[i] >= R.docRatio * s.m[i]) { credited++; days.add(s.day[i]); } }
  }
  const reads = windowsRead.filter((w) => w.end < d), per = s.step / 60;
  return { returned: F.doc <= d, stops, hours: ((d - c0) * s.step) / 3600, demandingMin: demanding * per, creditedMin: credited * per, creditedDays: days.size, unread: strong - seen, strong, passed: reads.filter((w) => w.verdict === "back").length, low: reads.filter((w) => w.verdict === "low").length, reads };
}
