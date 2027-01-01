"""Load prepared tables as normalized 5 minute grids."""
import pathlib
import numpy as np, pandas as pd
from features import sun
from sites import SITES

WORK = pathlib.Path(__file__).resolve().parents[1] / "data/work"


def to5(d, need=4):
    """Average 1 minute rows into 5 minute intervals. An interval needs `need` of 5 real minutes."""
    g = d.resample("5min")
    return g.mean().where(g.count() >= need)


def orientation(d, share):
    e, w = d.poa_east.clip(lower=1).to_numpy()[:, None], d.poa_west.clip(lower=1).to_numpy()[:, None]
    s = np.array(share)
    return (e * s + w * (1 - s)) / ((e + w) / 2)


def load(key):
    """Return (P normalized power, env dict, site dict, local day array) on a complete 5 minute grid."""
    s = dict(SITES[key])
    if key == "ca_2107":
        d = pd.read_parquet(WORK / "ca_2107_5min.parquet")
        tz = s["tz"]
    elif key == "ga_9069":
        d = pd.read_parquet(WORK / "ga_9069_5min.parquet")
        tz = "Etc/GMT+5"
    else:
        d = to5(pd.read_parquet(WORK / f"nist_{key[3:]}_1min.parquet"))
        tz = "Etc/GMT+5"
    d = d[~d.index.duplicated()].asfreq("5min") if d.index.freq is None else d
    s['tzname'] = tz
    n = len(s["capacity_kw"])
    P = d[[f"p{i}" for i in range(1, n + 1)]] / np.array(s["capacity_kw"], float)
    if "east_share" in s:  # put mixed-orientation circuits on one footing with the site's own two plane sensors
        P = P.div(orientation(d, s["east_share"]))
    el, az, ci, cl = sun(d.index, s, 5)
    env = dict(el=el, az=az, cosi=ci, clear=cl, t_amb=d["t_amb"].to_numpy(), wind=d["wind"].to_numpy())
    day = pd.Index(d.index.tz_convert(tz).date)
    return P, env, s, day, d


def split_days(days, frac=(0.60, 0.15, 0.10, 0.15), gap=7):
    """Chronological blocks of unique days with a gap of `gap` calendar days between blocks."""
    u = np.array(sorted(set(days)))
    edges = [round(len(u) * f) for f in np.cumsum(frac)]
    out, a = {}, 0
    for name, b in zip(("train", "tune", "cal", "test"), edges):
        blk = u[a:b]
        out[name] = blk if a == 0 else blk[gap:]
        a = b
    return out
