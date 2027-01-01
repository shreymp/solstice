"""La Reunion shading trials: when real, controlled losses are present, does cloud hide them? One inverter, one healthy twin.

Labels are the experimenters' own start and end times. This is a mechanism check on ONE device, not a detector score.
"""
import json, pathlib, warnings
import numpy as np, pandas as pd
from data import WORK
from labels import re_episodes
warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
WHAT = {1.0: "type 1", 2.1: "type 2.1", 2.2: "type 2.2", 2.3: "type 2.3", 3.1: "type 3.1", 3.2: "type 3.2", 4.0: "type 4"}


def main():
    d = pd.read_parquet(WORK / "re_reunion_1min.parquet").asfreq("1min")
    d = d.resample("5min").mean().where(d.p2.resample("5min").count() >= 4)
    raw = pd.read_parquet(WORK / "re_reunion_1min.parquet").fault
    ep = re_episodes(raw); ep = ep[ep.minutes >= 30]
    day = pd.Index(d.index.tz_convert("Etc/GMT-4").date)
    bad = set(pd.Index(raw[raw > 0].index.tz_convert("Etc/GMT-4").date))
    d["r"], d["q"], d["day"] = d.p1 / d.p2, (1 - d.dti / d.gti).clip(0, 1), np.asarray(day)
    ok = (d.p2 > 60) & (d.gti > 100) & d.r.notna() & d.q.notna()
    h = d[ok & ~d.day.isin(bad)]
    edges = [60, 200, 500, 900, 1400, 5000]
    band = h.groupby(pd.cut(h.p2, edges)).r.quantile([.05, .5, .95]).unstack()
    print(band.round(3).to_string())
    f = d[ok].copy(); f["b"] = pd.cut(f.p2, edges)
    f["lo"], f["mid"] = f.b.map(band[.05]).astype(float), f.b.map(band[.5]).astype(float)
    rows = []
    for _, e in ep.iterrows():
        g = f[e.start: e.end]
        g = g[(g.index > e.start + pd.Timedelta("5min")) & (g.index < e.end - pd.Timedelta("10min"))]
        rel, low = 1 - g.r / g.mid, g.q < .2
        hi = g.q > .6
        rows.append(dict(code=e.code, start=str(e.start), minutes=int(e.minutes), n_beam=int(hi.sum()), n_cloud=int(low.sum()), loss_beam=float(rel[hi].median()), loss_cloud=float(rel[low].median()),
                         hidden_beam=float((g.r[hi] >= g.lo[hi]).mean()), hidden_cloud=float((g.r[low] >= g.lo[low]).mean())))
    t = pd.DataFrame(rows); print(t.round(3).to_string())
    a = []
    for c, g in t.groupby("code"):
        nb, nc = g.n_beam.sum(), g.n_cloud.sum()
        w = lambda col, n: float(np.average(g[col].fillna(0), weights=n)) if n.sum() else None
        a.append(dict(code=c, episodes=len(g), beam_intervals=int(nb), cloud_intervals=int(nc), loss_beam=w("loss_beam", g.n_beam), loss_cloud=w("loss_cloud", g.n_cloud), hidden_beam=w("hidden_beam", g.n_beam), hidden_cloud=w("hidden_cloud", g.n_cloud)))
    print(pd.DataFrame(a).round(3).to_string())
    # 25 March: the loss vanished in one step while the light mix did not change, so the object probably stopped shading.
    x = t[(t.code == 4) & ~t.start.str.startswith("2022-03-25")]
    ex = {"cloud_intervals": int(x.n_cloud.sum()), "hidden_cloud": float(np.average(x.hidden_cloud.fillna(0), weights=x.n_cloud)), "loss_beam": float(np.average(x.loss_beam, weights=x.n_beam)), "loss_cloud": float(np.average(x.loss_cloud.fillna(0), weights=x.n_cloud)), "hidden_beam": float(np.average(x.hidden_beam, weights=x.n_beam))}
    print("type 4 without 25 March", ex)
    (ROOT / "results/trials_reunion.json").write_text(json.dumps({"healthy_days": int(h.day.nunique()), "type_4_without_25_march": ex, "episodes": rows, "by_type": a}, indent=1))


if __name__ == "__main__":
    main()
