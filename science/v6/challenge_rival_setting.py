"""One frozen setting for the fair rival, so the blind test does not run on a pair nobody tried. Allowance and limit are chosen TOGETHER on all 24 inverters before June 2021,
with the project's criterion: lowest mean capped delay among settings at or under 0.01 false alarms per healthy inverter-day; a tie goes to the stricter limit. No score-period number is read to choose.
usage: challenge_rival_setting.py (after challenge_rivals.py) -> results/v6_1/challenge/rival_setting.json, which tools/v6_blind_runner.py freezes"""
import pickle
import numpy as np
from challenge_base import *
G = [pickle.load(open(TMP / f"grid_{u:02d}.pkl", "rb")) for u in range(N)]; _, _, K, L = pickle.load(open(TMP / "labels.pkl", "rb")); healthy = sum(int((K[u][K.index < FIT_LABEL_END] == "healthy").sum()) for u in range(N)); fit = [x["id"] for x in L if x["split"] == "fit"]; best = None
for n in G[0]:
    if n[0] != "cusum cap=h, wide gate" or (fa := sum(g[n]["fit_fa"] for g in G)) / healthy > .01: continue
    d = [min(v, 168) for g in G for i, v in g[n]["delay"].items() if i in fit]; key = (round(float(np.mean(d)), 9), -n[2]); best = min(best, (key, n, fa, len(d), sum(v < 168 for v in d))) if best else (key, n, fa, len(d), sum(v < 168 for v in d))
key, n, fa, losses, found = best
save("rival_setting", dict(slack=float(n[1]), limit=float(n[2]), chosen_on="all 24 California inverters before June 2021, both numbers together", fit=dict(false_alarms=fa, healthy_days=healthy, losses=losses, found=found, mean_capped_delay_h=key[0]))); print(best)
