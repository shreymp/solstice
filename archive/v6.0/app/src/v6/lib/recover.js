// v6 recovery watch: v5's dated walk with v6 windows, a loss check that never sleeps, and an honest "cannot judge". EXPERIMENTAL.
// At any decision index it has read earlier intervals only. It never says a repair happened: "clear" means a person may review closing. docs/V6_OBSERVABILITY.md
import { facts, lossSeen, REASONS, retests, watch } from "../../v5/engine.js";
import { dark, SUN, toSeries } from "./visibility.js";

export const VERSION = "v6-recover-1", ACTION = { close: "clear", hold: "hold", wait: "wait" }, MAX_DARK = 0.2;

/** plan: what pickRetest returned for the same series. opts: lossWatch and passes exist for the study's part-removed runs. */
export function recover(series, plan, opts = {}) {
  const s = toSeries(series, opts), F = facts(s), loss = opts.lossWatch === false ? null : lossSeen({ ...s, lo: s.lo.map(() => Infinity) });
  // A partial loss hides in the wrong light, so it needs fair looks. A case of stops only needs time without another stop.
  const route = plan.plan.ev.length ? "retest" : "stop-watch", ask = route === "retest" ? { rt: retests(s, plan.plan, opts.passes ?? 2) } : { wait: 5 };
  const r = watch(s, F, ask, { loss, trace: true }), off = dark(s); let up = 0, out = 0;
  for (let i = F.f0; i < r.index; i++) if (s.el[i] > SUN) { up++; out += off[i]; }
  const blind = r.action !== "hold" && out > MAX_DARK * up, end = (code, title, why) => ({ action: blind ? "abstain" : ACTION[r.action], at: r.t, index: r.index, code, reason: `${title}. ${why}`, route, log: r.ledger });
  return blind ? end("common_cause", "Cannot judge", "The neighbours were dark or missing for more than a fifth of the time the sun was up. A shared outage or a logger gap looks the same from here") : end(r.code, ...REASONS[r.code]);
}
