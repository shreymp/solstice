"""Explanatory checks after every model was frozen. Nothing here changes a shipped model.

1. Refit the pooled Model B from the prepared tables and confirm it equals the shipped file. Record time and peak memory.
2. Remove one feature group at a time and rescore on the Maryland and California test dates.
3. The same removal for the adapted Model A on Maryland 2018. usage: ablate.py
"""
import json, resource, time, warnings
import joblib, numpy as np, pandas as pd
import model_a as A, model_b as M
from data import WORK, split_days
warnings.filterwarnings("ignore")
D = {k: pd.read_parquet(WORK / f"b_{k}.parquet") for k in M.DEV}; pick = lambda k, s, n: M.sample(D[k][(D[k].split == s) & M.typical(D[k])], n)
tr, cal = pd.concat([pick(k, "train", 600_000) for k in M.DEV]), pd.concat([pick(k, "cal", 100_000) for k in M.DEV]); te = {k: pick(k, "test", 150_000) for k in M.DEV}
w, ship, R = M.day_weights(cal), joblib.load(M.OUT / "model_b_pooled.joblib"), {}
GROUPS = {"shipped features": [], "without neighbor spread": ["iqr", "lo", "hi"], "without recent change": ["d5", "d10", "d15", "sd30", "rng30"], "neighbor level only": ["iqr", "lo", "hi", "d5", "d10", "d15", "sd30", "rng30"]}
for name, drop in GROUPS.items():
    t0, F = time.time(), [f for f in M.B_FEATURES if f not in drop]; ms = M.fit(tr, feats=F); fit_s = time.time() - t0; c = M.conformal(M.predict(ms, cal, F), cal.y.to_numpy(), w); R[name] = {"features": F}
    for k, t in te.items():
        s = M.score(t.y.to_numpy(), M.widen(M.predict(ms, t, F), c), t.t.dt.floor("D").to_numpy()); R[name][k] = {x: round(s[x], 4) for x in ("interval_score", "mae", "coverage", "width")}
    if name == "shipped features":
        x = te["ca_2107"]; t1 = time.time(); a = M.predict(ship["models"], x); score_s = time.time() - t1
        pd.concat([t.assign(site=k, **dict(zip(("low", "middle", "high"), M.widen(M.predict(ship["models"], t), ship["conformal"]).T)))[["site", "t", "circuit", "y", "m", "low", "middle", "high"]] for k, t in te.items()]).to_parquet(M.RES / "predictions_model_b_test.parquet")
        R["refit"] = {"fit_seconds": round(fit_s, 1), "rows": len(tr), "largest_difference_from_shipped": float(np.abs(a - M.predict(ms, x)).max()), "conformal_difference": abs(c - ship["conformal"]), "microseconds_per_prediction": round(1e6 * score_s / len(x), 2)}
    print(name, R[name], flush=True)
print(R["refit"])
f, _ = A.reunion(5); h = f[~f.day.isin(set(f.day[f.fault > 0]))]; re = h[h.day.isin(set(split_days(h.day.to_numpy())["train"]))]; m, _ = A.maryland(5); y = pd.to_datetime(m.day).dt.year.to_numpy()
p = lambda d: d.sample(min(100_000, len(d)), random_state=A.SEED); T, X = pd.concat([p(re), p(m[y <= 2016])]), p(m[y == 2018]); L = {}
b = joblib.load(M.OUT / "model_a_us_coarse.joblib"); q = A.pred(b["models"], X, b["cols"]); pd.DataFrame({"t": X.index, "measured": X.q.to_numpy(), "low": np.maximum(q[:, 0] - b["conformal"], 0), "middle": q[:, 1], "high": np.minimum(q[:, 2] + b["conformal"], 1)}).to_parquet(M.RES / "predictions_model_a_maryland_2018.parquet")
for name, drop in {"shipped features": [], "without recent change": ["d5", "d15", "sd30", "rng30", "kmax60"], "without sun position": ["el", "cosi"], "without power level": ["k", "kmax60"]}.items():
    F = [c for c in A.COARSE if c not in drop]; L[name] = round(A.metrics(X.q.to_numpy(), A.pred(A.fit(T, F), X, F)[:, 1], X.day)["mae_pp"], 2); print("Model A", name, L[name], flush=True)
out = {"model_b": R, "model_a_mae_points_maryland_2018": L, "peak_memory_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9, 2)}; print(out["peak_memory_gb"])
(M.RES / "ablation.json").write_text(json.dumps(out, indent=1))
