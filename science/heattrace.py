"""HeatTrace: does the same circuit behave differently while warming and while cooling, at matched light and temperature?

NIST Ground array only (back-of-module RTDs and a plane-of-array pyranometer). It never feeds the retest selector.
"""
import json, pathlib, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from data import WORK, to5
from features import sun
from sites import SITES

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = 20261222
RAMP = 1.5     # degrees C per 15 minutes that counts as warming or cooling


def table():
    s = SITES["md_ground"]
    g = pd.read_parquet(WORK / "nist_ground_1min.parquet")
    T = g[["tmod4", "tmod5", "tmod7", "tmod9"]]            # the four sensors free of long bad spells
    g["tm"] = T.where((T > -30) & (T < 95)).median(axis=1)
    g = to5(g[["p1", "p2", "p3", "p4", "p5", "p6", "p7", "poa", "tm", "t_amb", "wind"]]).asfreq("5min")
    cap = np.array(s["capacity_kw"])
    P = g[[f"p{i}" for i in range(1, 8)]] / cap
    el, az, ci, _ = sun(g.index, s, 5)
    d = pd.DataFrame({"y": P.p3, "peer": P[["p2", "p4", "p5"]].median(axis=1), "poa": g.poa, "tm": g.tm, "t_amb": g.t_amb, "wind": g.wind,
                      "el": el, "az": az, "cosi": ci})
    d["dT15"] = d.tm - d.tm.shift(3)
    d["dT30"] = d.tm - d.tm.shift(6)
    d["tm_lag15"], d["tm_mean60"] = d.tm.shift(3), d.tm.rolling(12, min_periods=10).mean()
    d["poa_sd"] = d.poa.rolling(6, min_periods=6).std() / d.poa
    d["dpoa15"] = d.poa / d.poa.shift(3) - 1
    d["perf"] = d.y * 1000 / d.poa                              # output per unit of light
    d["ratio"] = d.y / d.peer
    d["day"] = d.index.tz_convert("Etc/GMT+5").date
    d["pm"] = d.az > 180
    return d[(d.poa > 150) & (d.el > 10) & d.y.notna() & d.tm.notna() & d.dT30.notna() & d.poa_sd.notna() & (d.perf > .3) & (d.perf < 1.4)]


def matched(d, cols, extra):
    """Compare warming with cooling inside cells of equal light, temperature and `extra`. Days are the bootstrap unit."""
    d = d.assign(dir=np.where(d.dT15 >= RAMP, 1, np.where(d.dT15 <= -RAMP, -1, 0)))
    d = d[d.dir != 0]
    n0 = d.dir.value_counts().to_dict()
    keys = [(d.poa // 50), (d.tm // 2)] + extra(d)
    cell = pd.Series(list(zip(*keys)), d.index)
    c = d.groupby([cell, "dir"]).size().unstack(fill_value=0)
    good = c[(c.get(1, 0) >= 3) & (c.get(-1, 0) >= 3)].index
    d, cell = d[cell.isin(good)], cell[cell.isin(good)]
    def effect(z, cz, col):
        a = z.groupby([cz, z.dir])[col].agg(["mean", "size"]).unstack()
        if ("mean", 1) not in a or ("mean", -1) not in a:
            return np.nan
        a = a.dropna(); w = np.minimum(a["size"][1], a["size"][-1])
        return float(((a["mean"][1] - a["mean"][-1]) * w).sum() / w.sum())
    out = {"warming": int(n0.get(1, 0)), "cooling": int(n0.get(-1, 0)), "matched_cells": int(len(good)), "matched_intervals": int(len(d)), "days": int(d.day.nunique())}
    rng, by = np.random.default_rng(SEED), {k: v for k, v in d.groupby("day").indices.items()}
    ks = list(by)
    draws = [np.concatenate([by[ks[j]] for j in rng.integers(0, len(ks), len(ks))]) for _ in range(200)]
    for col in cols:
        b = [effect(d.iloc[x], cell.iloc[x], col) for x in draws]
        out[col] = [100 * effect(d, cell, col), *[float(100 * v) for v in np.nanquantile(b, [.025, .975])]]
    return out


def main():
    d = table(); R = {"rows": len(d), "days": int(d.day.nunique())}
    R["matched on light and temperature"] = matched(d, ["perf", "ratio"], lambda z: [])
    R["also matched on sun angle and half-day"] = matched(d, ["perf", "ratio"], lambda z: [z.cosi // .05, z.pm])
    R["also matched on whether light is rising or falling"] = matched(d, ["perf", "ratio"], lambda z: [z.cosi // .05, z.pm, np.digitize(z.dpoa15, [-.15, -.03, .03, .15])])
    yr = pd.to_datetime(d.day).dt.year if hasattr(pd.to_datetime(d.day), "dt") else pd.to_datetime(d.day).year
    tr, te = d[yr <= 2016], d[yr == 2017]        # 2018 Ground circuits lost strings, so 2017 is the held-out year
    sets = {"light and sun angle": ["poa", "cosi", "el"], "+ temperature": ["poa", "cosi", "el", "tm", "t_amb", "wind"],
            "+ thermal history": ["poa", "cosi", "el", "tm", "t_amb", "wind", "dT15", "dT30", "tm_lag15", "tm_mean60"],
            "+ light history instead": ["poa", "cosi", "el", "tm", "t_amb", "wind", "dpoa15", "poa_sd"],
            "+ both": ["poa", "cosi", "el", "tm", "t_amb", "wind", "dpoa15", "poa_sd", "dT15", "dT30", "tm_lag15", "tm_mean60"],
            "neighbours only": ["peer"], "neighbours + thermal history": ["peer", "tm", "t_amb", "wind", "dT15", "dT30", "tm_lag15", "tm_mean60"]}
    R["held_out_2017"] = {}
    for k, c in sets.items():
        m = HistGradientBoostingRegressor(max_iter=200, learning_rate=.06, max_leaf_nodes=16, min_samples_leaf=300, random_state=SEED, early_stopping=False)
        base_tr, base_te = (tr.peer, te.peer) if "peer" in c else (0, 0)
        e = np.abs(m.fit(tr[c], tr.y - base_tr).predict(te[c]) + base_te - te.y).groupby(te.day).mean()
        R["held_out_2017"][k] = {"mae_pct_capacity": float(100 * e.mean()), "_e": e}
    def gain(a, b):
        x = np.column_stack([R["held_out_2017"][a]["_e"], R["held_out_2017"][b]["_e"]])
        i = np.random.default_rng(SEED).integers(0, len(x), (1000, len(x)))
        r = 1 - x[i, 1].mean(1) / x[i, 0].mean(1)
        return [float(1 - x[:, 1].mean() / x[:, 0].mean()), *[float(v) for v in np.quantile(r, [.025, .975])]]
    R["gain"] = {"temperature over light": gain("light and sun angle", "+ temperature"), "thermal history over temperature": gain("+ temperature", "+ thermal history"),
                 "thermal history once light history is known": gain("+ light history instead", "+ both"), "thermal history over neighbours": gain("neighbours only", "neighbours + thermal history")}
    e0 = np.abs(te.peer - te.y).groupby(te.day).mean(); R["held_out_2017"]["plain neighbour median"] = {"mae_pct_capacity": float(100 * e0.mean())}
    for v in R["held_out_2017"].values():
        v.pop("_e", None)
    # curves for the app: output per unit light against module temperature, by direction, bright steady light only
    z = d[(d.poa.between(600, 900))]
    z = z.assign(dir=np.where(z.dT15 >= RAMP, "warming", np.where(z.dT15 <= -RAMP, "cooling", "steady")), tb=(z.tm // 4) * 4 + 2)
    q = z.groupby(["dir", "tb"]).perf.agg(["median", "size", lambda x: x.quantile(.25), lambda x: x.quantile(.75)])
    R["curve_600_900"] = [dict(direction=a, temp_c=float(b), median=float(r.iloc[0]), n=int(r.iloc[1]), q25=float(r.iloc[2]), q75=float(r.iloc[3])) for (a, b), r in q.iterrows() if r.iloc[1] >= 20]
    (ROOT / "results/heattrace.json").write_text(json.dumps(R, indent=1))
    print(json.dumps({k: v for k, v in R.items() if k != "curve_600_900"}, indent=1))


if __name__ == "__main__":
    main()
