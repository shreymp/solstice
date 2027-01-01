"""Finding a change in sunlight, kept apart from finding a loss. Same question and data as science/transitions.py (which writes on import, so it is
not imported), at more budgets and with a causal version: a threshold fixed on 2017, then alerts raised as 2018 goes by."""
import warnings
import joblib, numpy as np, pandas as pd
from common import OUT, ROOT, SEED, json, save
import model_a as A
from data import WORK, to5
warnings.filterwarnings("ignore"); REAL, APART = .40, 6


def table():
    f, _ = A.maryland(5); b = joblib.load(ROOT / "models/model_a_us_coarse.joblib"); f["year"] = pd.to_datetime(pd.Series(np.asarray(f.day), f.index)).dt.year; f = f[f.year >= 2017].copy(); f["qhat"] = A.pred(b["models"], f, b["cols"])[:, 1]
    f["p"] = to5(pd.read_parquet(WORK / "nist_ground_1min.parquet")[["p3"]].asfreq("1min")).p3.reindex(f.index); back = f[["q", "qhat", "p"]].reindex(f.index - pd.Timedelta("15min")).to_numpy()
    f["dq"], f["Model A"], f["largest power swing"] = np.abs(f.q - back[:, 0]), np.abs(f.qhat - back[:, 1]), np.abs(f.p - back[:, 2]); f = f.dropna(subset=["dq", "Model A", "largest power swing"]); f["pos"] = (f.index.as_unit("s").asi8 // 300); f["real"] = f.dq >= REAL; return f


def top(d, col, n):
    out = []
    for p, r in d.sort_values(col, ascending=False)[["pos", "real"]].to_numpy():
        if all(abs(p - q) >= APART for q, _ in out): out.append((p, r))
        if len(out) == n: break
    return sum(r for _, r in out), len(out)


def online(d, col, thr):
    got, last = [], -10**9
    for p, r in d.loc[d[col] >= thr, ["pos", "real"]].to_numpy():
        if p - last >= APART: got.append(r); last = p
    return sum(got), len(got)


if __name__ == "__main__":
    f = table(); old, new = f[f.year == 2017], f[f.year == 2018]; days, rng, C = new.day.unique(), np.random.default_rng(SEED), ("Model A", "largest power swing"); R = dict(days=len(days), intervals=len(new), hindsight_budget={}, causal_budget={})
    g = list(new.groupby("day")); go = list(old.groupby("day")); draw = rng.integers(0, len(g), (2000, len(g)))
    def row(h): d = h[C[0]][:, 0] - h[C[1]][:, 0]; return {**{c: dict(real=int(h[c][:, 0].sum()), picks=int(h[c][:, 1].sum())) for c in C}, "Model A minus swing": [int(d.sum()), *np.quantile(d[draw].sum(1), [.025, .975])]}
    for n in (1, 2, 3, 5): R["hindsight_budget"][f"{n} a day"] = row({c: np.array([top(d, c, n) for _, d in g]) for c in C})
    for n in (1, 3):
        th = {}
        for c in C:                                 # threshold giving n picks a day on 2017
            q = np.quantile(old[c], np.linspace(.5, .9999, 80)); k = [sum(online(d, c, v)[1] for _, d in go) / len(go) for v in q]; th[c] = float(q[int(np.argmin(np.abs(np.array(k) - n)))])
        R["causal_budget"][f"{n} a day"] = dict(row({c: np.array([online(d, c, th[c]) for _, d in g]) for c in C}), thresholds_from_2017=th)
    save(OUT / "detect/light_transitions.json", R); print(json.dumps(R, indent=1, default=float))
