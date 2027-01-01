"""Challenge 1. Choose every rival's settings on other inverters before June 2021 with the project's own criterion (lowest mean capped delay among settings at or under a target false-alarm rate), then score June 2021 on.
A: fit-tuned, the only fair comparison. B: score-period frontier, DESCRIPTIVE, settings read off the score period.
usage: challenge_compare.py (after challenge_rule.py and challenge_rivals.py) -> results/v6_1/challenge/rivals.json"""
import pickle
import numpy as np
from challenge_base import *
from challenge_rule import SC, K
G = [pickle.load(open(TMP / f"grid_{u:02d}.pkl", "rb")) for u in range(N)]; NAMES = list(G[0]); FAM = sorted({n[0] for n in NAMES}); IDS = [x["id"] for x in SC]; UN = {x["id"]: x["unit"] for x in SC}; FAM.append("median, project's way"); HF = [int((K[u][K.index < FIT_LABEL_END] == "healthy").sum()) for u in range(N)]; HS = 17093
RULE = json.loads((OUT / "rule.json").read_text()); rd = np.array([RULE["delays"]["rule"][i]["delay_h"] for i in IDS]) / 24; rng = np.random.default_rng(20261226); GRP = [np.array([k for k, i in enumerate(IDS) if UN[i] == u]) for u in sorted(set(UN.values()))]; DR = [np.concatenate([GRP[j] for j in rng.integers(0, 14, 14)]) for _ in range(4000)]
TARGETS = (.002, .003, .004, .005, .006, .007, .008, .009, .01, .012, .015, .02, .03, .05)
isfit = {i for u in range(N) for i in G[u][NAMES[0]]["delay"] if i not in UN}
FA = np.array([[G[u][n]["fit_fa"] for n in NAMES] for u in range(N)]); D = [np.array([[min(v, 168) for i, v in G[u][n]["delay"].items() if i in isfit] for n in NAMES]) for u in range(N)]; ix = {f: np.array([j for j, n in enumerate(NAMES) if n[0] == f.split(", project")[0]]) for f in FAM}


def result(names):
    """names[u] = setting used on inverter u"""
    d = np.array([G[UN[i]][names[UN[i]]]["delay"][i] for i in IDS]) / 24; fa = sum(G[u][names[u]]["fa"] for u in range(N)); c = np.minimum(d, 14); q = np.quantile([np.median(rd[j]) - np.median(c[j]) for j in DR], [.025, .975]); ratio = max(fa, 22) / max(min(fa, 22), 1e-9)
    return dict(false_alarms=fa, rate=fa / HS, found=int((d <= 7).sum()), median_delay_h=float(np.median(c) * 24), alarms=sum(G[u][names[u]]["alarms"] for u in range(N)), matched_within_1_5=bool(ratio <= 1.5), rule_minus_this_median_h=float((np.median(rd) - np.median(c)) * 24), ci95_h=(q * 24).tolist(), rule_first=int((rd < d).sum()), tie=int((rd == d).sum()), this_first=int((rd > d).sum()))


A = {}
for f in FAM:
    A[f] = {}
    for g in TARGETS:
        pick = {}
        for k in range(4):
            tr = [u for u in range(N) if u % 4 != k]; ok = ix[f][FA[tr][:, ix[f]].sum(0) / sum(HF[u] for u in tr) <= g]
            if not len(ok): break
            if f == "median, project's way": ok = np.array([min((j for j in ok if NAMES[j][1] == w), key=lambda j: NAMES[j][2]) for w in sorted({NAMES[j][1] for j in ok})])      # lowest allowed limit per window, then the best window
            m = np.concatenate([D[u][ok] for u in tr if D[u].size], 1).mean(1); j = ok[np.flatnonzero(m <= m.min() + 1e-9)]; pick[k] = NAMES[j[-1]]          # ties: the stricter limit
        if len(pick) == 4: A[f][f"{g}"] = dict(setting={k: v[1:] for k, v in pick.items()}, **result([pick[u % 4] for u in range(N)]))
B = {}
for f in FAM:
    rows = []
    for j in ix[f]:
        n = NAMES[j]; d = np.array([G[UN[i]][n]["delay"][i] for i in IDS]); rows.append((sum(G[u][n]["fa"] for u in range(N)), int((d <= 168).sum()), float(np.median(np.minimum(d, 336))), n[1:]))
    B[f] = {}
    for top in (11, 16, 22, 33, 50, 100):
        q = [x for x in rows if x[0] <= top and x[1] == 19]; B[f][f"up to {top} false alarms, all 19 found"] = dict(zip(("false_alarms", "found", "median_delay_h", "setting"), min(q, key=lambda x: (x[2], x[0])))) if q else None
save("rivals", dict(rule=dict(false_alarms=22, median_delay_h=float(np.median(rd) * 24)), A_fit_tuned=A, B_frontier_descriptive_settings_seen_on_score_period=B, settings_tried={f: len(ix[f]) for f in FAM}))
for f in FAM:
    print("==", f, len(ix[f]))
    for g, v in A[f].items(): print("  aim", g, "FA", v["false_alarms"], "found", v["found"], "med h %.1f" % v["median_delay_h"], "rule-this %.1f h [%.1f, %.1f]" % (v["rule_minus_this_median_h"], *v["ci95_h"]), "matched" if v["matched_within_1_5"] else "-", f"first {v['rule_first']}/{v['tie']}/{v['this_first']}", v["setting"])
    for g, v in B[f].items(): print("     B", g, v)
