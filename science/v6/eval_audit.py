"""Experiment 4: v5's claims checked from raw decisions.   prepare -> node tools/v6_repro.mjs -> score. Writes only under v6 paths."""
import json, sys, warnings
import numpy as np, pandas as pd
from common import OUT, ROOT, WORK, save, site, causal_brightness
import benchmark as B, v5_partial as V
from features import peer_table, peers_of
from policy import sun_gap
import eval_metrics as M

warnings.filterwarnings("ignore"); FREE = WORK / "eval/free"


def plain_band(P, env, s, i, b):
    """What B.band returns, with Model B taken out: `lo_` is infinite, so the alert rule is only '10% under the neighbours for 15 minutes'."""
    f = peer_table(P, peers_of(i, P.shape[1]), s, env); ok = (f.el > 5) & (f.m > .05) & (f.n_peers >= 3)
    f["lo"], f["hi_"], f["lo_"], f["y"], f["az"] = np.nan, np.nan, np.inf, P.iloc[:, i].to_numpy(), env["az"]; f["ok"] = ok & np.isfinite(f.y); return f


def prepare():
    """v5's own prepare(), with both models removed from the alert list and every output sent to a v6 folder."""
    FREE.mkdir(parents=True, exist_ok=True); beam = B.canopy_beam
    B._band, B.close_times, V.WORK, V.OUT = plain_band, (lambda *a, **k: {}), FREE, FREE
    B.canopy_beam = lambda d, day, src: beam(d, day, "measured" if src == "measured" else "brightness"); V.prepare()


DEC = WORK / "eval/repro_decisions.json"; ACT = dict(close="close", hold="hold", wait="open")


def decisions():
    """Long table of every repeated decision: set, site, id, kind, cluster, method, act, days after the alert seemed to clear."""
    D, rows = json.loads(DEC.read_text()), []
    for st, sites in D.items():
        lab = json.loads(((ROOT / "results/v5") if st == "v5 alerts" else FREE).joinpath("partial_labels.json").read_text())
        for key, E in sites.items():
            for i, r in E.items():
                l = lab[key][i]; rows += [dict(set=st, site=key, id=i, kind=l["kind"], cluster=l["cluster"], method=m, act=ACT[v[0]], days=(v[1] - l["clear"]) / 288, code=v[2]) for m, v in r.items() if m not in ("kind", "mix")]
    return pd.DataFrame(rows), D


def maryland_clears():
    """How each of the 348 continuing shadows came to look clear. Rules: docs/V6_PROTOCOL.md section D, fixed before this was run."""
    P, env, s, day, d = B.load("md_canopy"); f = plain_band(P, env, s, 0, None); f["day"] = np.asarray(day); beam = B.canopy_beam(d, day, "measured")[0]; lab = json.loads((ROOT / "results/v5/partial_labels.json").read_text())["md_canopy"]
    low = B.in_runs((f.ok & (f.m >= .2) & (f.y <= .9 * f.m)).to_numpy()); el, az, m = f.el.to_numpy(), f.az.to_numpy(), f.m.to_numpy(); rows = []
    for i, l in lab.items():
        if l["kind"] != "persistent": continue
        a, c = l["start"], l["clear"]; at, cl = slice(a - 2, a + 1), slice(c - 3, c); back = np.arange(max(0, a - 14 * 288), c - 3); ev = back[low[back]]; med = lambda x, k: float(np.nanmedian(x[k])) if np.isfinite(x[k]).any() else np.nan
        ba, bc, gap = med(beam, at), med(beam, cl), float(sun_gap(med(el, cl), med(az, cl), el[ev], az[ev]).min())
        why = "unobservable" if not (np.isfinite(ba) and np.isfinite(bc)) else "sun moved out of the shadow" if gap > 5 else "cloud or lost beam, independently seen" if bc < .5 * ba else "cleared with beam still present"
        rows.append(dict(id=i, same_day=bool(day[a] == day[c - 1]), why=why, sun_gap=gap, beam_alert=ba, beam_clear=bc, neighbours_clear_over_alert=med(m, cl) / med(m, at), hour=P.index[c - 1].tz_convert("Etc/GMT+5").hour))
    x = pd.DataFrame(rows); t = x.groupby(["same_day", "why"]).size()
    return dict(alerts=len(x), circuits=1, buildings=1, weeks=len({l["cluster"] for l in lab.values() if l["kind"] == "persistent"}), same_day=int(x.same_day.sum()), later_day=int((~x.same_day).sum()), later_day_before_9am=int((~x.same_day & (x.hour < 9)).sum()), same_day_neighbours_under_60_percent=int((x.same_day & (x.neighbours_clear_over_alert < .6)).sum()),
                breakdown=[dict(same_day=bool(a), why=b, n=int(n)) for (a, b), n in t.items()], median_beam_at_alert_and_clear=x.groupby("why")[["beam_alert", "beam_clear"]].median().round(2).to_dict("index"))


def california(X, D):
    """Past peer brightness against the full-record index, and the app's router against forced partial routing, case by case."""
    P, env, s, day, d = B.load("ca_2107"); full = B.beam_ca(P, env, s); E = D["v5 alerts"]["ca_2107"]; lab = json.loads((ROOT / "results/v5/partial_labels.json").read_text())["ca_2107"]; when = lambda i: str(P.index[i])[:16]; rows, gap = [], []
    for i, r in E.items():
        o, n, ro, l = r["learned @ full-record brightness"], r["learned @ past peer brightness"], r["app router"], lab[i]
        rows.append(dict(id=i, kind=l["kind"], cleared_utc=when(l["clear"]), full_record=[o[0], when(o[1])], past_peers=[n[0], when(n[1])], same_action=o[0] == n[0], shift_hours=(n[1] - o[1]) / 12, same_retests=o[3] == n[3],
                         routed_as=r["kind"], router=[ro[0], when(ro[1])], router_extra_days=(ro[1] - o[1]) / 288, full_stop_readings=r["mix"]["evidence_full_stop"], loss_readings=r["mix"]["evidence"], median_loss=r["mix"]["loss"], stops_utc=[when(k) for k in r["mix"]["stops"]], hours_from_stop_to_clear=[(l["clear"] - k) / 12 for k in r["mix"]["stops"]]))
    for u in {int(l["cluster"]) for l in lab.values()}:
        q = causal_brightness(plain_band(P, env, s, u, None).m.to_numpy(), env["clear"], env["el"], day); k = np.isfinite(q) & (env["el"] > 20); gap.append(float(np.median(np.abs(q[k] - full[k]))))
    t = pd.DataFrame(rows); st = t[t.routed_as == "stop"]
    return dict(cases=rows, brightness=dict(same_action=int(t.same_action.sum()), same_time=int((t.shift_hours == 0).sum()), n=len(t), largest_shift_hours=float(t.shift_hours.abs().max()), changed=t[~t.same_action | (t.shift_hours != 0)].id.tolist(), median_abs_difference_in_index=float(np.median(gap))),
                router=dict(routed_as_stop=len(st), of_which_restored=int((st.kind == "restored").sum()), continuing_routed_as_stop=int((st.kind == "persistent").sum()), all_stops_within_hours_of_clearing=float(max((h for v in st.hours_from_stop_to_clear for h in v), default=0)),
                            median_extra_days=float(st.router_extra_days.median()), same_action_as_forced_partial=int((t.router.str[0] == t.full_record.str[0]).sum()), share_of_loss_readings_that_were_full_stops=[float(x) for x in (st.full_stop_readings / st.loss_readings)], repair_dates=sorted({v[0][:10] for v in st.stops_utc})))


def meter():
    m = pd.read_csv(ROOT / "data/raw/2107/2107_meter_15m_data.csv", index_col=0, parse_dates=True).iloc[:, 0]; ix = m.index.tz_localize("America/Los_Angeles", ambiguous="NaT", nonexistent="NaT"); m = m[~ix.isna()]; m.index = ix[~ix.isna()].tz_convert("UTC"); return m[~m.index.duplicated()]


def common_stops():
    """At least half of the inverters silent together for 15 minutes with the sun above 20 degrees. The light sensor and the revenue meter say what happened."""
    P, env, s, day, d = B.load("ca_2107"); A = P.to_numpy(float); sun = env["el"] > 20; gone, zero = np.isnan(A).sum(1) >= 12, (A < .02).sum(1) >= 12
    q15 = lambda x: pd.Series(x, P.index).resample("15min").mean(); ac, poa = q15(np.where(np.isfinite(A).sum(1) >= 22, np.nansum(A, 1), np.nan)) * 37.2, q15(d.poa.to_numpy()); m0 = meter(); lag = {k: float(ac.corr(m0.reindex(ac.index + pd.Timedelta(minutes=15 * k)).set_axis(ac.index))) for k in (-1, 0, 1, 2)}; best = max(lag, key=lag.get)
    M = m0.reindex(ac.index + pd.Timedelta(minutes=15 * best)).set_axis(ac.index); quiet = q15((gone | zero).astype(float)) == 0; k = quiet & (poa > 200) & (M > 0); scale = (M / poa).where(k).rolling(96 * 30, min_periods=200).median().shift(1); seen = M / (scale * poa); rows = []
    for name, z in (("reads zero", zero & ~gone), ("no reading", gone)):
        z = B.in_runs(z & sun) if (z & sun).any() else z & sun; i = np.flatnonzero(z)
        for g in np.split(i, np.flatnonzero(np.diff(i) > 12) + 1) if len(i) else []:
            a, b = P.index[g[0]], P.index[g[-1]]; w = slice(a.floor("15min") + pd.Timedelta("15min"), b.floor("15min")); w = slice(a.floor("15min"), b.floor("15min")) if len(seen.loc[w]) == 0 else w; light, share = float(np.nanmedian(d.poa.to_numpy()[g])) if np.isfinite(d.poa.to_numpy()[g]).any() else np.nan, float(seen.loc[w].median())
            what = "light really low" if light < 150 else "cannot tell" if not np.isfinite(share) else "site lost power" if share < .2 else "logger only" if share > .6 else "cannot tell"
            rows.append(dict(start=str(a), hours=len(g) / 12, sign=name, most_inverters=int((np.isnan(A[g]) if name == "no reading" else A[g] < .02).sum(1).max()), light=light, meter_share_of_expected=share, what=what, peers_still_usable=bool(np.isfinite(A[g]).sum(1).min() >= 12 and name == "no reading")))
    x = pd.DataFrame(rows); return dict(rule="docs/V6_PROTOCOL.md section D", meter_lag_correlation={f"{15*k} min": round(v, 4) for k, v in lag.items()}, meter_lag_used_minutes=15 * best, events=len(x), hours=float(x.hours.sum()), by_kind=[dict(sign=a, what=b, n=len(g), hours=round(float(g.hours.sum()), 1)) for (a, b), g in x.groupby(["sign", "what"])], in_score_period=int((x.start >= "2021-06-15").sum()), events_list=rows)


def score():
    X, D = decisions(); V5 = X[X.set == "v5 alerts"]; R = dict(note="Every number is recomputed from raw decisions of the unchanged v5 engine (tools/v6_repro.mjs). Development data, outcomes known.", tables={})
    for (st, key), x in X.groupby(["set", "site"]): R["tables"][f"{st} | {key}"] = {m: M.score_recovery(x, m) for m in x.method.unique()}
    old = json.loads((ROOT / "results/v5/partial_decisions.json").read_text()); same = tot = 0
    for key, o in old.items():
        light = "Model A" if key == "md_canopy" else "full-record brightness"
        for j, m in enumerate(o["methods"]):
            n = f"{m} @ {light}" if f"{m} @ {light}" in next(iter(D["v5 alerts"][key].values())) else m
            for i, v in o["decisions"].items():
                if n in D["v5 alerts"][key][i]: tot += 1; w = D["v5 alerts"][key][i][n]; same += [w[0][0], w[1]] == v[j][:2]
    R["agreement_with_frozen_v5_decisions"] = dict(same=same, of=tot); md, ca = V5[V5.site == "md_canopy"], V5[V5.site == "ca_2107"]; L, LC = "learned @ Model A", "learned @ full-record brightness"
    R["maryland_learned_minus_rival"] = {m: M.compare_recovery(md, L, m, "persistent") for m in ("fixed0.005 @ Model A", "fixed0.01 @ Model A", "fixed0.02 @ Model A", "fixed0.005 @ past peer brightness", "fixed0.01 @ past peer brightness", "match2_0.1", "match5_0.2", "W5|loss", "learned @ past peer brightness", "learned, selection removed")}
    R["california_learned_minus_rival"] = {k: {m: M.compare_recovery(ca, LC, m, k) for m in ("fixed0.005 @ full-record brightness", "fixed0.01 @ full-record brightness", "fixed0.01 @ past peer brightness", "match2_0.1", "bright-light check", "W5|loss", "app router")} for k in ("restored",)}
    R["maryland_clears"], R["california"], R["common_stops"] = maryland_clears(), california(ca, D), common_stops(); save(OUT / "eval/audit.json", R)
    print(json.dumps({k: R[k] for k in ("agreement_with_frozen_v5_decisions", "maryland_clears")}, indent=1)); print({k: v for k, v in R["california"].items() if k != "cases"}); print({k: v for k, v in R["common_stops"].items() if k != "events_list"})
    for k, v in {**R["maryland_learned_minus_rival"], **R["california_learned_minus_rival"]["restored"]}.items(): print(k, v["held_difference"], v["closed_difference"], v["days_to_close_difference_where_both"])


if __name__ == "__main__": {"prepare": prepare, "score": score}[sys.argv[1]]()
