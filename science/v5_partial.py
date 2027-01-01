"""v5 step 3: the separate checks. Losses that are not stops: Maryland's building shadow (2015-16) and California's missing strings.

usage: v5_partial.py prepare   writes the labelled alerts for the engine (labels stay here, in results/v5/partial_labels.json)
       v5_partial.py score     after tools/v5_partial.mjs
Alerts and labels come from the frozen benchmark's own functions. Only the decisions are new: they are made on the app's path by the v5 engine.
"""
import json, sys
import joblib, numpy as np, pandas as pd
import benchmark as B
from v5_audit import OUT, ROOT

WORK = ROOT / "data/work/v5"; L3 = lambda up: up[2:] & up[1:-1] & up[:-2]


def first_normal(f, start):
    """The alert seems to clear: three readings in a row at 95% of the peers. Same rule as the frozen 'immediate acceptance'."""
    g = f.loc[start: start + B.HORIZON - B.STEP]; k = np.flatnonzero(L3((g.ok & (g.y / g.m >= B.OK_RATIO)).to_numpy())); return None if not len(k) else g.index[k[0] + 2] + B.STEP


def write(key, P, extra, rows):
    P.to_numpy(np.float32).tofile(WORK / f"{key}_grid.f32")
    for n, v in extra.items(): np.asarray(v, np.float32).tofile(WORK / f"{key}_{n}.f32")
    t0 = int(P.index[0].timestamp()); ix = lambda t: int((t.timestamp() - t0) // 300)
    eps = [dict(id=r["id"], unit=r["unit"], first_stop=ix(r["alert"]) - 2, clear=ix(r["clear"])) for r in rows]
    (WORK / f"{key}_episodes.json").write_text(json.dumps(dict(meta=dict(t0=t0, n=len(P), units=P.shape[1]), episodes=eps)))
    return {r["id"]: dict(kind=r["kind"], cluster=r["cluster"], start=ix(r["start"]), clear=ix(r["clear"])) for r in rows}


def prepare():
    WORK.mkdir(parents=True, exist_ok=True); lab = {}
    src = "model, Maryland 2017-18"; t = B.shade(src, 1, years=(2015, 2016)); P, env, s, day, d = B.load("md_canopy"); beam, lo = B.canopy_beam(d, day, src); f = B._BAND[(s["name"], 0)]; rows = []
    for e in t.itertuples():
        c = first_normal(f, e.start + B.STEP)
        if c is not None: rows.append(dict(id="md:" + e.episode, unit=0, alert=e.start, start=e.start, clear=c, kind=e.kind, cluster=e.week))
    lab["md_canopy"] = write("md_canopy", P, dict(beam=beam, beam_lo=lo), rows)
    P, env, s, day, d = B.load("ca_2107"); b = joblib.load(ROOT / "models/model_b_pooled.joblib"); q = B.beam_ca(P, env, s); rows = []
    for e in B.ca_episodes(B.ca_daily(d)).itertuples():
        i = int(e.circuit) - 1; f = B.band(P, env, s, i, b); f["beam"] = q; ts = lambda x: pd.Timestamp(x, tz="America/Los_Angeles").tz_convert("UTC"); end = ts(e.end) + pd.Timedelta("1D"); a = B.find_alert(f, ts(e.start), end)
        if a is None: continue
        base = dict(unit=i, alert=a["t"], cluster=i)
        for kind, start in (("persistent", a["t"] + B.STEP if a["t"] + B.HORIZON <= end else None), ("restored", ts(e.restored) if e.restored is not None else None)):
            c = None if start is None else first_normal(f, start)
            if c is not None and (c - a["t"]) < pd.Timedelta("60D"): rows.append({**base, "id": f"ca:{e.circuit}:{e.start}:{kind}", "start": start, "clear": c, "kind": kind})
    lab["ca_2107"] = write("ca_2107", P, dict(beam=q, beam_lo=q), rows)
    (OUT / "partial_labels.json").write_text(json.dumps(lab)); print({k: pd.Series([v["kind"] for v in x.values()]).value_counts().to_dict() for k, x in lab.items()})


def score():
    rng = np.random.default_rng(20261223); lab = json.loads((OUT / "partial_labels.json").read_text()); D = json.loads((OUT / "partial_decisions.json").read_text()); R = dict(note="Alerts and labels from the frozen benchmark. 'wrong' = recommended closing while the loss was still there. Alerts that never seemed to clear within 7 days are not included.")
    for key in lab:
        X = pd.DataFrame([dict(id=k, **v) for k, v in lab[key].items()]); dec = D[key]["decisions"]; R[key] = {}
        for j, m in enumerate(D[key]["methods"]):
            a = np.array([dec[i][j][0] for i in X.id]); ix = np.array([dec[i][j][1] for i in X.id]); out = {}
            for kind, x in X.groupby("kind"):
                k = x.index.to_numpy(); c = a[k] == "c"; g = pd.DataFrame(dict(c=c, g=x.cluster.to_numpy())).groupby("g").c.agg(["sum", "size"]).to_numpy(float); w = rng.integers(0, len(g), (2000, len(g))); z = g[w].sum(1); dl = (ix[k][c] - x.clear.to_numpy()[c]) / 288
                out[kind] = dict(n=len(k), closed=int(c.sum()), ci95_percent=(100 * np.quantile(z[:, 0] / z[:, 1], [.025, .975])).round(1).tolist(), median_days_to_close=float(np.median(dl).round(2)) if c.any() else None, held=int((a[k] == "h").sum()), median_days_to_hold=float(np.median((ix[k] - x.clear.to_numpy())[a[k] == "h"]).round(2) / 288) if (a[k] == "h").any() else None)
            R[key][m] = out
    # Paired: how many more continuing shadows does the learned range catch? Weeks resampled together.
    X = pd.DataFrame([dict(id=k, **v) for k, v in lab["md_canopy"].items()]).query("kind == 'persistent'"); M = D["md_canopy"]["methods"]; dec = D["md_canopy"]["decisions"]; h = {m: np.array([dec[i][j][0] == "h" for i in X.id]) for j, m in enumerate(M)}; R["learned_minus_other_caught_points"] = {}
    for m in ("fixed0.02", "fixed0.03", "fixed0.05", "fixed0.1", "match2_0.1", "match5_0.2", "learned|california-only model", "W5|loss"):
        g = pd.DataFrame(dict(d=h["learned"].astype(float) - h[m], w=X.cluster.to_numpy())).groupby("w").d.agg(["sum", "size"]).to_numpy(float); z = g[rng.integers(0, len(g), (2000, len(g)))].sum(1); R["learned_minus_other_caught_points"][m] = [round(100 * float((h["learned"].astype(float) - h[m]).mean()), 1), *(100 * np.quantile(z[:, 0] / z[:, 1], [.025, .975])).round(1).tolist()]
    (OUT / "partial.json").write_text(json.dumps(R, indent=1))
    for key in lab: print(key); [print("  %-26s" % m, {k: (f"{x['closed']}/{x['n']}", x["ci95_percent"], x["median_days_to_close"], f"held {x['held']} after {x['median_days_to_hold']}") for k, x in v.items()}) for m, v in R[key].items()]
    print(R["learned_minus_other_caught_points"])


if __name__ == "__main__": {"prepare": prepare, "score": score}[sys.argv[1]]()
