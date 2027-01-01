"""One real California alert, computed in Python, for tests/v6_visibility.test.js to match within 1e-6. Writes tests/fixtures_v6/vis_parity.json."""
import json
import joblib, numpy as np, pandas as pd
import common as C
import benchmark as B
from features import peers_of
from policy import can_test, windows
from vis_table import BINS, bin_of

CASE = "ca:9:2021-07-11:persistent"            # a continuing California alert after June 2021


def main():
    P, env, s, day, d = C.site("ca_2107"); P = P.round(9); M = json.loads((C.ROOT / "data/work/v5/ca_2107_episodes.json").read_text()); e = next(x for x in M["episodes"] if x["id"] == CASE); u = e["unit"]
    a, z, c = e["first_stop"] - 288, e["clear"] + 2016 + 24, e["clear"]; f = B.band(P, env, s, u, joblib.load(C.ROOT / "models/model_b_pooled.joblib")); light = C.stream("ca_2107", u).light.to_numpy(); f["beam"], f["day"] = light, np.asarray(day)
    ev = B.evidence(f, P.index[e["first_stop"]], P.index[c]); g = f.iloc[a:z]; t = B.ns(g.index); T = can_test(ev, t, *(g[k].to_numpy(float) for k in ("m", "lo_", "hi_", "beam", "el", "az"))); usable = ((g.el > 5) & (g.m > .05) & (g.n_peers >= 3)).to_numpy() & (np.arange(a, z) >= c) & (np.arange(a, z) < c + 2016)
    table = json.loads((C.ROOT / "app/data/v6_1/visibility.json").read_text()); rows = {(r["light_bin"], r["output_bin"]): r for r in table["rows"] if r["type"] == "string_loss"}; q = usable & T.all(1); share = []
    for i, (l, o) in enumerate(zip(bin_of(g.beam, BINS["light"]), bin_of(g.m, BINS["output"]))):
        r = rows.get((int(l), int(o))); share.append(r["share"] if r else None); q[i] &= not (r and r["supported"] and r["share"] < .5)
    num = lambda x: [None if not np.isfinite(v) else round(float(v), 9) for v in x]
    out = dict(id=CASE, t0=int(t[0]), now=int(P.index[c].timestamp()), **{"from": int(P.index[e["first_stop"]].timestamp())}, y=num(g.y), light=num(g.beam), P=[num(P.iloc[a:z, j]) for j in peers_of(u, 24)],
               expect=dict(m=num(g.m), lo=num(g.lo_), hi=num(g.hi_), evidence=(np.searchsorted(t, ev["t"])).tolist(), can=[[bool(v) for v in x] for x in T], usable=usable.tolist(), windows=[int(i) for i in windows(q, np.asarray(g.day))], share=share, light_bin=bin_of(g.beam, BINS["light"]).tolist(), output_bin=bin_of(g.m, BINS["output"]).tolist()))
    p = C.ROOT / "tests/fixtures_v6/vis_parity.json"; p.write_text(json.dumps(out, separators=(",", ":"))); print(p.stat().st_size // 1000, "KB", len(ev["t"]), "sightings", out["expect"]["windows"])


if __name__ == "__main__": main()
