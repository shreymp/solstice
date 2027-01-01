"""Does the peer-spread guard earn its place? Like windows only: 36 readings with and without it, 72 readings with and without it.

Two different things are tested apart. Spread: the neighbours disagree with EACH OTHER at one moment (the shipped guard, 0.25 of their median).
Swing: the neighbours' median moves by more than 0.25 of itself in 15 minutes, as under passing cloud. The same 0.25 was taken over, fixed before the first run and never tuned.
Limits come from the other folds before June 2021 at 0.01 false alarms a day. Fit numbers are the test. Score-period numbers are post hoc and descriptive: nothing is chosen from them.
usage: map_guard.py -> results/v6_1/visibility/guard.json
"""
import numpy as np, pandas as pd
import common as C
import eval_metrics as E, eval_score as S
from detect_features import SPREAD, ca, neighbour
from detect_rules import labels, matched

TARGET, ARMS = .01, dict(spread_guard=(True, False), no_guard=(False, False), swing_guard=(False, True), both_guards=(True, True))


def steady(f):
    """Neighbour median moved by no more than SPREAD of itself in 15 minutes. Past readings only."""
    return ~(f.ref.diff(3).abs() / f.ref > SPREAD)


def scores(f, spread, swing):
    x = neighbour(f.assign(ref=f.ref.where(steady(f))) if swing else f, guard=spread); return {w: (x.t.to_numpy(), x[f"med{w}"].to_numpy()) for w in (36, 72)}


def main():
    healthy, ep = labels(); A = {}
    for u in range(24): f = ca(u); A[u] = {a: scores(f, *k) for a, k in ARMS.items()}
    late, _, K, groups = S.ca_world(); start = {u: [pd.Timestamp(e["start"], tz=S.TZ).timestamp() for e in late if e["unit"] == u] for u in range(24)}; fit, W = {}, {}
    for a in ARMS:
        for w in (36, 72):
            r = matched(lambda k, u: A[u][a][w], healthy, ep, f"{a} {w}", [], targets=(TARGET,))[f"fa{TARGET}"]; fit[f"{a}, {w} readings"] = {**r, "readings_judged": int(sum(len(A[u][a][w][0]) for u in A))}
            W[f"{a}, {w} readings"] = E.score_ca({u: S.thin(t[s >= r["thresholds"][u % 4]] + 300, start[u]) for u, (t, s) in ((u, A[u][a][w]) for u in A)}, late, K)
    pairs = [(f"spread_guard, {w} readings", f"{b}, {w} readings") for w in (36, 72) for b in ("no_guard", "swing_guard", "both_guards")]
    out = dict(question="Is the peer-spread guard needed, at the same window length?", limits=dict(spread=SPREAD, swing=SPREAD, false_alarm_target=TARGET), windows_compared="36 with 36, 72 with 72", fit_period=fit,
               score_period_post_hoc=dict(note="Descriptive. Looked at after every score was known. No setting is chosen from it.", methods={k: E.summary(*w) for k, w in W.items()}, paired={f"{a} minus {b}": E.compare(W[a], W[b], groups) for a, b in pairs}))
    C.save(C.OUT / "visibility/guard.json", out)
    for k, r in fit.items(): m = out["score_period_post_hoc"]["methods"][k]; print(f"{k:28s} fit: {r['false_alarms']:4d} false, {r['detected']}/{r['episodes']}, median {r['median_delay_h']:.2f} h, capped mean {r['mean_capped_h']:.2f} h | later, post hoc: {m['false_alarms']:3d} false, {m['detected_7d']}/{m['episodes']}, median {24 * m['median_delay_days_missed_as_14']:.2f} h")
    for k, p in out["score_period_post_hoc"]["paired"].items(): print(k, "false/day", p["false_rate_difference"]["value"], p["false_rate_difference"]["ci95"], "delay days", p["median_delay_difference_days"]["value"], p["median_delay_difference_days"]["ci95"])


if __name__ == "__main__": main()
