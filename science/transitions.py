"""Does Model A find real changes in sunlight better than the largest swing in neighbour power, at the same review budget?

Maryland 2018 (never trained on). Each method ranks intervals by its own 15-minute change: Model A by the change in estimated
beam share, the baseline by the change in reference-circuit power. Picks must sit 30 minutes apart. Only after picking are they
scored against the pyrheliometer: a real change is 40 points or more of measured beam share within 15 minutes.
"""
import json, pathlib, warnings
import joblib, numpy as np, pandas as pd
import model_a as A
from data import WORK, to5
warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
REAL, APART = .40, 6
f, _ = A.maryland(5); f = f[pd.to_datetime(f.day).dt.year.to_numpy() == 2018] if hasattr(pd.to_datetime(f.day), "dt") else f[pd.to_datetime(f.day).year == 2018]
b = joblib.load(ROOT / "models/model_a_us_coarse.joblib")
f["qhat"] = A.pred(b["models"], f, b["cols"])[:, 1]
f["p"] = to5(pd.read_parquet(WORK / "nist_ground_1min.parquet")[["p3"]].asfreq("1min")).p3.reindex(f.index)
back = f[["q", "qhat", "p"]].reindex(f.index - pd.Timedelta("15min")).to_numpy()
f["dq"], f["si"], f["swing"] = np.abs(f.q - back[:, 0]), np.abs(f.qhat - back[:, 1]), np.abs(f.p - back[:, 2])
f = f.dropna(subset=["dq", "si", "swing"]); f["pos"] = ((f.index - f.index[0]) / pd.Timedelta("5min")).astype(int); f["real"] = f.dq >= REAL


def pick(d, col, n):
    out = []
    for i in d[col].sort_values(ascending=False).index:
        if all(abs(d.pos[i] - d.pos[j]) >= APART for j in out):
            out.append(i)
            if len(out) == n: break
    return out


events = pick(f[f.real], "dq", 10**6)          # real changes, thinned to the same 30 minute spacing
R = {"days": int(f.day.nunique()), "intervals": len(f), "real_changes": len(events), "real_share_of_intervals": float(f.real.mean())}
rng, days = np.random.default_rng(0), f.day.unique()
for name, budget in (("3 a day", 3), ("300 in the year", None)):
    R[name] = {}
    hit = {}
    for col in ("si", "swing"):
        got = [i for _, d in f.groupby("day") for i in pick(d, col, budget)] if budget else pick(f, col, 300)
        real = f.real.loc[got]
        ep = f.pos.loc[events].to_numpy(); gp = np.sort(f.pos.loc[got].to_numpy())
        found = np.array([np.abs(gp - e).min() < APART for e in ep])
        hit[col] = real.groupby(f.day.loc[got].to_numpy()).sum().reindex(days, fill_value=0).to_numpy()
        R[name]["Model A" if col == "si" else "largest power swing"] = {"picks": len(got), "real": int(real.sum()), "precision": float(real.mean()), "real_changes_missed": int((~found).sum()), "share_missed": float((~found).mean())}
    d = hit["si"] - hit["swing"]; bs = d[rng.integers(0, len(d), (2000, len(d)))].sum(1)
    R[name]["extra_real_changes_found_by_Model_A"] = [int(d.sum()), *[float(x) for x in np.quantile(bs, [.025, .975])]]
print(json.dumps(R, indent=1)); (ROOT / "results/model_a_transitions.json").write_text(json.dumps(R, indent=1))
