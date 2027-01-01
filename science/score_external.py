"""One frozen score of Model B at a site it has never seen. usage: score_external.py ga_9069 [--dry]

Written and hashed before the site's data were opened. No model, threshold or capacity is changed here.
Part A  first use: the pooled model as shipped, nothing learned from the site.
Part B  local calibration: the first 60 eligible days set one scale per inverter and one interval width; scored on later days.
"""
import json, pathlib, sys, tempfile, time, warnings
import joblib
import numpy as np, pandas as pd
from data import WORK, load
from features import B_FEATURES, daily_ratio, eligible, peer_table, peers_of
from model_b import SEED, baselines, conformal, day_weights, gain_interval, paired_gain, predict, sample, score, typical, widen

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]


def rows(P, env, s, day, scale=None):
    out = []
    P = P if scale is None else P / scale
    for i in range(P.shape[1]):
        f = peer_table(P, peers_of(i, P.shape[1]), s, env)
        y = P.iloc[:, i].to_numpy()
        k = eligible(f).to_numpy() & np.isfinite(y)
        g = f[k].astype("float32")
        g["y"], g["day_ratio"], g["circuit"], g["local_day"] = y[k].astype("float32"), daily_ratio(y, f.m.to_numpy(), day).reindex(day).to_numpy()[k].astype("float32"), i + 1, np.asarray(day)[k]
        out.append(g.reset_index(names="t"))
    return pd.concat(out, ignore_index=True)


def block(b, c, tr, cal, te):
    y, days = te.y.to_numpy(), te.local_day.to_numpy()
    p = widen(predict(b["models"], te, b["features"]), c)
    base = baselines(tr, cal, te)
    r = {"methods": {"gradient boosted quantiles": score(y, p, days), **{k: score(y, v, days) for k, v in base.items()}},
         "interval_score_gain_vs": {k: gain_interval(y, v, p, days) for k, v in base.items()},
         "point_gain_vs_peer_median": paired_gain(y, te.m.to_numpy(), p[:, 1], days)}
    cov = pd.Series((y >= p[:, 0]) & (y <= p[:, 2]))
    r["coverage_by_circuit"] = {int(k): round(float(v), 3) for k, v in cov.groupby(te.circuit.to_numpy()).mean().items()}
    r["coverage_by_year"] = {int(k): round(float(v), 3) for k, v in cov.groupby(pd.to_datetime(te.t).dt.year.to_numpy()).mean().items()}
    r["coverage_by_peer_power"] = {str(k): round(float(v), 3) for k, v in cov.groupby(pd.cut(te.m, [.05, .1, .2, .4, .7, 1.5]).to_numpy()).mean().items()}
    return r, p


def main(key, dry):
    t0 = time.time()
    out = pathlib.Path(tempfile.mkdtemp()) if dry else ROOT / "results"
    P, env, s, day, _ = load(key)
    b = joblib.load(ROOT / "models/model_b_pooled.joblib")
    tr, cal = pd.read_parquet(WORK / "b_pooled_train_sample.parquet"), pd.read_parquet(WORK / "b_pooled_cal.parquet")
    d = rows(P, env, s, day)
    res = {"site": key, "dry_run": dry, "eligible_rows": len(d), "eligible_days": int(d.local_day.nunique()), "typical_day_share": float(typical(d).mean()), "first_use": {}}
    n = 20_000 if dry else 400_000
    for name, t in (("all eligible", d), ("typical days", d[typical(d)])):
        te = sample(t, n)
        r, p = block(b, b["conformal"], tr, cal, te)
        res["first_use"][name] = r
        if name == "all eligible":
            te[["t", "circuit", "y", "m"]].assign(lo=p[:, 0], hi=p[:, 2], split="external first use").to_parquet(out / f"predictions_{key}.parquet")
    first = sorted(set(d.local_day))[:60]
    w = d[d.local_day.isin(set(first)) & (d.m > .13)]
    scale = (w.y / w.m).groupby(w.circuit).median().reindex(range(1, P.shape[1] + 1)).fillna(1)
    scale = scale.where(scale.between(.9, 1.1), 1).to_numpy()   # a bigger gap is a likely outage, not a size difference
    d2 = rows(P, env, s, day, scale)
    c2 = sample(d2[d2.local_day.isin(set(first)) & typical(d2)], 100_000)
    cn = conformal(predict(b["models"], c2, b["features"]), c2.y.to_numpy(), day_weights(c2))
    te = sample(d2[~d2.local_day.isin(set(first))], n)
    res["local_calibration"] = {"days_used": 60, "scale_range": [float(scale.min()), float(scale.max())], "conformal": cn, "later days, all eligible": block(b, cn, tr, c2, te)[0]}
    te1 = sample(d[~d.local_day.isin(set(first))], n)
    res["first_use"]["same later days"] = block(b, b["conformal"], tr, cal, te1)[0]
    res["runtime_s"] = round(time.time() - t0)
    (out / f"external_{key}.json").write_text(json.dumps(res, indent=1))
    for part in ("all eligible", "typical days", "same later days"):
        r = res["first_use"][part]; print("\nFIRST USE", part)
        for k, v in r["methods"].items(): print(f"  {k:42s}", {a: round(v[a], 4) for a in ("interval_score", "mae", "bias", "coverage", "width")})
        print("  interval gain", {k: [round(x, 3) for x in v] for k, v in r["interval_score_gain_vs"].items()}, "\n  point gain", [round(x, 3) for x in r["point_gain_vs_peer_median"]], r["coverage_by_year"], r["coverage_by_peer_power"])
    r = res["local_calibration"]["later days, all eligible"]; print("\nLOCAL", res["local_calibration"]["scale_range"], cn)
    for k, v in r["methods"].items(): print(f"  {k:42s}", {a: round(v[a], 4) for a in ("interval_score", "mae", "bias", "coverage", "width")})
    print(res["runtime_s"], "s")


if __name__ == "__main__":
    main(sys.argv[1], "--dry" in sys.argv)
