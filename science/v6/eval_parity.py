"""Does the blind runner run what ships? Its own prepare(), crossings() and notices() on California, against the stream cache, the saved alarm file and the historical scores.
Decided before these numbers were seen: the runner does NOT rescale each inverter, because the app does not and the rival's setting was chosen without it. Rescaling, as the v6.0 runner did, is shown as a sensitivity.
Detection reads every reading over the limit (docs/V6_PROTOCOL.md, section A). The 24 hour notices are what a user gets and what is counted. Both are shown. No California bundle is frozen or scored.
usage: eval_parity.py  -> results/v6_1/eval/parity.json"""
import json, pathlib, pickle, subprocess, sys, tempfile, warnings
import numpy as np, pandas as pd
import common as C
import eval_metrics as M, eval_score as S
from detect_features import ca
from eval_gaps import gap_episodes
sys.path.insert(0, str(C.ROOT / "tools")); import v6_blind_runner as B


def world():
    warnings.filterwarnings("ignore"); P, env, _, day, d = C.site("ca_2107"); P = P.set_axis(range(24), axis=1); ep, _, K, _ = S.ca_world(); day = pd.DatetimeIndex(pd.to_datetime(np.asarray(day))); old = np.asarray(day < S.T0)
    meth = {k: v for k, v in B.bundle("parity, nothing frozen", dict(canonical_id="dev:california", capacity_kw=[37.2] * 24))["methods"].items() if k in ("shipped", "capped_cusum")}; A = pd.read_parquet(C.OUT / "detect/alarms_ca_2107.parquet"); A = A[(A.method == "shipped") & (A.operating_point == "fa0.01")]; Z = pd.read_parquet(C.OUT / "detect/alarms_capped_ca.parquet"); saved = dict(shipped=A, capped_cusum=Z[Z.method == "frozen"])
    return P, env, day, d, ep, K, old, meth, saved


def one(name):
    """One of the two runs. They share nothing, so they go side by side."""
    P, env, day, d, ep, K, old, meth, saved = world(); history = None if name == "as shipped" else old; stamp = lambda t: np.array([x.timestamp() for x in t]) - 300; out, W = dict(runs={}), {}
    F, share = B.prepare(P, env["el"], env["az"], day, history)
    if history is None: out["frames_differ_from_the_stream_cache_by_at_most"] = {c: float(max(np.nanmax(np.abs(F[u][c].to_numpy() - ca(u)[c].to_numpy())) for u in F)) for c in ("y", "ref", "spread")}; out["missing_readings_agree"] = all((F[u][c].isna().to_numpy() == ca(u)[c].isna().to_numpy()).all() for u in F for c in ("y", "ref", "spread"))
    if history is None:
        n = B.usable(F).reindex(index=K.index, columns=K.columns, fill_value=0); ok = K == "healthy"; out["healthy_days"] = dict(note=f"The blind runner counts a healthy day only if the detector had {B.USABLE} readings it could use. The scored count of California did not ask that. Both are here.", scored=int(ok.sum().sum()), detector_could_judge=int((ok & (n >= B.USABLE)).sum().sum()), no_usable_reading_at_all=int((ok & (n == 0)).sum().sum()))
    if history is not None: out["usual_share_by_inverter"] = [round(x, 4) for x in share]
    al = B.crossings(F, meth); no = B.notices(al)
    for how, a in (("every reading over the limit", al), ("notices, one per 24 hours", no)):
        r = {}
        for m in meth:
            w = W[name, how, m] = M.score_ca(a[m], ep, K, tz=S.TZ); q = M.summary(*w); r[m] = dict(false_alarms=q["false_alarms"], healthy_days=q["healthy_days"], detected_7d=q["detected_7d"], losses=q["episodes"], median_delay_days=q["median_delay_days_missed_as_14"], alarms_to_review=q["alarms_to_review"])
            if a is no: x = {u: stamp(no[m][u]) for u in no[m]}; y = {u: saved[m].t[saved[m].unit == u].to_numpy(float) for u in x}; r[m]["against_the_saved_alarm_file"] = dict(same=int(sum(len(np.intersect1d(x[u], y[u])) for u in x)), runner=int(sum(map(len, x.values()))), saved=int(sum(map(len, y.values()))))
        c = M.compare(W[name, how, "shipped"], W[name, how, "capped_cusum"]); r["shipped_minus_capped"] = dict(verdict=c["verdict"], median_delay_minutes=c["median_delay_difference_days"]["value"] * 1440, ci95_minutes=[x * 1440 for x in c["median_delay_difference_days"]["ci95"]]); out["runs"].setdefault(name, {})[how] = r
    print(name, json.dumps(out["runs"][name], indent=1), flush=True)
    return out, W


def main():
    names = "as shipped", "each inverter rescaled, as the v6.0 runner did"; out, W = dict(note=__doc__.split("\nusage")[0], runs={}), {}
    with tempfile.TemporaryDirectory(prefix="v6_") as tmp:
        jobs = [(pathlib.Path(tmp) / str(k), n) for k, n in enumerate(names)]; ps = [subprocess.Popen([sys.executable, __file__, "one", n, str(f)]) for f, n in jobs]
        if any([p.wait() for p in ps]): sys.exit("one of the two runs failed, see above")
        for f, _ in jobs: o, w = pickle.loads(f.read_bytes()); out["runs"].update(o.pop("runs")); out.update(o); W.update(w)
    P, env, day, d, ep, K, old, meth, saved = world()
    a, b = (W["as shipped", h, "shipped"][0].set_index("id").delay for h in ("every reading over the limit", "notices, one per 24 hours")); out["losses_whose_first_notice_waits_for_the_latch_minutes"] = {i: round(float(v) * 1440, 1) for i, v in (b - a).items() if v > 0}
    q = json.loads((C.OUT / "eval/scores.json").read_text())["shipped_detector"]["methods"]["shipped @ fa0.01"]; mine = out["runs"]["as shipped"]["notices, one per 24 hours"]["shipped"]; out["historical_score_file"] = {k: dict(saved=q[s], runner=mine[k], same=q[s] == mine[k]) for k, s in (("false_alarms", "false_alarms"), ("detected_7d", "detected_7d"), ("median_delay_days", "median_delay_days_missed_as_14"), ("alarms_to_review", "alarms_to_review"))}
    # The runner's own label, made for a site it has not seen, on the site whose label is known.
    I = d[[f"idc{i}" for i in range(1, 25)]].set_axis(range(24), axis=1); R = pd.read_pickle(C.WORK / "eval/ca_daily.pkl").set_axis(range(24), axis=1); R.index = pd.to_datetime(pd.Index(R.index)); R = R.loc[S.T0:S.T1]; h = lambda X: X.apply(lambda s: s.between(*M.HEALTHY)); want = {(e["unit"], e["start"], e["end"]) for e in ep}; name = lambda q: [[u + 1, str(s.date()), str(e.date())] for u, s, e in sorted(q)]
    out["label"] = dict(note="The register reads its ratio at 8 to 45 A. v6.0's runner guessed 15% to 85% of a clear day, which moved the edge days of three losses. The band now is the register's own, as a share. It was changed after this mismatch was seen. The levels and the three healthy days before a loss were not touched.", losses_register=len(want), healthy_ratio_days_register=int(h(R).sum().sum()))
    for k, band in (("runner", B.BAND), ("runner with the v6.0 band", (.15, .85))):
        L, level = B.daily_ratio(I, day, old, 6, band); got = {(int(x.circuit), x.start, x.end) for x in gap_episodes(L, **level).itertuples() if x.start >= S.T0}; L = L.reindex(R.index)
        out["label"][k] = dict(band=band, level=level, losses=len(got), same_start=len({q[:2] for q in got} & {q[:2] for q in want}), same_start_and_end=len(got & want), only_runner=name(got - want), only_register=name(want - got), healthy_ratio_days=int(h(L).sum().sum()), healthy_in_both=int((h(L) & h(R)).sum().sum()))
    C.save(C.OUT / "eval/parity.json", out); print(json.dumps({k: v for k, v in out.items() if k not in ("runs", "note")}, indent=1))


if __name__ == "__main__": pathlib.Path(sys.argv[3]).write_bytes(pickle.dumps(one(sys.argv[2]))) if sys.argv[1:2] == ["one"] else main()
