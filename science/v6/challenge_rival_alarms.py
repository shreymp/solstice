"""Alarm times of the fair rival, the change detector capped at its own limit, so that the demo can name it. Two versions, as for v6 itself:
  fold    settings picked on other inverters before June 2021 (the scored one: 30 false alarms)
  frozen  the one setting the blind runner carries (20 false alarms)
usage: challenge_rival_alarms.py (after challenge_compare.py and challenge_rival_setting.py) -> results/v6_1/detect/alarms_capped_ca.parquet, t = start of the reading, as in alarms_ca_2107.parquet"""
import pickle
import numpy as np, pandas as pd
from challenge_base import *
from challenge_rivals import cusum
A = json.loads((OUT / "rivals.json").read_text())["A_fit_tuned"]["cusum cap=h, wide gate"]["0.01"]; Z = json.loads((OUT / "rival_setting.json").read_text()); _, _, K, L = pickle.load(open(TMP / "labels.pkl", "rb")); rows = []; count = dict(fold=0, frozen=0)
for u in range(N):
    f = pd.read_parquet(TMP / f"u{u:02d}.parquet"); k, q = usable(f, hi=9, guard=False); t = f.t.to_numpy()[k]
    for name, (slack, limit) in dict(fold=A["setting"][str(u % 4)], frozen=(Z["slack"], Z["limit"])).items():
        a = latched(t[cusum(1 - q[k], [slack], [limit])[:, 0, 0]] + 300); d = local_date(a - 1); count[name] += int(((K[u].reindex(d).to_numpy() == "healthy") & (d >= S0) & (d <= S1)).sum()); rows.append(pd.DataFrame(dict(method=name, unit=u, t=a - 300)))
pd.concat(rows, ignore_index=True).to_parquet(ROOT / "results/v6_1/detect/alarms_capped_ca.parquet"); print(count, {n: sum(len(r) for r in rows if r.method.iloc[0] == n) for n in count}); assert count["fold"] == A["false_alarms"], "does not repeat the scored false alarms"
