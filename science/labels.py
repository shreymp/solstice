"""Condition labels used only for evaluation. None of them ever reaches a model or the retest selector.

ca    one string of six missing, read from DAILY DC-current ratios (a different sensor from the AC power being judged)
shade NIST Canopy, building shadow documented by NIST TN 1896; the label is the same loss returning at the same sun position
re    La Reunion trials, exact start and end written by the experimenters
"""
import numpy as np, pandas as pd


def ca_daily(d):
    """Daily median DC-current ratio of each inverter to the median of all inverters, moderate light only."""
    n = 24
    I = d[[f"idc{i}" for i in range(1, n + 1)]].to_numpy(float)
    med = np.nanmedian(I, axis=1)
    k = (med > 8) & (med < 45)
    day = pd.Index(d.index.tz_convert("America/Los_Angeles").date)
    R = pd.DataFrame(np.where(k[:, None], I / np.maximum(med, 1e-6)[:, None], np.nan), columns=range(1, n + 1))
    g = R.groupby(np.asarray(day))
    return g.median().where(g.count() >= 6)


def ca_episodes(r, lo=.80, hi=.87, healthy=.96, min_days=8):
    """Runs of days at the 5/6 level, with a healthy run of 3 days before. `restored` = first of 3 healthy days after."""
    out = []
    for c in r:
        s = r[c].dropna()
        low, ok = s.between(lo, hi).to_numpy(), (s >= healthy).to_numpy()
        i = 0
        while i < len(s):
            if low[i] and i >= 3 and ok[i - 3:i].all():
                j = i
                while j + 1 < len(s) and low[j + 1]:
                    j += 1
                rest = s.index[j + 1] if j + 3 < len(s) and ok[j + 1:j + 4].all() else None
                if j - i + 1 >= min_days:
                    out.append(dict(circuit=c, start=s.index[i], end=s.index[j], days=j - i + 1, restored=rest, level=float(s.iloc[i:j + 1].median())))
                i = j
            i += 1
    return pd.DataFrame(out)


def re_episodes(f):
    """Continuous runs of one trial code (1 minute series); runs separated by under 3 h are joined."""
    x = f.dropna(); x = x[x > 0]
    b = (x.diff() != 0) | (x.index.to_series().diff() > pd.Timedelta("3h"))
    g = x.groupby(b.cumsum())
    return pd.DataFrame({"code": g.first(), "start": g.apply(lambda s: s.index[0]), "end": g.apply(lambda s: s.index[-1]), "minutes": g.size()})
