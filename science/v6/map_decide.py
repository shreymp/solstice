"""Would a better visibility forecast change a retest decision? Boosted trees against the table against no map, on the same alerts.

Predictions for an inverter come from the other three folds before June 2021 (vis_model). Severity is frozen at the clearing: no share reads the target later.
Both arms may veto only where the table has support, so the only difference is the number. Targets need no trained band: the ordinary alarm (main) and the v6 alarm.
usage: map_decide.py (after vis_labels.py, vis_table.py, vis_model.py) -> results/v6_1/visibility/map_decisions.json. Runs science/v6/map_decide.mjs.
"""
import json, subprocess
import numpy as np, pandas as pd
import common as C
import eval_metrics as E
import vis_labels as V, vis_model as M
from vis_table import add_bins, load

WORK, T0, WEEK, STEP = C.WORK / "vis", json.loads((C.ROOT / "data/work/v5/ca_2107_episodes.json").read_text())["meta"], 2016, pd.Timedelta("5min")
time = lambda i: pd.Timestamp(T0["t0"] + 300 * int(i), unit="s", tz="UTC")
RIGHT = dict(persistent="hold", restored="clear")


def cases():
    """The 30 alerts of the recovery study, and apart from them the register's long string losses, treated as if the alert had cleared after one day."""
    lab = json.loads((C.ROOT / "results/v5/partial_labels.json").read_text())["ca_2107"]; ix = lambda t: int((pd.Timestamp(t).timestamp() - T0["t0"]) // 300)
    a = [dict(e, set="alerts", kind=lab[e["id"]]["kind"]) for e in json.loads((C.ROOT / "data/work/v5/ca_2107_episodes.json").read_text())["episodes"]]
    b = [dict(id=e["id"], unit=e["unit"], first_stop=ix(e["start"]), clear=ix(e["start"]) + 288, set="register losses", kind="persistent") for e in V.register("ca_2107", "string_loss") if e["split"] != "purged" and e["days"] >= 8]
    return [dict(e, later=bool(time(e["first_stop"]) >= V.CUT)) for e in a + b]


def conditions(f, e):
    """What is known about each reading of one case before the target is read. f: the inverter's saved grid. The target counts up to the clearing only."""
    c = time(e["clear"]); p = f[(f.index >= c - pd.Timedelta("7D")) & (f.index < c)]; p = p[p.conventional & ~p.stop]; t = pd.date_range(time(max(0, e["first_stop"] - 12)), time(min(T0["n"], e["clear"] + WEEK + 24)), freq="5min", inclusive="left")
    return add_bins(f[["ref", "light", "spread", "sd30", "rng30"]].reindex(t).assign(seen=float(p.loss.median()) if len(p) else np.nan))


def fitted():
    """{(fold, target): (table, trees)}, each fitted without the fold's inverters and before June 2021."""
    d = load()[0]; d = d[(d.source == "ca_2107") & d.period.isin(["fit", "score"]) & ~d.missing & (d.light_bin >= 0)].reset_index(drop=True)
    return {(k, y): (M.Table().fit(x := M.features(d[tr], y), M.at(y, k)), M.boosted().fit(x, M.at(y, k))) for k, tr, _ in M.folds(d) for y in M.CLEAN}


def shares(f, e, fit):
    """{arm: one share per reading}. None = no support, so no veto."""
    out = {}
    for y in M.CLEAN:
        d = M.features(conditions(f, e), y); table, trees = fit[e["unit"] % 4, y]; ok = table.covered(d) & d.ref.notna().to_numpy()
        for arm, m in (("table", table), ("boosted", trees)): out[f"{arm}, {y}"] = [round(float(v), 6) if q else None for v, q in zip(m.predict(d.fillna({"ref": 0, "light": 0})), ok)]
    return out


def tally(X, a, b="no map"):
    """Arm a against arm b on the same cases. Whole inverters are resampled. Counts carry an exact range, because a resampled zero has no width."""
    p = X[X.arm == a].merge(X[X.arm == b], on=["id", "kind", "unit", "clear"], suffixes=("_a", "_b"), validate="1:1"); n = len(p)
    if not n: return dict(cases=0)
    ch = (p.action_a != p.action_b).sum(); right = [(p[f"action_{s}"] == p.kind.map(RIGHT)).astype(float) for s in "ab"]; days = (p.index_a - p.index_b) / 288
    return dict(cases=n, inverters=int(p.unit.nunique()), cases_with_a_veto=int((p.vetoed_a > 0).sum()), windows_moved=int((p.windows_a.map(tuple) != p.windows_b.map(tuple)).sum()), decisions_changed=int(ch), decisions_changed_exact_ci95=E.exact(int(ch), n), decision_time_changed=int((days != 0).sum()),
                right=[int(x.sum()) for x in right], right_difference=E.boot_mean(right[0] - right[1], p.unit), days_to_decision_difference=E.boot_mean(days, p.unit))


def reach(X):
    """Could a veto have mattered? A decision taken before the first window had ended never used a window, so no map could change it."""
    p = X[X.arm == "no map"]; first = p.windows.map(lambda w: w[0] + 1 if w else np.inf); m = X[X.arm != "no map"].merge(p[["id", "index", "windows"]], on="id", suffixes=("", "_free")); diff = m.apply(lambda r: min(set(r.windows) ^ set(r.windows_free), default=np.inf), axis=1)
    return dict(decided_by=p.code.value_counts().to_dict(), decided_before_the_first_window_ended=int((p["index"] < first).sum()), could_have_used_a_window=int((p["index"] >= first).sum()), windows_moved_before_the_decision={a: int((g < m["index_free"][g.index]).sum()) for a, g in diff.groupby(m.arm)})


def main():
    W, fit, grids = cases(), fitted(), {}
    for e in W: f = grids.setdefault(e["unit"], V.saved("ca_2107", e["unit"])); e["arms"] = shares(f, e, fit)
    (WORK / "map_shares.json").write_text(json.dumps([{k: e[k] for k in ("id", "unit", "first_stop", "clear", "arms")} for e in W])); subprocess.run(["node", str(C.ROOT / "science/v6/map_decide.mjs")], check=True)
    J = json.loads((WORK / "map_engine.json").read_text()); X = pd.DataFrame(J["rows"]).merge(pd.DataFrame([{k: v for k, v in e.items() if k != "arms"} for e in W]), on="id", validate="m:1"); arms = [a for a in X.arm.unique() if a != "no map"]; R = {}
    for name, q in (("alerts after June 2021 began", (X.set == "alerts") & X.later), ("all 30 alerts, some earlier than the training data", X.set == "alerts"), ("register losses after June 2021 began", (X.set == "register losses") & X.later)):
        x = X[q]; R[name] = dict(cases={k: int(g.id.nunique()) for k, g in x.groupby("kind")}, inverters=int(x.unit.nunique()), reach=reach(x), actions={f"{k}|{a}": g.action.value_counts().to_dict() for (k, a), g in x.groupby(["kind", "arm"])},
            first_look={f"{k}|{a}": g.looks.map(lambda v: v[0] if v else "none").value_counts().to_dict() for (k, a), g in x.groupby(["kind", "arm"])}, against_no_map={a: {k: tally(g, a) for k, g in (("all", x), *x.groupby("kind"))} for a in arms}, boosted_against_table={y: tally(x, f"boosted, {y}", f"table, {y}") for y in M.CLEAN})
    D = json.loads((C.OUT / "visibility/model_d.json").read_text()); score = {y: {m: {k: D[y]["all_levels"]["models"]["all"][m][k] for k in ("brier", "brier_minus_table", "calibration_error", "calibration_slope", "reliability")} for m in ("table", "boosted")} for y in M.CLEAN}
    m = R["alerts after June 2021 began"]; moved = max(v["all"]["decisions_changed"] for v in m["against_no_map"].values()); n = sum(m["cases"].values()); hi = E.exact(0, n)[1]; use = m["reach"]["could_have_used_a_window"]; reg = R["register losses after June 2021 began"]
    say = f"{n} alerts on {m['inverters']} inverters began after the training data. " + (f"No map changed a decision there. With {n} alerts the true share of changed decisions could still be as high as {100 * hi:.0f}%, so neither a benefit nor its absence is shown." if not moved else f"A map changed at most {moved} decisions there. That is too few to conclude a benefit or a harm.") + f" In {n - use} of the {n} the decision came before the first window had ended, so no map could have changed it. For the {use} that could change, the limit is {100 * E.exact(0, use)[1]:.0f}%. The same holds for {reg['reach']['decided_before_the_first_window_ended']} of {sum(reg['cases'].values())} register losses, so their unchanged decisions are not evidence. Wording to use: trained offline, compared on {n} later alerts, decision benefit not shown."
    C.save(C.OUT / "visibility/map_decisions.json", dict(question="Does a better visibility forecast change a retest decision?", answer=say, veto=f"A reading is not used for a window when its share is under {J['veto_under']}.", same_for_every_arm="Alerts, +-0.02 band, past neighbour brightness, seven days, one window a day, two passes, 10% loss watch.",
        training="Other three folds, before 2021-06-01. Trees calibrated on training inverters left out of the inner fit.", severity="Median loss while the ordinary alarm was on in the 7 days before the clearing, then frozen.", support="Both arms may veto only in light and output cells the table supports.",
        alerts_come_from="data/work/v5/ca_2107_episodes.json. v5's alert rule needed Model B, so the choice of alerts is not free of it. The decisions here are.", prediction_scores=score, sets=R, predictions="results/v6_1/visibility/model_d_predictions.parquet", cases=X.assign(fold=X.unit % 4).drop(columns=["first_stop"]).to_dict("records")))
    print(say); [print(k, v["cases"], v["reach"], "\n  ", "\n   ".join(f"{a}: " + json.dumps({q: t["all"][q] for q in ("cases_with_a_veto", "windows_moved", "decisions_changed", "decision_time_changed", "right")}) for a, t in v["against_no_map"].items()), "\n  ", v["actions"]) for k, v in R.items()]


if __name__ == "__main__": main()
