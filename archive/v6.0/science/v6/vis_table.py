"""Empirical visibility map: how often a frozen detector fired while a loss was known to be there, by light, neighbour output and severity seen so far.

A share is given only where >= 100 intervals from >= 5 inverters on >= 10 days exist (vis_plan.py). Elsewhere: counts, no number.
It is NOT a probability of repair, and a quiet interval in a cell with a low share says almost nothing.
Writes results/v6/visibility/{map,folds}.json and app/data/v6/visibility.json. The shipped map uses the period before June 2021 only.
"""
import json
import numpy as np, pandas as pd
import common as C
from vis_plan import PLAN

BINS, SUP, NB = PLAN["bins"], PLAN["support"], 2000
RATIO = [-9, .5, .7, .75, .8, .85, .9, .92, .94, .96, .98, 1.0, 1.02, 9]
LEVELS = {"5/6": "string_loss", "4/6": "string_loss_multi", "3/6": "string_loss_multi"}


def bin_of(x, edges):
    """Index of the bin holding x, -1 when unknown or outside. Mirrored in app/src/v6/lib/visibility.js."""
    x = np.asarray(x, float); k = np.searchsorted(edges, x, side="right") - 1; return np.where(np.isfinite(x) & (x >= edges[0]) & (x < edges[-1]), k, -1)


def add_bins(d):
    return d.assign(light_bin=bin_of(d.light, BINS["light"]), output_bin=bin_of(np.maximum(d.ref, 0), BINS["output"]), seen_bin=bin_of(np.maximum(d.seen, 0), BINS["seen"]))


def share(g, fired, cluster="unit", seed=C.SEED):
    """Pooled share with a 95% interval from resampling whole clusters."""
    t = g.groupby(cluster)[fired].agg(["sum", "size"]).to_numpy(float); w = np.random.default_rng(seed).integers(0, len(t), (NB, len(t))); z = t[w].sum(1); lo, hi = np.quantile(z[:, 0] / z[:, 1], [.025, .975]); return t[:, 0].sum() / t[:, 1].sum(), lo, hi


def supported(g): return bool(len(g) >= SUP["intervals"] and g.unit.nunique() >= SUP["devices"] and g.day.nunique() >= SUP["days"])


def table(d, fired="evidence", by=("light_bin", "output_bin"), full=False):
    """Rows for every cell with data. `full` also shows shares of unsupported cells: for the study text only, never shipped."""
    d = d[~d.missing & (d.light_bin >= 0)]; out = []
    for k, g in d.groupby(list(by)):
        ok = supported(g); s = share(g, fired, "unit" if g.unit.nunique() > 1 else "outage") if ok or full else (None,) * 3
        out.append(dict(zip(by, map(int, k)), n_intervals=len(g), n_days=int(g.day.nunique()), n_devices=int(g.unit.nunique()), fired=int(g[fired].sum()), share=s[0], lo=s[1], hi=s[2], supported=ok))
    return out


def information(loss, well):
    """Bits one five-minute reading gives about 'string still missing' against 'healthy', even odds, from the two measured ratio distributions in a cell."""
    h = {}
    for name, d in (("loss", loss[~loss.missing]), ("well", well)):
        r = np.digitize(d.y / d.ref.clip(lower=1e-6), RATIO) - 1
        for k, i in pd.Series(r, d.index).groupby([d.light_bin.to_numpy(), d.output_bin.to_numpy()]): h[(*k, name)] = np.bincount(i.clip(0, len(RATIO) - 2), minlength=len(RATIO) - 1) / len(i)
    H = lambda p: -np.sum(p[p > 0] * np.log2(p[p > 0])); return {k[:2]: float(H((a + h[(*k[:2], "well")]) / 2) - (H(a) + H(h[(*k[:2], "well")])) / 2) for k, a in h.items() if k[2] == "loss" and (*k[:2], "well") in h}


def load():
    L = add_bins(pd.read_parquet(C.WORK / "vis/loss.parquet")); H = add_bins(pd.read_parquet(C.WORK / "vis/healthy.parquet")); return L, H


def ship(rows, info=None):
    r = lambda x: None if x is None else round(float(x), 4)
    return [{**x, "share": r(x["share"]), "lo": r(x["lo"]), "hi": r(x["hi"]), **({"bits": r(info.get((x["light_bin"], x["output_bin"]))) if x["supported"] else None} if info else {})} for x in rows]


def main():
    L, H = load(); ca = L[(L.source == "ca_2107") & (L.period == "fit")]; well = H[H.period == "fit"]; one = ca[ca.level == "5/6"]; info = information(one, well); rows, sev, M = [], [], {}
    for t in ("string_loss", "string_loss_multi"):
        g = ca[ca.level.map(LEVELS) == t]; rows += [dict(type=t, source="ca_2107", **x) for x in ship(table(g), info if t == "string_loss" else None)]
        sev += [dict(type=t, source="ca_2107", **x) for x in ship(table(g, by=("light_bin", "output_bin", "seen_bin")))]
    for s, t in (("md_canopy", "shading"), ("utfpr", "series_resistance"), ("utfpr", "short_circuit"), ("utfpr", "open_circuit")):
        g = L[(L.source == s) & (L.type == t)]; rows += [dict(type=t, source=s, **x) for x in ship(table(g, "evidence" if s == "md_canopy" else "conventional"))]
    kinds = dict(string_loss="brightness from neighbours, 0 to 1, not a measurement", shading="direct-beam share from Model A, 0 to 1", electrical="measured irradiance over 1000 W/m2")
    out = dict(version="v6-visibility-1", meaning="Share of five-minute intervals in which the frozen rule fired while a loss was independently known to be there. Not a probability of repair.",
               detector="evidence: 10% or more under the neighbours, under Model B's low edge, neighbours at 20% or more, three readings in a row. UTFPR and La Reunion: without Model B.", fitted_on="California before 2021-06-01", bins={k: v for k, v in BINS.items()}, support=SUP,
               light_kind={"string_loss": kinds["string_loss"], "string_loss_multi": kinds["string_loss"], "shading": kinds["shading"], "series_resistance": kinds["electrical"], "short_circuit": kinds["electrical"], "open_circuit": kinds["electrical"]}, rows=rows, by_severity_seen=sev,
               conventional=[dict(type="string_loss", source="ca_2107", **x) for x in ship(table(one, "conventional"))],
               model_c=[dict(type="string_loss", source="ca_2107", **x) for x in ship(table(one, "model_c"))])
    C.save(C.OUT / "visibility/visibility_full.json", out); p = C.ROOT / "app/data/v6/visibility.json"; p.write_text(json.dumps(out, separators=(",", ":"))); assert p.stat().st_size < 300_000
    # A recovery case is judged with a map that never saw its own inverter.
    C.save(C.OUT / "visibility/folds.json", {str(k): {**out, "fitted_on": f"California before 2021-06-01, without inverters {k+1}, {k+5}, ...", "rows": [dict(type="string_loss", source="ca_2107", **x) for x in ship(table(one[one.unit % 4 != k]))]} for k in range(4)})
    # The study's own tables, with descriptive shares for the single-plant cases.
    for (s, t, lv), g in L.groupby(["source", "type", "level"]):
        for per, q in g.groupby("period"):
            for det in {"ca_2107": ("conventional", "evidence", "model_c"), "md_canopy": ("conventional", "evidence")}.get(s, ("conventional",)):
                k = q[~q.missing]; cl = "unit" if k.unit.nunique() > 1 else "outage"; a = share(k, det, cl)
                M["|".join((s, t, lv, per, det))] = dict(n=len(k), fired=int(k[det].sum()), missing=int(q.missing.sum()), days=int(k.day.nunique()), devices=int(k.unit.nunique()), outages=int(k.outage.nunique()), share=a[0], lo=a[1], hi=a[2], resampled=cl, dim_by_design=float((k.ref < .2).mean()), cells=table(q, det, full=True))
    # False firing on healthy days, same cells: a visible loss is only news if healthy intervals stay quiet.
    M["healthy|fit"] = {f"{a},{b}": dict(n=len(g), evidence=float(g.evidence.mean()), conventional=float(g.conventional.mean())) for (a, b), g in well.groupby(["light_bin", "output_bin"])}
    M["bits"] = {f"{a},{b}": v for (a, b), v in info.items()}; C.save(C.OUT / "visibility/map.json", M)
    for k, v in M.items():
        if "score" in k: print(k, {q: (round(v[q], 3) if isinstance(v[q], float) else v[q]) for q in ("n", "fired", "missing", "days", "devices", "outages", "share", "lo", "hi")})
    x = pd.DataFrame(rows); x = x[x.type == "string_loss"]; print(x.pivot(index="light_bin", columns="output_bin", values="share")); print(x.pivot(index="light_bin", columns="output_bin", values="n_intervals")); print(x.pivot(index="light_bin", columns="output_bin", values="bits")); print("KB", p.stat().st_size // 1000)


if __name__ == "__main__": main()
