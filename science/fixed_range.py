"""Does the LEARNED range matter inside the retest rule? Same four checks, same rule, learned range against simple ranges.
Development sites only. Written after an outside question, after every score, so it is explanatory. Changes nothing shipped."""
import json, warnings
import numpy as np, pandas as pd
import benchmark as B
from data import WORK
warnings.filterwarnings("ignore")
cal = pd.read_parquet(WORK / "b_pooled_cal.parquet"); e = np.abs(cal.y - cal.m)
C, K = float(np.quantile(e, .9)), float(np.quantile(e / cal.m, .9)); learned, R = B._band, {}
def simple(kind):
    def f(*a):
        g = learned(*a); w = C if kind == "fixed amount" else K * g.m
        g["lo"] = np.where(g.lo.notna(), g.m - w, np.nan); g["hi_"] = np.where(g.lo.notna(), g.m + w, np.nan); g["lo_"] = g.lo; return g
    return f
L = B.load("ca_2107")
for name, fn in (("learned range", learned), ("fixed amount", simple("fixed amount")), ("fixed percentage", simple("fixed percentage"))):
    B._band = fn; B._BAND.clear(); m, r = "CloudProbe combined", {}
    c = B.ca(); r["CA strings, false of 41 / recognized of 24"] = [int(c[c.kind == k][m].notna().sum()) for k in ("persistent", "restored")] + [int((c.kind == k).sum()) for k in ("persistent", "restored")]
    B._BAND.clear(); s = B.shade("model", 1); s = s[s.kind == "persistent"]; r["MD shadow 2017-18, one day, false / alerts"] = [int(s[m].notna().sum()), len(s)]
    t = B.trips("ca_2107", 2, P_=L); r["CA stops: false, right, open"] = [int((t["again " + m] == True).sum()), int((t["again " + m] == False).sum()), int(t[m].isna().sum())]
    R[name] = r; print(name, r, flush=True)
R["half widths"] = {"fixed amount": C, "fixed percentage": K}
(B.ROOT / "results/fixed_range.json").write_text(json.dumps(R, indent=1))
