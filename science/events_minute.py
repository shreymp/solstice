"""How often does the opening pattern happen at one-minute resolution? Every circuit and every minute at both NIST arrays, 2015-2018.

An event: a circuit reads 15% low or worse for 5 minutes in good light (neighbours above 30% of rating), its neighbours then drop
40% or more within 15 minutes, and it reads 92% or more of them for 3 minutes. Outcome: the first 3 minutes after the neighbours
are back to 75% of their earlier output, if that comes within 60 minutes.
usage: events_minute.py     writes results/events_minute.json
"""
import json, pathlib
import numpy as np, pandas as pd
from data import WORK, orientation
from features import peers_of
from sites import SITES
ROOT = pathlib.Path(__file__).resolve().parents[1]


def scan(y, m):
    r = y / np.where(m > .02, m, np.nan)
    roll = lambda a, n, f: getattr(pd.Series(a).rolling(n), f)().to_numpy()
    low = roll((r <= .85) & (m >= .3), 5, "sum") == 5
    out, i, n = [], 5, len(y)
    for i in np.flatnonzero(low):
        if out and i <= out[-1]["next"]: continue
        m0 = np.median(m[i - 4:i + 1]); w = slice(i + 1, i + 16)
        good = (m[w] <= .6 * m0) & (r[w] >= .92) & (m[w] > .05)
        a = next((i + 1 + k for k in range(len(good) - 2) if good[k:k + 3].all()), None)
        if a is None: continue
        b = next((k for k in range(a + 3, min(a + 60, n - 3)) if (m[k:k + 3] >= .75 * m0).all() and np.isfinite(r[k:k + 3]).all()), None)
        out.append(dict(i=int(i), a=a, b=b, next=(b or a) + 5, r0=float(np.median(r[i - 4:i + 1])), y0=float(np.median(y[i - 4:i + 1])), ya=float(np.mean(y[a:a + 3])), rb=float(np.median(r[b:b + 3])) if b else None))
    return out


if __name__ == "__main__":
    S = {}
    for key in ("md_canopy", "md_ground"):
        s = SITES[key]; g = pd.read_parquet(WORK / f"nist_{key[3:]}_1min.parquet").asfreq("1min")
        N = g[[f"p{i}" for i in range(1, 8)]] / np.array(s["capacity_kw"], float)
        if key == "md_canopy": N = N.div(orientation(g, s["east_share"]))
        A = N.to_numpy(float); local = g.index.tz_convert("Etc/GMT+5"); day = np.asarray(local.date); rows, days, minutes = [], 0, 0
        for c in range(7):
            m = np.nanmedian(A[:, peers_of(c, 7)], axis=1); ok = np.isfinite(A[:, c]) & (m > .3)
            days += len(set(day[ok])); minutes += int(ok.sum())
            rows += [{"circuit": c + 1, "at": str(local[e["a"]])[:16], **e} for e in scan(A[:, c], m)]
        t = pd.DataFrame(rows); q = t.dropna(subset=["rb"])
        S[key] = dict(first=str(day[0]), last=str(day[-1]), circuit_days_with_good_light=days, minutes_screened=minutes, events=len(t), days=int(t["at"].str[:10].nunique()), own_power_fell=int((t.ya < t.y0).sum()), light_returned_within_1h=len(q),
                      loss_back=int((q.rb <= .85).sum()), partly_back=int(((q.rb > .85) & (q.rb < .95)).sum()), loss_gone=int((q.rb >= .95).sum()), by_circuit=t.circuit.value_counts().sort_index().to_dict())
        print(key, S[key]); print(t[t["at"].str.startswith("2018-03-09")])
    (ROOT / "results/events_minute.json").write_text(json.dumps(S, indent=1, default=int))
