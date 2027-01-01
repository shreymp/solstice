"""Strictly causal detection features. Row k uses rows <= k only, and app/src/v6/lib/detect.js mirrors `past_bias`, `neighbour` and `electrical`.

neighbour(f)   5-minute stream judged against its neighbours. electrical(f)   10-second stream with voltage and current of a second string.
A NaN score means "cannot judge" (abstain), never "fine". Run this file to build the stream cache
(optional inverter numbers as arguments: `for k in 0 1 2 3; do ... detect_features.py $(seq $k 4 23) & done; wait`).
"""
import sys, warnings
import numpy as np, pandas as pd
from common import ROOT, WORK, peers_of, site, stream
warnings.filterwarnings("ignore")
CACHE = WORK / "detect"
DAY = 86400
# Band where a proportional loss shows: under 10% the ratio is noise, over 80% of rating the inverter limit hides one lost string.
LO, HI, SPREAD, STOP = .10, .80, .25, .05   # under STOP of its neighbours an inverter is stopped: a separate, obvious state
STRONG = 600.                                       # W/m2. Below this UTFPR string 1 and string 2 disagree with no fault (unlabelled shade)
CLASSIFIER = ["med3", "med12", "med36", "med72", "low12", "iqr36", "slope72", "spread12", "swing12", "vself12", "lowdays7", "light", "ref"]
MODEL_B = ["b_gap12", "b_z12"]


def seconds(index):
    return index.as_unit("s").asi8.astype(float) if isinstance(index, pd.DatetimeIndex) else index.to_numpy(float)


def past_bias(t, r, ok, blocks=30, cap=.06, least=12, start=1.):
    """Median ratio of the last `blocks` finished 24 h blocks that looked normal (within `cap` of 1). `start` until three exist.
    Abnormal blocks never enter, so a long loss cannot teach the detector that the loss is normal."""
    b = np.floor(t / DAY).astype(int); b -= b[0]; g = pd.Series(np.where(ok, r, np.nan)).groupby(b); m = g.median().where(g.count() >= least).reindex(range(b[-1] + 1)).to_numpy()
    out, good = np.full(len(m), float(start)), []
    for k, v in enumerate(m):
        if len(good) >= 3: out[k] = np.median(good[-blocks:])
        if abs(v - 1) <= cap: good.append(v)
    return out[b], m, b


def neighbour(f, bias=False, guard=True, stops=False):
    """Eligible rows only. `e` is the shortfall against the neighbour median. bias=True judges against this device's own usual share: it did not help on fit data, so it is off."""
    t, y, ref = seconds(f.index), f.y.to_numpy(float), f.ref.to_numpy(float); r = y / np.where(ref > 0, ref, np.nan)
    ok = np.isfinite(r) & (ref >= LO) & (ref <= HI); s = f.spread.to_numpy(float) / np.where(ref > 0, ref, np.nan)
    if not stops: ok &= r > STOP                    # a trip at breakfast must not look like a missing string at noon
    if guard: ok &= ~(s > SPREAD)                   # neighbours disagree with each other: no yardstick
    b, m, blk = past_bias(t, r, ok); b = b if bias else np.ones(len(t)); e = pd.Series(np.clip(1 - r / b, -.5, 1)[ok]); R = pd.Series(ref[ok]); x = pd.DataFrame(index=f.index[ok])
    x["t"], x["bias"], x["e"] = t[ok], b[ok], e.to_numpy()
    for k in (3, 12, 36, 72): x[f"med{k}"] = e.rolling(k).median().to_numpy()
    x["low12"] = (e > .05).astype(float).rolling(12).mean().to_numpy(); q = e.rolling(36); x["iqr36"] = (q.quantile(.75) - q.quantile(.25)).to_numpy()
    x["slope72"] = (e.rolling(72).cov(R) / R.rolling(72).var().clip(lower=1e-4)).to_numpy()   # does the loss grow with output?
    x["spread12"] = pd.Series(s[ok]).rolling(12).median().to_numpy(); x["swing12"] = (pd.Series(ref).diff(3).abs() / ref)[ok].rolling(12).median().to_numpy()
    v = f.v.to_numpy(float); g = pd.Series(np.where(ok, v, np.nan)).groupby(blk).median().reindex(range(blk[-1] + 1)); vb = g.shift(1).rolling(30, min_periods=3).median().to_numpy()[blk]
    x["vself12"] = pd.Series(np.clip(v / np.where(vb > 50, vb, np.nan) - 1, -1, 1)[ok]).rolling(12, min_periods=6).median().to_numpy()   # voltage against its own past only: y/v would rebuild the label channel
    lowday = pd.Series((m < .95).astype(float)).shift(1).rolling(7, min_periods=1).sum().fillna(0).to_numpy(); x["lowdays7"] = lowday[blk][ok]   # bounded, so it cannot count time since the start
    for c in ("light", "ref", "el", "az", "t_mod"): x[c] = f[c].to_numpy(float)[ok]
    if "b_mid" in f:
        gap = (f.b_mid.to_numpy() - y)[ok]; x["b_gap12"] = pd.Series(gap / ref[ok]).rolling(12).median().to_numpy(); x["b_z12"] = pd.Series(gap / f.b_width.to_numpy()[ok]).rolling(12).median().to_numpy()
    return x


def electrical(f, window=18, strong=STRONG, cal=None):
    """Voltage and current shares of the other string, against their own past. state: 0 judged, 1 weak light, 2 missing, 3 reference dead, 4 both dead."""
    t = seconds(f.index); v, i, vr, ir, light = (f[c].to_numpy(float) for c in ("v", "i", "v_ref", "i_ref", "light"))
    full = np.isfinite(v) & np.isfinite(i) & np.isfinite(vr) & np.isfinite(ir) & np.isfinite(light); lit = full & (light >= strong)
    dead_ref, dead = ir < .5, i < .5                # A. In strong light a working string makes about 6 to 9 A here
    state = np.where(~full, 2, np.where(~lit, 1, np.where(dead_ref & dead, 4, np.where(dead_ref, 3, 0)))); ok = state == 0
    rv, ri = np.where(ok, v / np.where(vr > 0, vr, np.nan), np.nan), np.where(ok, i / np.where(ir > 0, ir, np.nan), np.nan); x = pd.DataFrame(dict(t=t, state=state), index=f.index)
    for name, r in (("v", rv), ("i", ri)):
        b, _, _ = past_bias(t, r, ok & np.isfinite(r), least=60, start=(cal or {}).get(name, 1.)); x[f"b{name}"] = b; x[f"d{name}"] = (1 - pd.Series(r / b).rolling(window, min_periods=window * 2 // 3).median()).to_numpy()
    x["dp"] = 1 - (1 - x.dv) * (1 - x.di)
    x.loc[~ok, ["dv", "di", "dp"]] = np.nan         # never carry an old reading into a moment that cannot be judged
    return x


def build(u):
    from features import B_FEATURES, peer_table
    import joblib, model_b
    P, env, s, _, _ = site("ca_2107"); f = stream("ca_2107", u); g = peer_table(P, peers_of(u, 24), s, env); k = ((g.m > .05) & (g.el > 5)).to_numpy()
    # Raw quantiles, not widened: the conformal factor was calibrated on later California days, inside the score period.
    p = model_b.predict(joblib.load(ROOT / "models/model_b_pooled.joblib")["models"], g[k][B_FEATURES]); f["b_mid"] = np.nan; f["b_width"] = np.nan
    f.loc[k, "b_mid"], f.loc[k, "b_width"] = p[:, 1], np.maximum(p[:, 2] - p[:, 0], .004); f["day"] = f.day.astype(str); f.to_parquet(CACHE / f"ca_{u:02d}.parquet")


def ca(u):
    return pd.read_parquet(CACHE / f"ca_{u:02d}.parquet")


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    for u in map(int, sys.argv[1:] or range(24)): build(u)
