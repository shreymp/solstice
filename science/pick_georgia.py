"""Choose the two Georgia cases shown in the app, by rule, AFTER the frozen score. Nothing here feeds a model or the policy.

First idea, dropped: the cloud-coincident Georgia event with the largest loss. Its readings show the ratio jumping to 2 and 3 as well as
to 0.4, which is a cloud edge crossing a 30 MW field, not a fault. The full list stays in the output. Whole-inverter stops (output
near zero beside working neighbours) cannot be made by a cloud edge, so both cases come from those (trips_ga_9069.parquet):
Case 1, caught: the first in time that restarted within 3 hours, where closing at once was wrong and CloudProbe's first fair retest was low.
Case 2, a miss: the first in time that CloudProbe closed and whose next stop falls inside the seven days the app shows.
Also writes the paired intervals for the Georgia decision test.
"""
import json, warnings
import joblib, numpy as np, pandas as pd
import benchmark as B
from data import load
warnings.filterwarnings("ignore")
R = B.ROOT / "results"
P, env, s, day, d = load("ga_9069"); b = joblib.load(B.ROOT / "models/model_b_pooled.joblib"); beam = B.beam_ca(P, env, s); F = {}


def frame(c):
    if c not in F:
        F[c] = B._band(P, env, s, c - 1, b); F[c]["beam"], F[c]["beam_lo"], F[c]["day"] = beam, beam, np.asarray(day)
    return F[c]


e = pd.read_parquet(R / "events.parquet"); e = e[(e.site == "ga_9069") & (e.rb <= .9) & (e.ya < e.y0)].sort_values("r0"); out = []
for x in e.itertuples():
    a = pd.Timestamp(x.t_alert) - 2 * B.STEP; o, info = B.close_times(frame(int(x.circuit)), dict(t=a + 2 * B.STEP), pd.Timestamp(x.t_recover) + B.STEP, 2, detail=True)
    n = len(B.evidence(frame(int(x.circuit)), a, pd.Timestamp(x.t_recover))["t"])
    out.append(dict(circuit=int(x.circuit), alert=str(x.t_alert), recover=str(x.t_recover), back=str(x.t_return), r0=round(x.r0, 3), rb=round(x.rb, 3), evidence=n, si=[(str(t), v) for t, v in info["CloudProbe combined"]], simple=[(str(t), v) for t, v in info["simple matching"]]))
ok = [x for x in out if x["evidence"] >= 3 and x["si"]]; print(len(out), "events,", len(ok), "eligible")
for x in ok[:8]: print(x)
t = pd.read_parquet(R / "trips_ga_9069.parquet"); y = P; miss = []
for x in t[t["again CloudProbe combined"] == "True"].sort_values("start").itertuples():
    c = int(x.unit.split()[1]); f = frame(c); st = pd.Timestamp(x.start); cl = pd.Timestamp(t.loc[x.Index, "CloudProbe combined"]); g = f.loc[cl:st + B.HORIZON]
    z = (g.y < .02) & (g.m >= .3); z = z & z.shift(1, fill_value=False) & z.shift(2, fill_value=False)
    if z.any(): miss.append(dict(circuit=c, start=str(st), closed=str(cl), stopped_again=str(z.idxmax())))
print(len(miss), "misses with the new stop inside the week"); [print(m) for m in miss[:6]]
caught = None
for x in t[(t["again immediate acceptance"] == "True") & (t["CloudProbe combined"].isin(["None", "nan"]) | t["CloudProbe combined"].isna())].sort_values("start").itertuples():
    st, rec = pd.Timestamp(x.start), pd.Timestamp(t.loc[x.Index, "immediate acceptance"])
    if rec - st > pd.Timedelta("3h"): continue
    _, i = B.close_times(frame(int(x.unit.split()[1])), dict(t=st), rec, 2, detail=True); w = i["CloudProbe combined"]
    if w and w[0][1] == "low": caught = dict(circuit=int(x.unit.split()[1]), start=str(st), restarted=str(rec), first_retest=str(w[0][0])); break
print("caught", caught)
rng = np.random.default_rng(20261222); G = [g.index for _, g in t.groupby("unit")]; D = [np.concatenate([G[j] for j in rng.integers(0, len(G), len(G))]) for _ in range(2000)]
fa = {m: (t["again " + m] == "True").astype(float) for m in B.METHODS}; ri = {m: (t["again " + m] == "False").astype(float) for m in B.METHODS}; c = "CloudProbe combined"
pair = {m: {k: [round(float(v[m].mean() - v[c].mean()), 4), *[round(float(q), 4) for q in np.quantile([v[m].loc[i].mean() - v[c].loc[i].mean() for i in D], [.025, .975])]] for k, v in (("false_close_rate_minus_CloudProbe", fa), ("right_close_rate_minus_CloudProbe", ri))} for m in B.METHODS if m != c}
print(json.dumps(pair, indent=1)); (R / "georgia_cases.json").write_text(json.dumps({"cloud_events_loss_back": len(out), "cloud_events_testable": len(ok), "case_1": caught, "misses_in_week": len(miss), "case_2": miss[0] if miss else None, "paired_by_inverter": pair, "dropped_cloud_edge_candidates": ok, "all_misses": miss}, indent=1))
