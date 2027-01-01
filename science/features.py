"""Causal features shared by training and the app. app/src/lib/features.js mirrors this file (parity tested).

Rows are intervals labelled by their start. Every feature at time t uses peers and environment at t or earlier.
The target circuit never enters a feature.
"""
import numpy as np, pandas as pd
from solar import clear_poa, cos_incidence, position

# Chosen on tuning days: dropping sun angle, temperature and hardware features improved transfer between sites.
B_FEATURES = ["m", "iqr", "lo", "hi", "d5", "d10", "d15", "sd30", "rng30"]
ALL_FEATURES = B_FEATURES + ["n_peers", "el", "cosi", "k", "headroom", "t_amb", "wind"]
MIN_PEER, MIN_EL, MIN_PEERS = 0.05, 5.0, 3


def peers_of(i, n, count=8):
    """Up to `count` circuits nearest by number, target excluded. Ties go to the lower number."""
    return sorted(sorted((j for j in range(n) if j != i), key=lambda j: (abs(j - i), j))[:count])


def sun(index, site, step_min):
    s = index.as_unit("s").astype("int64").to_numpy() + step_min * 30  # middle of the interval
    el, az = position(s, site["lat"], site["lon"])
    ci = cos_incidence(el, az, site["tilt"], site["azimuth"] if site["azimuth"] is not None else 180)
    return el, az, ci, clear_poa(el, ci)


def peer_table(P, peers, site, env, step_min=5):
    """P: DataFrame of normalized power on a complete regular grid. Returns the feature frame for one target."""
    X = P.to_numpy(float)[:, peers]
    n = np.isfinite(X).sum(1)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            q = np.nanquantile(X, [0.25, 0.5, 0.75], axis=1)
            lo, hi = np.nanmin(X, 1), np.nanmax(X, 1)
    m = pd.Series(np.where(n >= MIN_PEERS, q[1], np.nan), P.index)
    lag = lambda mins: m.shift(round(mins / step_min))
    w = m.rolling(round(30 / step_min) + 1, min_periods=max(3, round(20 / step_min)))
    el, az, ci, cl = env["el"], env["az"], env["cosi"], env["clear"]
    f = pd.DataFrame({
        "m": m, "iqr": q[2] - q[0], "lo": lo - m, "hi": hi - m, "n_peers": n.astype(float),
        "d5": m - lag(5), "d10": m - lag(10), "d15": m - lag(15), "sd30": w.std(ddof=0), "rng30": w.max() - w.min(),
        "el": el, "cosi": ci, "k": m * 1000 / np.maximum(cl, 20), "headroom": m * site["dcac"],
        "t_amb": env["t_amb"], "wind": env["wind"]}, index=P.index)
    return f


def eligible(f):
    return (f.el > MIN_EL) & (f.m > MIN_PEER) & (f.n_peers >= MIN_PEERS)


def daily_ratio(y, m, day):
    """Median target/peer ratio in moderate light. Used only to screen labels and report strata, never as a feature."""
    k = (m > 0.13) & (m < 0.5) & np.isfinite(y)
    r = pd.Series(np.where(k, y / np.maximum(m, 1e-6), np.nan)).groupby(day).agg(["median", "count"])
    return r["median"].where(r["count"] >= 6)
