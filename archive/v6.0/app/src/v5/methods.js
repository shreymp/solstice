// The v5 methods, in one place for the browser, the evaluator and the tests. Nothing here reads a label.
import { choose } from "../lib/decide.js";
import { appSeries, controlPlan, controlSeries, fixedBand } from "../v4/study.js";
import { facts, lossSeen, retests, RULES, watch } from "./engine.js";

export const NEAR = [1, 2, 3, 5], POWER = [0.05, 0.1, 0.2], BANDS = [0.05, 0.1, 0.15, 0.2], WAITS = [1, 2, 3], EXPOSURE = [60, 120, 300, 600, 900], PLAIN = [0, 1, 2, 3, 4, 5, 6];
export const ADD = [["", {}], ...WAITS.map((w) => [`+w${w}`, { wait: w }]), ...EXPOSURE.map((e) => [`+e${e}`, { minutes: e, days: 2 }])];
export const SELECTORS = ["learned", ...BANDS.map((b) => `fixed${b}`), ...NEAR.flatMap((n) => POWER.map((p) => `match${n}_${p}`))];
export const parseName = (name) => { const [sel, add] = name.split("+"), ask = {}; if (add?.[0] === "w") ask.wait = +add.slice(1); if (add?.[0] === "e") Object.assign(ask, { minutes: +add.slice(1), days: 2 }); if (sel[0] === "W" || sel === "E") { if (sel[0] === "W") ask.wait = +sel.slice(1); return { sel: null, ask }; } return { sel, ask }; };

/** Everything one episode needs, built lazily: the model file is read only if the learned range is asked for. */
export function bench(inp, model, { rules = RULES, wide = null, past = null } = {}) {
  const base = controlSeries(inp), F = facts(base, rules, wide), cache = {}; let lossy;
  const series = (sel) => (sel === "learned" ? (cache.learned ??= appSeries(inp, model)) : sel.startsWith("fixed") ? (cache[sel] ??= fixedBand(base, +sel.slice(5))) : base);
  const planOf = (sel) => (cache["p:" + sel] ??= sel.startsWith("match") ? controlPlan(base, ...sel.slice(5).split("_").map(Number)) : choose(series(sel), "si"));
  const rt = (sel, passes) => (cache[`r:${sel}:${passes}`] ??= retests(series(sel), planOf(sel), passes));
  const run = (name, { check = true, passes = 2, loss = false, hold = 0, trace = false } = {}) => {
    const { sel, ask } = parseName(name);
    return watch(sel ? series(sel) : base, F, { ...ask, hold, rt: sel ? rt(sel, passes) : null }, { check, past, loss: loss ? (lossy ??= lossSeen(base)) : null, trace });
  };
  return { base, F, series, planOf, rt, run };
}

/**
 * The adopted rule. It asks what the original loss was, because the two kinds hide in different ways.
 *   stop     output fell to nothing. It can come back at any time, so time without another stop is the evidence: a five-day watch.
 *   partial  output was low. It hides in the wrong light, so the light is the evidence: two fair retests with the learned range.
 * Both parts were chosen under docs/V5_PROTOCOL.md. Joining them by loss type was decided after the results were seen, and is untested elsewhere.
 */
export const ADOPTED = { stop: "W5", partial: "learned" };
export const kindOf = (F) => (F.stop.slice(F.f0, F.c0).some(Boolean) ? "stop" : "partial");
export const adopted = (b, o) => b.run(ADOPTED[kindOf(b.F)], o);
