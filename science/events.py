"""Search every circuit for cloud-coincident recoveries: how common are they, and did the loss come back?

usage: events.py md_ground md_canopy ca_2107 [ga_9069]
An event: at least 15% low for 15 min in good light, neighbours fall 40% or more within 15 min, the target then reads 92% or
more of its neighbours for 10 min, and neighbours later climb back to 75% of their earlier output within 2 h.
Outcome: ratio over the first 15 minutes after the light returns. The threshold values were set before any count was seen.
"""
import json, pathlib, sys, warnings
import numpy as np, pandas as pd
from data import load
from features import peers_of
warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]


def scan(y, m, day):
    r = y / np.maximum(m, 1e-6)
    low = np.isfinite(r) & (r <= .85) & (m >= .3)
    out, i, n = [], 2, len(y)
    while i < n - 30:
        if low[i] and low[i - 1] and low[i - 2] and day[i] == day[i - 2]:
            m0, r0 = np.median(m[i - 2:i + 1]), np.median(r[i - 2:i + 1])
            hit = next((j for j in range(i + 1, i + 4) if m[j] <= .6 * m0 and m[j] >= .05), None)
            if hit is not None:
                a = next((j for j in range(hit, hit + 4) if m[j] <= .6 * m0 and m[j] >= .05 and r[j] >= .92 and m[j + 1] >= .05 and r[j + 1] >= .92 and m[j + 1] <= .75 * m0), None)
                if a is not None:
                    b = next((k for k in range(a + 2, min(a + 26, n - 3)) if (m[k:k + 3] >= .75 * m0).all() and np.isfinite(r[k:k + 3]).all() and day[k + 2] == day[i]), None)
                    out.append(dict(i=i, a=a, b=b, m0=m0, r0=r0, ra=float(np.mean(r[a:a + 2])), ma=float(np.mean(m[a:a + 2])), y0=float(np.median(y[i-2:i+1])), ya=float(np.mean(y[a:a+2])), rb=float(np.median(r[b:b + 3])) if b else None))
                    i = (b or a) + 6; continue
        i += 1
    return out


def main(keys):
    allr, S = [], {}
    for key in keys:
        P, env, s, day, d = load(key)
        A, dy, days = P.to_numpy(float), np.asarray(day), 0
        n = A.shape[1]; k = 0
        for c in range(n):
            m = np.nanmedian(A[:, peers_of(c, n)], axis=1)
            ok = np.isfinite(A[:, c]) & (m > .3); days += len(set(dy[ok]))
            for e in scan(np.nan_to_num(A[:, c], nan=np.nan), np.nan_to_num(m), dy):
                allr.append({"site": key, "circuit": c + 1, "t_alert": P.index[e["i"]], "t_recover": P.index[e["a"]], "t_return": P.index[e["b"]] if e["b"] else None, **{x: e[x] for x in ("m0", "r0", "ra", "ma", "y0", "ya", "rb")}}); k += 1
        t = pd.DataFrame([x for x in allr if x["site"] == key])
        if len(t):
            q = t.dropna(subset=["rb"])
            S[key] = {"circuits": n, "circuit_days_with_good_light": days, "events": len(t), "distinct_circuits": int(t.circuit.nunique()), "distinct_days": int(t.t_alert.dt.date.nunique()), "light_returned_within_2h": len(q),
                      "loss_back": int((q.rb <= .9).sum()), "loss_gone": int((q.rb >= .95).sum()), "between": int(((q.rb > .9) & (q.rb < .95)).sum()), "own_power_fell": int((t.ya < t.y0).sum())}
        else:
            S[key] = {"circuits": n, "circuit_days_with_good_light": days, "events": 0}
        print(key, S[key], flush=True)
    t = pd.DataFrame(allr); t["seen"] = "development"
    f = ROOT / "results/events.parquet"; g = ROOT / "results/events.json"
    old = json.loads(g.read_text()) if g.exists() else {}
    if f.exists():
        o = pd.read_parquet(f); t = pd.concat([o[~o.site.isin(keys)], t], ignore_index=True)
    t.to_parquet(f); g.write_text(json.dumps({**old, **S}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
