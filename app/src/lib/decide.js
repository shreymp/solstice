// From a frozen plan to one of the outcomes in the brief. Nothing here is learned.
import { EXPLANATIONS, evidence, judge, OK_RATIO, plan } from "./policy.js";
const ok = Number.isFinite;
export const OUTCOMES = {
  recurred: { name: "Loss recurred", next: "Keep the case open. First check for known shade at this hour, then the inverter or combiner event log." },
  ongoing: { name: "Loss ongoing", next: "The loss never cleared. Keep the case open." },
  unverified: { name: "Recovery unverified", next: "Keep the case open until a fair retest is possible." },
  insufficient: { name: "Data insufficient", next: "Fix the limitation named here, then run the check again." },
  supported: { name: "Recovery supported", next: "Present to a person for review. This is not proof of a repair." },
};

/** Choose the retests. Reads the target only before s.now. */
export const choose = (s, method = "si") => { const p = plan(s, s.from, s.now, method); return s.ongoing ? { ...p, windows: [] } : p; };
/** First reading of a retest. Five of six are enough, so the half hour can begin one step before the search does; that step is not part of it. */
export const starts = (s, e) => { let a = e - (s.win ?? 6) + 1; while (s.t[a] < s.now) a++; return a; };

/** Read the target at the frozen windows, in date order, and stop at the first answer. */
export function decide(s, p, { evaluation = false } = {}) {
  if (s.ongoing && s.stillLow === false) return { outcome: "insufficient", reads: [], why: "No clearing time was entered, and the circuit was not clearly low in the last usable hour of the file. Enter when the loss seemed to clear." };
  if (s.ongoing) return { outcome: "ongoing", reads: [], why: "The circuit was still low at the end, so there is no recovery to check." };
  if (!p.ev.length) return { outcome: "insufficient", reads: [], why: "The alert window holds no 15 minutes of clear loss while the neighbors had usable output, so there is nothing to look for later." };
  const win = s.win ?? 6, need = s.need ?? 5;
  const floor = p.method === "si" ? (i) => s.lo[i] : (i) => OK_RATIO * s.m[i], reads = [];
  let good = 0, outcome = null, prev = null;
  for (const e of p.windows) {
    const from = starts(s, e), seen = s.y.slice(from, e + 1).filter(ok).length;
    const v = seen < need ? "missing" : judge(s, floor, p.q, e, win, need);
    // A loss that shows itself between two passing retests cancels the first pass.
    const between = prev !== null && p.method === "si" && evidence(s, s.t[prev] + 1, s.t[from]).length > 0;
    reads.push({ from, end: e, verdict: v, between }); prev = e;
    if (v === "low" || between) { outcome = "recurred"; break; }
    good = v === "back" ? good + 1 : 0;
    if (good === 2) { outcome = evaluation ? "supported" : "unverified"; break; }
  }
  const last = reads.at(-1);
  const why = outcome === "recurred" ? (last.verdict === "low" ? "At a retest able to show the original loss, the circuit was low again." : "The loss showed itself again between two retests.")
    : outcome === "supported" ? "Two retests on two days were able to show the original loss, and it was absent both times."
    : outcome === "unverified" ? "Two fair retests found no loss. A person decides what that means; CloudProbe never declares a repair."
    : !p.windows.length ? missing(s, p)
    : reads.some((r) => r.verdict === "missing") ? "The circuit's own readings are missing at the chosen time. The time stays as chosen, and no better-looking time replaces it."
    : reads.some((r) => r.verdict === "back") ? `One fair retest found no loss. A second one on another day is needed.${s.ends ? " Load a newer file to look for it." : ""}` : "The fair retests gave mixed readings, so they settle nothing.";
  // Two good retests on an uploaded file: the search is over and the call belongs to a person.
  return { outcome: outcome ?? "unverified", reads, why, ...(outcome === "unverified" && { next: "Show both readings to a person, who decides whether to close the case." }) };
}

/** Name the explanation that kept every window from qualifying. */
export function missing(s, p) {
  const usable = p.tests.filter((t, i) => s.good0[i] && s.t[i] >= s.now).length;
  if (s.ends) { const m = Math.max(0, Math.round((s.ends - s.now) / 60)), left = m < 120 ? `${m} minutes` : m < 2880 ? `${Math.round(m / 60)} hours` : `${Math.floor(m / 1440)} days`; return `Your file ends ${left} after the alert cleared, with no fair half hour in it. Keep the case open and load a newer file.`; }
  if (p.method !== "si") return "The neighbors never came back to the same power with the sun in the same place during the seven days.";
  if (!usable) return "The neighbors had no usable output after the alert.";
  const n = [0, 1, 2, 3].map((k) => p.tests.filter((t) => t[k]).length), k = n.indexOf(Math.min(...n));
  return `No half hour in seven days could test every explanation. The hardest was “${EXPLANATIONS[k].name.toLowerCase()}”, which could be tested in ${n[k]} of ${usable} usable intervals.`;
}
