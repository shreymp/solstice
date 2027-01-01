"""Challenge 1. Every simple rival on one footing. Per inverter and setting: fit-period and score-period false alarms, alarms and delays. Settings are chosen later, on fit data only.
Families: trailing median (window x limit), exponential average (half-life x limit), CUSUM (allowance k x limit h) with three ceilings, each with the rule's own reading gate and, for CUSUM, the gate the project gave it.
usage: challenge_rivals.py        -> data/work/v6_1/challenge/grid_XX.pkl   (unit numbers as arguments, so that several can run side by side)"""
import pickle, sys
import numpy as np, pandas as pd
from challenge_base import *
KS, HL = (12, 24, 36, 48, 72, 96, 144, 216), (6, 12, 24, 36, 48, 72, 108); LIM = np.round(np.arange(.02, .2001, .002), 4); DRIFT = (.02, .03, .04, .05, .06, .07, .08, .09, .10, .11, .12); H = np.geomspace(.1, 40, 100)


def stats(t, hot, u, K, L):
    """t: start of each reading. Decision time is t + 300 s."""
    e = t[hot] + 300; a = latched(e); d = local_date(a - 1) if len(a) else pd.DatetimeIndex([]); k = K[u].reindex(d).to_numpy() if len(a) else np.array([]); fit, sc = d < FIT_LABEL_END, (d >= S0) & (d <= S1); delay = {}
    for x in L:
        if x["unit"] != u or x["split"] not in ("fit", "score") or (x["split"] == "score" and x["level"] != "5/6"): continue
        z, src = local_midnight(x["start"]), e if x["split"] == "score" else a      # the score reads every over-limit moment, the fit criterion read latched alarms: as the project did
        stop = min(local_midnight(x["end"] + pd.Timedelta("1D")), z + 14 * DAY) if x["split"] == "score" else z + 7 * DAY; j = np.searchsorted(src, z, "right"); delay[x["id"]] = (src[j] - z) / 3600 if j < len(src) and src[j] <= stop else np.inf
    return dict(fit_fa=int((k[fit] == "healthy").sum()), fa=int((k[sc] == "healthy").sum()), alarms=int(sc.sum()), unknown=int((k[sc] == "unknown").sum()), delay=delay)


def cusum(x, k, h, restart=False):
    """One pass over time, all (k, h) pairs at once. The ceiling is h itself, so the sum falls below the limit at the first good reading after a loss: no ringing.
    restart: the textbook form instead, the sum goes back to zero after each signal. Added after the first results, to check that the ceiling is not a trick."""
    k, h = np.meshgrid(np.float32(k), np.float32(h), indexing="ij"); s = np.zeros_like(k); hot = np.empty((len(x), *k.shape), bool)
    for i, v in enumerate(np.clip(x, -.3, .3).astype("f4")): s += v - k; np.maximum(s, 0, out=s); np.minimum(s, h, out=s); hot[i] = s >= h - 1e-6; s[hot[i]] *= not restart
    return hot


def one(u):
    _, _, K, L = pickle.load(open(TMP / "labels.pkl", "rb")); f = pd.read_parquet(TMP / f"u{u:02d}.parquet"); R = {}
    for gate, (k, q) in dict(rule=usable(f), wide=usable(f, hi=9, guard=False)).items():
        t, x = f.t.to_numpy()[k], 1 - q[k]; e = pd.Series(np.clip(x, -.5, 1)); go = lambda name, hot: R.__setitem__(name, stats(t, hot, u, K, L))
        if gate == "rule":
            for w in KS: m = e.rolling(w).median().to_numpy(); [go(("median", w, v), m >= v) for v in LIM]
            for w in HL: m = e.ewm(halflife=w).mean().to_numpy(); [go(("ewma", w, v), m >= v) for v in LIM]
        for name, cap in (("cusum cap20", 20.), ("cusum uncapped", 1e9)):
            for d in DRIFT:
                z = np.clip(x, -.3, .3) - d; s = np.empty(len(z)); c = 0.
                for i, v in enumerate(z.tolist()): c = min(cap, max(0., c + v)); s[i] = c
                [go((f"{name}, {gate} gate", d, h), s >= h) for h in H if h <= cap]
        for name, again in (("cusum cap=h", False), ("cusum restart", True)):
            hot = cusum(x, DRIFT, H, again); [go((f"{name}, {gate} gate", d, h), hot[:, i, j]) for i, d in enumerate(DRIFT) for j, h in enumerate(H)]
    pickle.dump(R, open(TMP / f"grid_{u:02d}.pkl", "wb")); return u


if __name__ == "__main__":
    x = np.r_[np.zeros(50), np.full(50, .165)]; assert cusum(x, [.05], [1.15])[:, 0, 0].argmax() == 59, "0.115 a reading must reach 1.15 at the tenth low reading"
    for u in map(int, sys.argv[1:] or range(N)): print("done", one(u), flush=True)
