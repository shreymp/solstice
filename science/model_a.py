"""Model A: fraction of plane-of-array light arriving as direct beam, q = 1 - diffuse/global, both on the same tilt.

Trained only on La Reunion days without any intervention. Inputs come from ONE reference circuit's power and solar
geometry. Then tested, with no refitting, on NIST Maryland against a pyrheliometer it has never seen.
Commands: train
"""
import json, pathlib, sys, time, warnings
import joblib
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from data import WORK, split_days, to5
from solar import clear_poa, cos_incidence, position

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = 20261222
RE = dict(lat=-20.90126, lon=55.48422, tilt=26, azimuth=20)   # azimuth inferred from sensor consistency, docs/DATA.md
MD = dict(lat=39.1319, lon=-77.2141, tilt=20, azimuth=180)
FAST = ["k", "el", "cosi", "d1", "d5", "d15", "sd5", "sd15", "rng5", "rng15", "kmax60"]
COARSE = ["k", "el", "cosi", "d5", "d15", "sd30", "rng30", "kmax60"]
NATIVE = FAST + ["cv1"]
QS = (0.05, 0.5, 0.95)
PARAMS = dict(max_iter=300, learning_rate=0.06, max_leaf_nodes=24, min_samples_leaf=200, l2_regularization=5.0, random_state=SEED,
              early_stopping=False)


def reference_scale(kraw, day):
    """Per-day scale from the PREVIOUS 60 days only: 98th percentile of power over clear-sky light."""
    d = pd.Series(np.asarray(kraw)).groupby(np.asarray(day)).apply(lambda x: x.dropna().to_numpy())
    out = {}
    keys = list(d.index)
    for i, k in enumerate(keys):
        past = [d.iloc[j] for j in range(max(0, i - 60), i) if len(d.iloc[j])]
        v = np.concatenate(past) if past else np.array([])
        out[k] = np.quantile(v, .98) if len(past) >= 20 and len(v) > 2000 / 5 else np.nan
    return pd.Series(out).reindex(np.asarray(day)).to_numpy()


def feats(p, site, day, step, cv=None):
    s = p.index.as_unit("s").astype("int64").to_numpy() + step * 30
    el, az = position(s, site["lat"], site["lon"])
    ci = cos_incidence(el, az, site["tilt"], site["azimuth"])
    raw = p / np.maximum(clear_poa(el, ci), 20)
    k = raw / reference_scale(raw.where(el > 20), day)
    lag = lambda m: k.shift(round(m / step))
    def roll(m):
        n = round(m / step) + (step == 5)
        return k.rolling(n, min_periods=max(2, int(np.ceil(n * .8))))
    f = pd.DataFrame({"k": k, "el": el, "cosi": ci, "d5": k - lag(5), "d15": k - lag(15), "kmax60": roll(60).max()}, index=p.index)
    if step == 1:
        f["d1"] = k - lag(1)
        for m in (5, 15):
            f[f"sd{m}"], f[f"rng{m}"] = roll(m).std(ddof=0), roll(m).max() - roll(m).min()
        f["cv1"] = cv if cv is not None else np.nan
    else:
        f["sd30"], f["rng30"] = roll(30).std(ddof=0), roll(30).max() - roll(30).min()
    return f


def reunion(step):
    d = pd.read_parquet(WORK / "re_reunion_1min.parquet").asfreq("1min")
    if step == 5:
        d = to5(d[["p2", "dti", "gti", "fault", "n_s"]])
    day = np.asarray(d.index.tz_convert("Etc/GMT-4").date)
    f = feats(d.p2, RE, day, step, (d.p2_sd / d.p2) if step == 1 else None)
    f["q"], f["gti"], f["day"], f["fault"] = 1 - d.dti / d.gti, d.gti, day, d.fault
    n0 = int(d.gti.notna().sum())
    why = {"sensor minutes": n0, "low light (<100 W/m2 or sun <10 deg)": int((d.gti.notna() & ~((d.gti >= 100) & (f.el > 10))).sum()),
           "impossible (diffuse > global)": int((f.q < 0).sum()), "no reference power or history": int(((d.gti >= 100) & (f.el > 10) & f.k.isna()).sum())}
    f = f[(d.gti >= 100) & (f.el > 10) & (f.q >= 0) & f.k.notna() & f.q.notna()]
    return f, why


def canopy_reference():
    """Orientation-corrected median of six Canopy circuits (circuit 1 is shaded by a building), as one reference."""
    from data import orientation
    from sites import SITES
    s, g = SITES["md_canopy"], pd.read_parquet(WORK / "nist_canopy_1min.parquet")
    P = g[[f"p{i}" for i in range(1, 8)]] / np.array(s["capacity_kw"])
    P = P.div(orientation(g, s["east_share"]))
    return pd.DataFrame({"p3": P.iloc[:, 1:].median(axis=1), "poa": (g.poa_east + g.poa_west) / 2})


def maryland(step, array="ground"):
    site = MD if array == "ground" else dict(lat=39.1385, lon=-77.2155, tilt=5, azimuth=180)
    g = pd.read_parquet(WORK / "nist_ground_1min.parquet") if array == "ground" else canopy_reference()
    w = pd.read_parquet(WORK / "nist_ws_2_1min.parquet")
    d = pd.DataFrame({"p": g.p3, "poa": g.poa}).join(w[["dni2", "dhi2", "ghi2", "snow", "trk"]]).asfreq("1min")
    if step == 5:
        d = to5(d)
    day = np.asarray(d.index.tz_convert("Etc/GMT+5").date)
    f = feats(d.p, site, day, step)
    s = d.index.as_unit("s").astype("int64").to_numpy() + step * 30
    el, az = position(s, 39.1374, -77.2187)
    f["q"] = (d.dni2.clip(lower=0) * f.cosi / d.poa).clip(0, 1)
    f["poa"], f["day"] = d.poa, day
    closure = (d.dni2 * np.sin(np.radians(el)) + d.dhi2) / d.ghi2
    ok = (d.poa >= 100) & (f.el > 10) & f.k.notna() & closure.between(.93, 1.10) & ~(d.snow > 1)
    why = {"sun-up minutes": int(((d.poa >= 100) & (f.el > 10)).sum()), "kept": int(ok.sum()),
           "failed beam+diffuse=global check": int(((d.poa >= 100) & (f.el > 10) & ~closure.between(.93, 1.10)).sum())}
    return f[ok], why


def metrics(q, p, day):
    e = p - q
    g = pd.Series(np.abs(e)).groupby(np.asarray(day)).mean().to_numpy()
    b = g[np.random.default_rng(SEED).integers(0, len(g), (1000, len(g)))].mean(1)
    return dict(mae_pp=float(100 * np.abs(e).mean()), day_mae_ci_pp=[float(100 * x) for x in np.quantile(b, [.025, .975])], bias_pp=float(100 * e.mean()),
                share_error_over_20pp=float((np.abs(e) > .2).mean()), rows=int(len(e)), days=int(len(g)))


def lookup(tr):
    eb, kb = np.arange(10, 95, 10), np.arange(0, 1.6, .1)
    t = tr.groupby([np.digitize(tr.el, eb), np.digitize(tr.k, kb)]).q.median()
    m = tr.q.median()
    return lambda d: pd.Series(list(zip(np.digitize(d.el, eb), np.digitize(d.k, kb)))).map(t).fillna(m).to_numpy()


def fit(tr, cols):
    X = tr[cols].to_numpy("float32")
    return {q: HistGradientBoostingRegressor(loss="quantile", quantile=q, **PARAMS).fit(X, tr.q) for q in QS}


def pred(ms, d, cols):
    return np.clip(np.sort(np.column_stack([ms[q].predict(d[cols].to_numpy("float32")) for q in QS]), 1), 0, 1)


def train():
    t0, res = time.time(), {}
    for name, step, cols in (("native", 1, NATIVE), ("fast", 1, FAST), ("coarse", 5, COARSE)):
        f, why = reunion(step)
        bad = set(f.day[f.fault > 0])
        h = f[~f.day.isin(bad)]
        sp = split_days(h.day.to_numpy())
        part = {k: h[h.day.isin(set(v))] for k, v in sp.items()}
        tr, cal, te = part["train"], part["cal"], part["test"]
        tr = tr.sample(min(len(tr), 400_000), random_state=SEED)
        ms = fit(tr, cols)
        pc = pred(ms, cal, cols)
        s = np.maximum(pc[:, 0] - cal.q, cal.q - pc[:, 2])
        c = float(np.quantile(s, .9))
        lk = lookup(tr)
        mu, sd = tr[cols].mean(), tr[cols].std()
        z = lambda d: ((d[cols].fillna(mu) - mu) / sd).to_numpy()
        rg = Ridge(10.).fit(z(tr), tr.q)
        vcol = "sd15" if step == 1 else "sd30"
        vb = pd.qcut(tr[vcol], 20, duplicates="drop", retbins=True)[1]
        vt = tr.q.groupby(np.digitize(tr[vcol], vb)).median()
        var = lambda d: pd.Series(np.digitize(d[vcol], vb)).map(vt).fillna(tr.q.median()).to_numpy()
        def block(d):
            p = pred(ms, d, cols)
            r = {"boosted trees": {**metrics(d.q.to_numpy(), p[:, 1], d.day), "coverage90": float(((d.q >= p[:, 0] - c) & (d.q <= p[:, 2] + c)).mean()),
                                   "mean_width_pp": float(100 * (np.minimum(p[:, 2] + c, 1) - np.maximum(p[:, 0] - c, 0)).mean())},
                 "solar angle and power lookup": metrics(d.q.to_numpy(), lk(d), d.day),
                 "ridge regression": metrics(d.q.to_numpy(), np.clip(rg.predict(z(d)), 0, 1), d.day),
                 "recent variability rule": metrics(d.q.to_numpy(), var(d), d.day)}
            return r
        R = {"exclusions": why, "split_days": {k: [str(v[0]), str(v[-1]), len(v)] for k, v in sp.items()}, "intervention_days_removed": len(bad),
             "conformal": c, "la_reunion_test": block(te)}
        if name != "native":
            m, w2 = maryland(step)
            mm = m.sample(min(len(m), 400_000), random_state=SEED)
            R["maryland_exclusions"], R["maryland_transfer"] = w2, block(mm)
            b = pd.cut(mm.poa, [100, 300, 600, 900, 1500]); pp = pred(ms, mm, cols)[:, 1]
            R["maryland_mae_pp_by_brightness"] = {str(k): round(float(v), 2) for k, v in (100 * np.abs(pp - mm.q)).groupby(b).mean().items()}
            mo = pd.to_datetime(pd.Series(mm.day.to_numpy())).dt.quarter.to_numpy()
            R["maryland_mae_pp_by_quarter"] = {f"Q{k}": round(float(v), 2) for k, v in (100 * np.abs(pp - mm.q)).groupby(mo).mean().items()}
        joblib.dump({"models": ms, "cols": cols, "conformal": c, "step": step}, ROOT / f"models/model_a_{name}.joblib")
        res[name] = R
        print("==", name, json.dumps({k: v for k, v in R.items() if k not in ()}, indent=1), flush=True)
    res["runtime_s"] = round(time.time() - t0)
    (ROOT / "results/model_a.json").write_text(json.dumps(res, indent=1))


def us():
    """Add Maryland 2015-2016 to training, calibrate on 2017, test once on 2018 (Ground, then Canopy as a second array)."""
    res = {}
    for name, step, cols in (("us_fast", 1, FAST), ("us_coarse", 5, COARSE)):
        f, _ = reunion(step)
        h = f[~f.day.isin(set(f.day[f.fault > 0]))]
        re_tr = h[h.day.isin(set(split_days(h.day.to_numpy())["train"]))]
        m, _ = maryland(step)
        y = pd.to_datetime(m.day).dt.year.to_numpy()
        can, _ = maryland(step, "canopy")
        cy = pd.to_datetime(can.day).dt.year.to_numpy()
        n = 300_000 if step == 1 else 100_000
        pick = lambda d: d.sample(min(n, len(d)), random_state=SEED)
        cal = pick(m[y == 2017])
        for label, tr in (("La Reunion only", pick(re_tr)), ("Maryland 2015-16 only", pick(m[y <= 2016])),
                          ("both", pd.concat([pick(re_tr), pick(m[y <= 2016])]))):
            ms = fit(tr, cols); pc = pred(ms, cal, cols)
            c = float(np.quantile(np.maximum(pc[:, 0] - cal.q, cal.q - pc[:, 2]), .9)); lk = lookup(tr)
            out = {"conformal": c}
            for where, te in (("ground_2018", pick(m[y == 2018])), ("canopy_2018", pick(can[cy == 2018]))):
                p = pred(ms, te, cols)
                lo, hi = np.maximum(p[:, 0] - c, 0), np.minimum(p[:, 2] + c, 1)
                out[where] = {"trees": {**metrics(te.q.to_numpy(), p[:, 1], te.day), "coverage90": float(((te.q >= lo) & (te.q <= hi)).mean()),
                              "mean_width_pp": float(100 * (hi - lo).mean())}, "lookup": metrics(te.q.to_numpy(), lk(te), te.day)}
            res[f"{name} | {label}"] = out
            print(name, label, {w: {k: (round(v["mae_pp"], 2), round(v.get("coverage90", 0), 3), round(v.get("mean_width_pp", 0), 1)) for k, v in o.items()} for w, o in out.items() if w != "conformal"}, flush=True)
            if label == "both":
                joblib.dump({"models": ms, "cols": cols, "conformal": c, "step": step}, ROOT / f"models/model_a_{name}.joblib")
    (ROOT / "results/model_a_us.json").write_text(json.dumps(res, indent=1))


def us_late():
    """Same recipe with the years swapped: La Reunion plus Maryland 2018, calibrated on 2017. Used only to test the
    retest policy on Maryland 2015-2016, which this model has not seen."""
    f, _ = reunion(5)
    h = f[~f.day.isin(set(f.day[f.fault > 0]))]
    re_tr = h[h.day.isin(set(split_days(h.day.to_numpy())["train"]))]
    m, _ = maryland(5)
    y = pd.to_datetime(m.day).dt.year.to_numpy()
    pick = lambda d: d.sample(min(100_000, len(d)), random_state=SEED)
    ms, cal = fit(pd.concat([pick(re_tr), pick(m[y == 2018])]), COARSE), pick(m[y == 2017])
    pc = pred(ms, cal, COARSE)
    c = float(np.quantile(np.maximum(pc[:, 0] - cal.q, cal.q - pc[:, 2]), .9))
    joblib.dump({"models": ms, "cols": COARSE, "conformal": c, "step": 5}, ROOT / "models/model_a_us_late.joblib")
    print("us_late conformal", c)


if __name__ == "__main__":
    globals()[sys.argv[1]]()
