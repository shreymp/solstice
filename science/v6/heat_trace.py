"""v6 HeatTrace repeat: at equal light, temperature and sun position, does output differ while panels warm and while they cool, on EVERY circuit, and does knowing it help find a loss?

usage: .venv/bin/python science/v6/heat_trace.py   -> results/v6_1/data/heat.json
matched() is the frozen v3 function, imported. New: seven circuits instead of one, damaged against healthy, TECNALIA modules, and detection gain. Nothing here feeds a decision.
"""
import json, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import roc_auc_score
import common as C
from features import sun
from heattrace import matched
from physics_tests import EP, TEC, rnd, tecnalia

warnings.filterwarnings("ignore")
GOOD = [2, 3, 4]                     # the three Maryland ground circuits that never lost a string
STRICT = lambda z: [z.cosi // .05, z.pm, np.digitize(z.dpoa15, [-.15, -.03, .03, .15])]        # sun angle and half-day together fix time of day within a season
LEVELS = {"light and temperature": lambda z: [], "+ sun angle and half-day": lambda z: [z.cosi // .05, z.pm], "+ whether light is rising or falling": STRICT}


def ground(u):
    f = C.stream("md_ground", u); P, env = C.site("md_ground")[:2]; T = f.t_mod.where(f.t_mod.between(-30, 95)); peer = P.iloc[:, [k for k in GOOD if k != u]].median(axis=1)
    d = pd.DataFrame(dict(y=f.y, peer=peer, poa=f.light, tm=T, t_amb=env["t_amb"], wind=env["wind"], el=f.el, az=f.az, cosi=env["cosi"], day=f.day))
    d["dT15"], d["dT30"], d["tm_mean60"] = T - T.shift(3), T - T.shift(6), T.rolling(12, min_periods=10).mean(); d["dpoa15"], d["poa_sd"] = d.poa / d.poa.shift(3) - 1, d.poa.rolling(6, min_periods=6).std() / d.poa
    d["perf"], d["ratio"], d["pm"], d["yr"] = d.y * 1000 / d.poa, d.y / d.peer, d.az > 180, d.index.tz_convert("Etc/GMT+5").year
    d["loss"] = False
    for e in EP[(EP.source == "md_ground") & (EP.unit == u)].itertuples(): d.loc[pd.Timestamp(e.start):(pd.Timestamp(e.end) if isinstance(e.end, str) else d.index[-1]), "loss"] = True
    return d[(d.poa > 150) & (d.el > 10) & d.notna().all(axis=1) & d.perf.between(.3, 1.4) & (d.peer > .05)]


def day_gain(a, b, day):
    """Relative drop in error from a to b, days resampled."""
    e = pd.DataFrame(dict(a=a, b=b, d=np.asarray(day))).groupby("d").mean().to_numpy(); i = np.random.default_rng(C.SEED).integers(0, len(e), (1000, len(e))); r = 1 - e[i, 1].mean(1) / e[i, 0].mean(1); return rnd([1 - e[:, 1].mean() / e[:, 0].mean(), *np.quantile(r, [.025, .975])])


BASE = ["peer", "poa", "cosi", "el", "tm", "t_amb", "wind", "dpoa15", "poa_sd"]; HEAT = ["dT15", "dT30", "tm_mean60"]


def predict(d):
    """Fit on healthy 2015-16, error on healthy 2017, and separation of 2018 string losses. Target is the gap to the neighbours."""
    tr, te, bad = d[(d.yr <= 2016) & ~d.loss], d[(d.yr == 2017) & ~d.loss], d[(d.yr == 2018) & d.loss]; out, res = {}, {}
    for name, c in (("neighbours, light, temperature, light history", BASE), ("+ warming and cooling history", BASE + HEAT)):
        m = HistGradientBoostingRegressor(max_iter=200, learning_rate=.06, max_leaf_nodes=16, min_samples_leaf=300, random_state=C.SEED).fit(tr[c], (tr.y - tr.peer) / tr.peer); res[name] = [((z.y - z.peer) / z.peer - m.predict(z[c])).to_numpy() if len(z) else None for z in (te, bad)]
    (a, a18), (b, b18) = res.values(); out["error_gain_on_2017"] = day_gain(abs(a), abs(b), te.day); out["error_share_of_output"] = rnd([abs(a).mean(), abs(b).mean()])
    if len(bad) > 1000:                                                     # score every 5 minute reading by how far it sits below expectation; whole days resampled
        lab = np.r_[np.zeros(len(te)), np.ones(len(bad))]; s = pd.DataFrame(dict(y=lab, a=-np.r_[a, a18], b=-np.r_[b, b18])); ix = list(s.groupby(np.r_[np.asarray(te.day), np.asarray(bad.day)]).indices.values()); rng = np.random.default_rng(C.SEED)
        auc = lambda z: (roc_auc_score(z.y, z.a), roc_auc_score(z.y, z.b)); p = auc(s); w = [auc(s.iloc[np.concatenate([ix[j] for j in rng.integers(0, len(ix), len(ix))])]) for _ in range(100)]
        out["detection_auc"] = dict(without_heat=rnd(p[0]), with_heat=rnd(p[1]), gain=rnd([p[1] - p[0], *np.quantile([y - x for x, y in w], [.025, .975])]), loss_days=int(bad.day.nunique()), note="loss dates come from the same power channel, so read only the difference")
    return out


def utfpr_detection():
    """Documented resistance trials, one day held out at a time. The trials follow a daily script, so the heat-only row shows how much of any gain is the clock."""
    f = C.stream("utfpr", 1).copy(); T = f.t_mod.rolling(6, min_periods=3).median(); f["dT15"], f["dT30"], f["tm_mean60"] = T - T.shift(90), T - T.shift(180), T.rolling(360, min_periods=100).mean(); f["ry"], f["rv"], f["ri"] = f.y / f.ref, f.v / f.v_ref, f.i / f.i_ref
    f["t"] = np.nan; reg = json.loads((C.OUT / "data/episodes.json").read_text()); ix = f.index.to_numpy(); clean = np.ones(len(f), bool)
    for m in reg["masks"]: clean &= ~((ix >= m["start"]) & (ix <= m["end"]))
    for e in EP[EP.source == "utfpr"].itertuples():
        k = (ix >= e.start - 60) & (ix < e.end + 60); inner = (ix >= e.start + 60) & (ix < e.end - 60)
        f.loc[k, "t"] = -1; f.loc[inner & (e.type == "series_resistance"), "t"] = 1
    f.loc[f.t.isna() & clean, "t"] = 0; d = f[(f.t >= 0) & (f.light > 800) & f.day.isin(range(9, 17))].dropna(subset=["dT15", "dT30", "tm_mean60", "rv", "ri", "ry"]); d = d[d.day.isin(d[d.t == 1].day.unique())]; R = {}
    sets = {"power against the other string": ["ry"], "+ warming and cooling history": ["ry", "dT15", "dT30", "tm_mean60"], "warming and cooling history alone": ["dT15", "dT30", "tm_mean60"], "voltage and current ratios": ["rv", "ri"], "voltage and current + heat": ["rv", "ri", "dT15", "dT30", "tm_mean60"]}
    for name, c in sets.items():
        a = [roc_auc_score(te.t, HistGradientBoostingClassifier(max_iter=80, max_leaf_nodes=6, min_samples_leaf=60, random_state=C.SEED).fit(tr[c], tr.t).predict_proba(te[c])[:, 1]) for q in sorted(d.day.unique()) for tr, te in [(d[d.day != q], d[d.day == q])]]; R[name] = dict(mean_auc=rnd(np.mean(a)), by_day=rnd(a, 3))
    return dict(n_days=int(d.day.nunique()), n_trials=12, healthy_readings=int((d.t == 0).sum()), trial_readings=int((d.t == 1).sum()), models=R)


def modules():
    """TECNALIA: 15 minute rows (the file alternates 10 and 5 minute steps). Output per light over the datasheet rating, The clock is Spanish wall time: solar noon sits at 13:24 in winter and 14:15 in summer."""
    pmax = dict(JaSolar3=315, NingboSolar=175, TrinaSolar=185, Atersa=330, Photowatt=155); D = tecnalia(); X = {}
    for m, d in D.items():
        d = d[d.index.minute % 15 == 0].asfreq("15min"); d.index = d.index.tz_localize("Europe/Madrid", nonexistent="shift_forward"); el, az, ci, _ = sun(d.index, dict(lat=43.2962, lon=-2.8706, tilt=36, azimuth=180), 1); z = pd.DataFrame(dict(perf=d.p / pmax[m] * 1000 / d.g, poa=d.g, tm=d.tm, el=el, pm=az > 180, cosi=ci, day=d.index.date), index=d.index)
        z["dT15"], z["dpoa15"] = z.tm - z.tm.shift(1), z.poa / z.poa.shift(1) - 1; X[m] = z[(z.poa > 150) & (z.el > 10) & z.notna().all(axis=1)]
    out = {}
    for m in TEC:
        z = X[m]; o = pd.concat([X[k].perf.rename(k) for k in TEC if k != m], axis=1).median(axis=1); z = z.assign(ratio=z.perf / o.reindex(z.index)).dropna(); out[m] = matched(z, ["perf", "ratio"], lambda v: [v.cosi // .1, v.pm])
    return out


def main():
    R = dict(units="percent of output, warming minus cooling, [estimate, low, high], days resampled", ground_healthy_2015_17={}, ground_prediction={}, ground_before_after={})
    for u in range(7):
        d = ground(u); h = d[(d.yr <= 2017) & ~d.loss]; R["ground_healthy_2015_17"][f"circuit {u+1}"] = {k: matched(h, ["perf", "ratio"], x) for k, x in LEVELS.items()}; R["ground_prediction"][f"circuit {u+1}"] = predict(d)
        l = d[(d.yr == 2018) & d.loss]
        if l.day.nunique() > 60: R["ground_before_after"][f"circuit {u+1}"] = dict(healthy_2015_17=R["ground_healthy_2015_17"][f"circuit {u+1}"]["+ sun angle and half-day"]["ratio"], after_string_loss=matched(l, ["ratio"], LEVELS["+ sun angle and half-day"]))
        print("circuit", u + 1, json.dumps({k: dict(perf=rnd(v["perf"], 2), ratio=rnd(v["ratio"], 2), n=v["matched_intervals"], days=v["days"]) for k, v in R["ground_healthy_2015_17"][f"circuit {u+1}"].items()}), json.dumps(R["ground_prediction"][f"circuit {u+1}"]), flush=True)
    R["utfpr_detection"], R["tecnalia_modules"] = utfpr_detection(), modules()
    s = [v["+ whether light is rising or falling"] for v in R["ground_healthy_2015_17"].values()]; sign = lambda c: dict(up=sum(x[c][1] > 0 for x in s), down=sum(x[c][2] < 0 for x in s), unclear=sum(x[c][1] <= 0 <= x[c][2] for x in s))
    R["replication_strictest_match"] = dict(output_per_light=sign("perf"), against_neighbours=sign("ratio"), circuits=7, note="seven circuits share one sky and the same four temperature sensors, so they are not seven independent sites"); C.save(C.OUT / "data/heat.json", R)
    print(json.dumps({k: R[k] for k in ("ground_before_after", "utfpr_detection", "tecnalia_modules", "replication_strictest_match")}, indent=1))


if __name__ == "__main__": main()
