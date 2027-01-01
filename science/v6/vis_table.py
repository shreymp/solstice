"""Empirical visibility map: how often a frozen alarm was on while a loss was known to be there, by light, neighbour output and severity seen so far.
"On" is the threshold being active at that reading. It is not the notification, not what a retest shows, and not a repair (vis_labels.WORDS).

A share is given only where >= 100 intervals from >= 5 inverters on >= 10 days exist (vis_plan.py). Elsewhere: counts, no number.
It is NOT a probability of repair, and a quiet interval in a cell with a low share says almost nothing.
Writes results/v6_1/visibility/{map,folds}.json and app/data/v6_1/visibility.json. The shipped map uses the period before June 2021 only.
Main maps need no trained model. The v5 rule needs Model B and stays in visibility_full.json, marked exploratory.
"""
import json
import numpy as np, pandas as pd
import common as C
from vis_labels import WORDS
from vis_plan import PLAN, V61

BINS, SUP, NB, LIMITS = {**PLAN["bins"], "output": V61["output_bins"]}, PLAN["support"], 2000, V61["limits"]      # new edges: plan_amendment_v6_1.json, dated after the scores were seen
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


# judged: readings the v6 alarm accepts. It also skips stops and moments when the neighbours disagree, so a quiet reading there is not a miss.
RULE_OF = {"v6_shipped": "model_c", **{f"v6_rule{k}": "model_c" for k in range(4)}}


def status(o, rule, ok, share):
    """What a cell can say about one alarm. o: output bin. An alarm's limits are bin edges, so a cell is either judged or not."""
    lo, hi = LIMITS[rule]; return "out_of_scope" if BINS["output"][o + 1] <= lo or (hi and BINS["output"][o] >= hi) else "too_few" if not ok else "zero" if share == 0 else "counted"


def coverage(rows, rule):
    """All cells of one map by status, cells with no reading included, and the range over the cells the alarm judges, zeros included."""
    s = {(r["light_bin"], r["output_bin"]): r for r in rows}; k = [s[c]["status"] if c in s else status(c[1], rule, False, None) for c in ((l, o) for l in range(len(BINS["light"]) - 1) for o in range(len(BINS["output"]) - 1))]; v = [r["share"] for r in rows if r["status"] in ("counted", "zero")]
    return dict(limits=LIMITS[rule], cells={x: k.count(x) for x in ("counted", "zero", "too_few", "out_of_scope")}, lowest_in_scope=min(v, default=None), highest_in_scope=max(v, default=None))


def table(d, fired="conventional", by=("light_bin", "output_bin"), full=False):
    """Rows for every cell with data. `full` also shows shares of unsupported cells: for the study text only, never shipped."""
    d = d[~d.missing & (d.light_bin >= 0)]; out = []
    for k, g in d.groupby(list(by)):
        ok = supported(g); s = share(g, fired, "unit" if g.unit.nunique() > 1 else "outage") if ok or full else (None,) * 3
        out.append(dict(zip(by, map(int, k)), n_intervals=len(g), n_days=int(g.day.nunique()), n_devices=int(g.unit.nunique()), fired=int(g[fired].sum()), share=s[0], lo=s[1], hi=s[2], supported=ok, status=status(int(k[1]), RULE_OF.get(fired, fired), ok, s[0]), **({"judged": int(g.v6_judged.sum())} if fired in RULE_OF or fired == "model_c" else {})))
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
        g = L[(L.source == s) & (L.type == t)]; rows += [dict(type=t, source=s, **x) for x in ship(table(g))]
    kinds = dict(string_loss="brightness from neighbours, 0 to 1, not a measurement", shading="direct-beam share from Model A, 0 to 1", electrical="measured irradiance over 1000 W/m2")
    one_map = lambda d, fired, src="ca_2107", kind="string_loss": [dict(type=kind, source=src, **x) for x in ship(table(d, fired))]; maps = dict(rows=rows, model_c=one_map(one, "model_c"), shipped=one_map(one, "v6_shipped"))
    head = dict(version="v6.1-visibility-1", meaning="Share of five-minute readings at which the alarm's threshold was active while a loss was independently known to be there. Not a probability of repair.", bins=BINS, support=SUP,
                light_kind={"string_loss": kinds["string_loss"], "string_loss_multi": kinds["string_loss"], "shading": kinds["shading"], "series_resistance": kinds["electrical"], "short_circuit": kinds["electrical"], "open_circuit": kinds["electrical"]})
    ordinary = "rows: the ordinary alarm. 10% or more under the neighbours, neighbours at 20% or more, on from the third such reading in a row. No trained model."
    out = dict(**head, fitted_on="California before 2021-06-01", limits=LIMITS, words=WORDS,
               detector=f"{ordinary} model_c: the v6 alarm, each inverter under the limit chosen without it (windows 72, 36, 72, 72 readings). shipped: the app's exact v6 alarm, 72 readings and 9.7905%, whose limit was chosen on these same inverters and months.",
               scope=dict(counted="One string of six missing, at one California farm, before June 2021", site="ca_2107", types=["string_loss"], transfer="Out of scope: other farms, other losses, measured sunlight. The counts were never tested there, so no share carries over."),
               coverage={k: coverage([r for r in v if r["type"] == "string_loss"], c) for k, v, c in (("conventional", rows, "conventional"), ("model_c", maps["model_c"], "model_c"), ("shipped", maps["shipped"], "model_c"))},
               rows=rows, by_severity_seen=sev, conventional=[r for r in rows if r["type"] == "string_loss"], model_c=maps["model_c"], shipped=maps["shipped"])
    C.save(C.OUT / "visibility/visibility_full.json", {**out, "exploratory_v5_rule": dict(note="Exploratory. The v5 rule needs Model B's lower edge, which was widened on later California days. Not used by the app and not a clean result.", rows=one_map(one, "evidence"))})
    p = C.ROOT / "app/data/v6_1/visibility.json"; p.write_text(json.dumps(out, separators=(",", ":"))); assert p.stat().st_size < 300_000
    # A recovery case is judged with a map that never saw its own inverter. Only what was recounted for the fold is in its file.
    C.save(C.OUT / "visibility/folds.json", {str(k): dict(**head, detector=f"{ordinary} model_c: fold {k}'s own v6 rule on every inverter.", fitted_on=f"California before 2021-06-01, without inverters {k+1}, {k+5}, ...", rows=one_map(d := one[one.unit % 4 != k], "conventional"), by_severity_seen=[dict(type="string_loss", source="ca_2107", **x) for x in ship(table(d, by=("light_bin", "output_bin", "seen_bin")))], model_c=one_map(d, f"v6_rule{k}")) for k in range(4)})
    # The study's own tables, with descriptive shares for the single-plant cases.
    for (s, t, lv), g in L.groupby(["source", "type", "level"]):
        for per, q in g.groupby("period"):
            for det in {"ca_2107": ("conventional", "model_c", "v6_shipped", "evidence"), "md_canopy": ("conventional", "evidence")}.get(s, ("conventional",)):
                k = q[~q.missing]; cl = "unit" if k.unit.nunique() > 1 else "outage"; a = share(k, det, cl)
                M["|".join((s, t, lv, per, det))] = dict(n=len(k), fired=int(k[det].sum()), missing=int(q.missing.sum()), days=int(k.day.nunique()), devices=int(k.unit.nunique()), outages=int(k.outage.nunique()), share=a[0], lo=a[1], hi=a[2], resampled=cl, dim_by_design=float((k.ref < .2).mean()), **({"not_judged": float((~k.v6_judged).mean()), "share_where_judged": float(k[det][k.v6_judged].mean())} if det in ("model_c", "v6_shipped") else {}), cells=table(q, det, full=True))
    # False firing on healthy days, same cells: a visible loss is only news if healthy intervals stay quiet.
    M["healthy|fit"] = {f"{a},{b}": dict(n=len(g), evidence=float(g.evidence.mean()), conventional=float(g.conventional.mean())) for (a, b), g in well.groupby(["light_bin", "output_bin"])}
    M["bits"] = {f"{a},{b}": v for (a, b), v in info.items()}; C.save(C.OUT / "visibility/map.json", M)
    print(json.dumps(out["coverage"]))
    for k, v in M.items():
        if "score" in k: print(k, {q: (round(v[q], 3) if isinstance(v[q], float) else v[q]) for q in ("n", "fired", "missing", "days", "devices", "outages", "share", "lo", "hi")})
    x = pd.DataFrame(rows); x = x[x.type == "string_loss"]; print(x.pivot(index="light_bin", columns="output_bin", values="share")); print(x.pivot(index="light_bin", columns="output_bin", values="n_intervals")); print(x.pivot(index="light_bin", columns="output_bin", values="bits")); print("KB", p.stat().st_size // 1000)


if __name__ == "__main__": main()
