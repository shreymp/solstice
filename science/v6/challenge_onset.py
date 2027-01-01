"""Challenge 1. When did each of the 19 losses really start? The label gives a day. The five-minute DC current of the same inverter gives the moment: the split of the readings around the labelled day
(farm-median current 8 to 45 A, two days before to one day after) that best separates two levels. The same split on AC power (neighbours 10% to 80%) guards against glitches of the current sensor, as on inverter 18, 27 August 2021: the earlier of the two counts. Used here to date the label only. Also: how the CUSUM's ceiling makes false alarms after repairs.
usage: challenge_onset.py (after challenge_rule.py, challenge_rivals.py) -> results/v6_1/challenge/onset.json"""
import pickle
import numpy as np, pandas as pd
from challenge_base import *
from challenge_rule import SC, F, K, trace
if __name__ == "__main__":
    d = farm(); I = d[[f"idc{i}" for i in range(1, N + 1)]].to_numpy(float); m = np.nanmedian(I, axis=1); lit = (m > 8) & (m < 45); t = d.index.as_unit("s").asi8.astype(float); RULE = json.loads((OUT / "rule.json").read_text())["delays"]; rows = []
    for x in SC:
        u, z = x["unit"], local_midnight(x["start"]); k = lit & (t >= z - 2 * DAY) & (t < z + DAY) & np.isfinite(I[:, u]); s, q = t[k], I[k, u] / m[k]; n = np.arange(6, len(q) - 6)
        cost = [np.abs(q[:j] - np.median(q[:j])).sum() + np.abs(q[j:] - np.median(q[j:])).sum() for j in n]; j = int(n[int(np.argmin(cost))]); on, prev = s[j], s[j - 1]
        y = F[u].y.to_numpy() / F[u].ref.to_numpy(); k = F[u].ref.between(.1, .8).to_numpy() & np.isfinite(y) & (t >= z - 2 * DAY) & (t < z + DAY); s2, q2 = t[k], y[k]; n = np.arange(6, len(q2) - 6); i = int(n[int(np.argmin([np.abs(q2[:v] - np.median(q2[:v])).sum() + np.abs(q2[v:] - np.median(q2[v:])).sum() for v in n]))]); dc = on
        if s2[i] < on: on, prev = s2[i], s2[i - 1]
        a = {w: z + RULE[w][x["id"]]["delay_h"] * 3600 for w in ("rule", "cusum")}; use = {w: trace(w, u)[0] for w in a}
        rows.append(dict(id=x["id"], step_h_from_label_midnight=(on - z) / 3600, step_by_dc_only_h=(dc - z) / 3600, step_by_ac_only_h=(s2[i] - z) / 3600, last_good_h=(prev - z) / 3600, before=float(np.median(q[:j])), after=float(np.median(q[j:])), rule_h_from_midnight=(a["rule"] - z) / 3600, rule_h_from_step=(a["rule"] - on) / 3600, cusum_h_from_step=(a["cusum"] - on) / 3600, rule_usable_readings_after_step=int(((use["rule"] >= on) & (use["rule"] < a["rule"])).sum()), cusum_usable_readings_after_step=int(((use["cusum"] >= on) & (use["cusum"] < a["cusum"])).sum()), rule_false_start=bool(a["rule"] < on)))
    T = pd.DataFrame(rows); G = [pickle.load(open(TMP / f"grid_{u:02d}.pkl", "rb")) for u in range(N)]; H = sorted({n[2] for n in G[0] if n[0] == "cusum cap20, wide gate"}); h = min(H, key=lambda v: abs(v - 4)); c = {k: dict(limit=h, allowance=.05, fit_false_alarms=sum(g[(f"cusum {k}, wide gate", .05, h)]["fit_fa"] for g in G), score_false_alarms=sum(g[(f"cusum {k}, wide gate", .05, h)]["fa"] for g in G)) for k in ("cap20", "cap=h", "restart")}
    R = dict(losses=rows, before_the_labelled_day=int((T.step_h_from_label_midnight < 0).sum()), median=T.drop(columns=["id", "rule_false_start"]).median().to_dict(), rule_minus_cusum_from_step_h=float(T.rule_h_from_step.median() - T.cusum_h_from_step.median()), same_limit_three_ceilings=c, drain="With a ceiling of 20 and an allowance of 0.05, a finished long loss leaves the sum at 20. It then needs (20 - limit) / 0.05 good readings to fall below the limit: 320 for a limit of 4, about 2.5 days of false alarm after every repair.")
    save("onset", R); print(T.round(2).to_string()); print(json.dumps({k: v for k, v in R.items() if k != "losses"}, indent=1))
