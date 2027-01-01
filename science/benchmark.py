"""Decision benchmark: when would each method have closed the alert, and was the loss still there?

A method watches from the alert for 7 days. 'Persistent' cases still have the loss, so any close is a false reassurance.
'Restored' cases start on the first healthy day, so the number of days to a close is the cost of caution.
"""
import json, pathlib, sys, warnings
import joblib
import numpy as np, pandas as pd
from data import WORK, load, split_days
from features import peer_table, peers_of, sun
from labels import ca_daily, ca_episodes
from model_b import predict, widen
from policy import NEED, OK_RATIO, WIN, can_test, judge, sun_gap, windows

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
MATCH_NEAR = 2.0   # sun tolerance of the simple matching baseline, set separately from the policy's own
STEP, HORIZON = pd.Timedelta("5min"), pd.Timedelta("7D")
METHODS = ("immediate acceptance", "wait 24 hours", "bright-light rule", "simple matching", "expected-output model alone", "CloudProbe combined")


_BAND = {}


def band(P, env, s, i, b):
    k = (s["name"], i)
    if k not in _BAND:
        _BAND[k] = _band(P, env, s, i, b)
    return _BAND[k].copy()


def _band(P, env, s, i, b):
    f = peer_table(P, peers_of(i, P.shape[1]), s, env)
    p = widen(predict(b["models"], f, b["features"]), b["conformal"])
    ok = (f.el > 5) & (f.m > .05) & (f.n_peers >= 3)
    f["lo"], f["hi_"] = np.where(ok, p[:, 0], np.nan), np.where(ok, p[:, 2], np.nan)
    f["lo_"] = f.lo
    f["y"], f["az"] = P.iloc[:, i].to_numpy(), env["az"]
    f["ok"] = ok & np.isfinite(f.y)
    return f


def find_alert(f, a, z):
    """First run of 3 intervals in [a, z) where the target is at least 10% low, outside the band, in useful light."""
    g = f.loc[a:z]
    r = g.y / g.m
    k = (g.ok & (g.m >= .2) & (r <= .90) & (g.y < g.lo_)).to_numpy()
    run = k[2:] & k[1:-1] & k[:-2]
    if not run.any():
        return None
    j = int(np.flatnonzero(run)[0]) + 2
    w = g.iloc[j - 2: j + 1]
    return dict(t=g.index[j], loss=float(1 - (w.y / w.m).median()), m=float(w.m.median()), beam=float(w.beam.median()), el=float(w.el.median()), az=float(w.az.median()))


def evidence(f, a, z):
    """Every interval in [a, z) where the loss was visible. Order is time, so evidence only accumulates."""
    g = f.loc[a: z - STEP]
    r = g.y / g.m
    low = (g.ok & (g.m >= .2) & (r <= .90) & (g.y < g.lo_)).to_numpy()
    g = g[in_runs(low)]
    return dict(t=ns(g.index), loss=(1 - g.y / g.m).to_numpy(), m=g.m.to_numpy(), beam=g.beam.to_numpy(float), el=g.el.to_numpy(), az=g.az.to_numpy())


def in_runs(low, n=3):
    """Keep only readings inside a run of at least n in a row. One stray low reading is not evidence of a loss."""
    b = np.concatenate([[0], np.diff(low.astype(int)) != 0]).cumsum()
    return low & (np.bincount(b, minlength=b.max() + 1)[b] >= n)


def ns(ix):
    return ix.as_unit("s").astype("int64").to_numpy()


def close_times(f, alert, start, days=2, need_all=(0, 1, 2, 3), detail=False):
    """Streaming decisions in [start, start + 7 days). Returns the close time of each method, or None if unresolved."""
    g = f.loc[start: start + HORIZON - STEP]
    r, day = (g.y / g.m).to_numpy(), np.asarray(g.day)
    up = (g.ok & (r >= OK_RATIO)).to_numpy()
    three = np.zeros(len(g), bool); three[2:] = up[2:] & up[1:-1] & up[:-2]
    first = lambda x: g.index[np.flatnonzero(x)[0]] + STEP if x.any() else None
    out = {"immediate acceptance": first(three)}
    ap = out["immediate acceptance"]
    out["wait 24 hours"] = first(three & (g.index >= ap + pd.Timedelta("24h"))) if ap is not None else None
    out["bright-light rule"] = first(three & (g.m >= .5).to_numpy())
    m, lo, hi, y = (g[c].to_numpy() for c in ("m", "lo_", "hi_", "y"))
    ev, t = evidence(f, max(alert["t"] - 2 * STEP, start - HORIZON), start + HORIZON), ns(g.index)
    el, az = g.el.to_numpy(), g.az.to_numpy()
    near = ((ev["t"][None, :] < t[:, None]) & (np.abs(m[:, None] / ev["m"][None, :] - 1) <= .10)
            & (sun_gap(el[:, None], az[:, None], ev["el"][None, :], ev["az"][None, :]) <= MATCH_NEAR)).any(1)
    T = can_test(ev, t, m, lo, hi, g.beam_lo.to_numpy(float), el, az)
    ok = g.ok.to_numpy()
    rules = {"simple matching": (ok & near, OK_RATIO * m),
             "expected-output model alone": (ok & T[:, 0], lo),
             "CloudProbe combined": (ok & T[:, list(need_all)].all(1), lo)}
    info = {}
    for k, (q, floor) in rules.items():
        good, when, log, prev = 0, None, [], None
        W = windows(q, day)
        out["days " + k] = len(W)
        out["first " + k] = (g.index[W[0]] + STEP - start).total_seconds() / 3600 if W else np.nan
        for e in W:
            v = judge(y, floor, q, e)
            log.append((g.index[e] + STEP, v))
            if prev is not None and k == "CloudProbe combined" and ((ev["t"] > t[prev]) & (ev["t"] <= t[e])).any():
                good = 0   # the loss was seen again between two passing retests, so start over
            prev = e
            good = good + 1 if v == "back" else 0   # a low retest starts the count again
            if good == days:
                when = g.index[e] + STEP; break
        out[k], info[k] = when, log
    return (out, info) if detail else out


def beam_ca(P, env, site):
    """California has no measured beam share. This is a BRIGHTNESS index (neighbours over clear-sky), not a beam share."""
    m = P.median(axis=1).to_numpy()
    k = m * 1000 / np.maximum(env["clear"], 20)
    return np.clip(k / np.nanquantile(k[env["el"] > 20], .95), 0, 1)


def ca(days=2, need_all=(0, 1, 2, 3)):
    P, env, s, day, d = load("ca_2107")
    b = joblib.load(ROOT / "models/model_b_pooled.joblib")
    beam = beam_ca(P, env, s)
    ep = ca_episodes(ca_daily(d))
    train_end = max(split_days(day)["train"])
    rows, F = [], {}
    for _, e in ep.iterrows():
        i = int(e.circuit) - 1
        if i not in F:
            F[i] = band(P, env, s, i, b); F[i]["beam"], F[i]["beam_lo"], F[i]["day"] = beam, beam, np.asarray(day)
        f = F[i]
        ts = lambda x: pd.Timestamp(x, tz="America/Los_Angeles").tz_convert("UTC")
        a = find_alert(f, ts(e.start), ts(e.end) + pd.Timedelta("1D"))
        base = dict(unit=f"inverter {e.circuit}", episode=f"{e.circuit}-{e.start}", block="after training" if e.start > train_end else "training years")
        if a is None:
            rows.append({**base, "kind": "no alert raised"}); continue
        end = ts(e.end) + pd.Timedelta("1D")
        if a["t"] + HORIZON <= end:
            rows.append({**base, "kind": "persistent", "start": a["t"], "loss": a["loss"], **close_times(f, a, a["t"] + STEP, days, need_all)})
        if e.restored is not None:
            rows.append({**base, "kind": "restored", "start": ts(e.restored), "loss": a["loss"], **close_times(f, a, ts(e.restored), days, need_all)})
    return pd.DataFrame(rows)


def canopy_beam(d, day, source):
    """Direct share of tilted light at NIST: measured by pyrheliometer, estimated by Model A, or brightness only.
    Returns the best estimate (for past evidence) and a cautious lower bound (for planning a test)."""
    if source == "measured":
        w = pd.read_parquet(WORK / "nist_ws_2_1min.parquet")[["dni2"]].resample("5min").mean().dni2.reindex(d.index)
        poa = (d.poa_east + d.poa_west) / 2
        el, az, ci, _ = sun(d.index, dict(lat=39.1385, lon=-77.2155, tilt=5, azimuth=180), 5)
        q = (w.clip(lower=0) * ci / poa.where(poa > 20)).clip(0, 1).to_numpy()
        return q, q
    if source.startswith("model"):
        import model_a as A
        c = A.canopy_reference().asfreq("1min")
        from data import to5
        c5 = to5(c)
        b = joblib.load(ROOT / {"model": "models/model_a_us_coarse.joblib", "model, no Maryland": "models/model_a_coarse.joblib",
                                "model, Maryland 2017-18": "models/model_a_us_late.joblib"}[source])
        f = A.feats(c5.p3, dict(lat=39.1385, lon=-77.2155, tilt=5, azimuth=180), np.asarray(c5.index.tz_convert("Etc/GMT+5").date), 5)
        p = A.pred(b["models"], f, b["cols"])
        z = lambda q: pd.Series(np.where(f.k.notna(), q, np.nan), c5.index).reindex(d.index).to_numpy()
        return z(p[:, 1]), z(np.clip(p[:, 0] - b["conformal"], 0, 1))
    q = beam_ca(*load("md_canopy")[:3])
    return q, q


def shade(source="model", days=2, need_all=(0, 1, 2, 3), circuits=(0,), years=(2017, 2018), expected="pooled"):
    """Each day with an afternoon alert on Canopy circuit 1. Label: the same loss is seen again at the same sun position
    under measured beam within the next 7 days, read from the pyrheliometer."""
    P, env, s, day, d = load("md_canopy")
    b = joblib.load(ROOT / f"models/model_b_{expected}.joblib")
    _BAND.clear() if expected != "pooled" else None
    meas = canopy_beam(d, day, "measured")[0]
    beam, beam_lo = canopy_beam(d, day, source)
    yr = pd.to_datetime(np.asarray(day)).year.to_numpy()
    rows = []
    for i in circuits:
        f = band(P, env, s, i, b); f["beam"], f["beam_lo"], f["day"], f["meas"] = beam, beam_lo, np.asarray(day), meas
        f = f[np.isin(yr, years)]
        for dd, g in f.groupby("day"):
            a = find_alert(f, g.index[0], g.index[-1])
            if a is None or not np.isfinite(a["beam"]):
                continue
            h = f.loc[a["t"] + pd.Timedelta("12h"): a["t"] + HORIZON - STEP]
            if len(h) < 7 * 288 - 150:
                continue
            near = h[(sun_gap(h.el.to_numpy(), h.az.to_numpy(), a["el"], a["az"]) <= 3) & (h.meas >= .6) & h.ok]
            if len(near) < 3:
                lab = "not observable"
            else:
                lab = "persistent" if ((near.y / near.m) <= .90).mean() >= .5 else "not repeated"
            rows.append({"unit": f"circuit {i+1}", "episode": str(dd), "week": str(pd.Timestamp(dd).to_period("W")), "kind": lab, "start": a["t"], "loss": a["loss"], "az": a["az"], "el": a["el"],
                         **close_times(f, a, a["t"] + STEP, days, need_all)})
    return pd.DataFrame(rows)


def trips(key, days=2, need_all=(0, 1, 2, 3), P_=None):
    """Whole-inverter stops: the target reads under 2% while its neighbours make at least 30%, for 15 minutes.
    One alert per inverter per 7 days. A close is false if the inverter stops again within 7 days AFTER that close.
    Every method watches for 7 days from the alert."""
    P, env, s, day, d = P_ or load(key)
    b = joblib.load(ROOT / "models/model_b_pooled.joblib")
    beam = beam_ca(P, env, s)
    rows = []
    for i in range(P.shape[1]):
        m = np.nanmedian(P.to_numpy(float)[:, peers_of(i, P.shape[1])], axis=1)
        y = P.iloc[:, i].to_numpy(float)
        z = (y < .02) & (m >= .3)
        z = in_runs(z)
        if not z.any():
            continue
        f = _band(P, env, s, i, b); f["beam"], f["beam_lo"], f["day"] = beam, beam, np.asarray(day)
        T, last = P.index[z], None
        for k in np.flatnonzero(z & ~np.r_[False, z[:-1]]):
            t = P.index[k + 2]
            if last is not None and t < last + HORIZON:
                continue
            last = t
            if t + 2 * HORIZON > P.index[-1]:
                continue
            c = close_times(f, dict(t=t), t + STEP, days, need_all)
            r = {"unit": f"inverter {i+1}", "start": t}
            for mth in METHODS:
                r[mth] = c[mth]
                r["again " + mth] = None if c[mth] is None else bool(((T > c[mth]) & (T <= c[mth] + HORIZON)).any())
                if "days " + mth in c: r["days " + mth] = c["days " + mth]
            r["hidden once"] = bool(((T > t) & (T <= t + HORIZON)).any())
            rows.append(r)
    return pd.DataFrame(rows)


def summarize_trips(t):
    rng, G = np.random.default_rng(20261222), [g.index for _, g in t.groupby("unit")]
    draws = [np.concatenate([G[j] for j in rng.integers(0, len(G), len(G))]) for _ in range(1000)]
    out = {"alerts": len(t), "inverters": len(G), "stopped_again_within_7_days_of_alert": int(t["hidden once"].sum()), "methods": {}}
    for m in METHODS:
        bad = (t["again " + m] == True).astype(float)
        good = (t["again " + m] == False).astype(float)
        out["methods"][m] = {"false": int(bad.sum()), "right": int(good.sum()), "unresolved": int(t[m].isna().sum()), "false_rate_of_alerts": float(bad.mean()),
                             "ci": [float(x) for x in np.quantile([bad.loc[x].mean() for x in draws], [.025, .975])],
                             "false_share_of_closes": float(bad.sum() / max(bad.sum() + good.sum(), 1)), "median_hours_to_right_close": float(((pd.to_datetime(t[m], utc=True) - pd.to_datetime(t.start, utc=True)).dt.total_seconds() / 3600)[good == 1].median())}
    return out


def summarize(t, unit):
    """Counts with a cluster bootstrap over `unit` (inverter or week)."""
    out = {}
    rng = np.random.default_rng(20261222)
    for kind in ("persistent", "restored"):
        k = t[t.kind == kind]
        if not len(k):
            continue
        res = {}
        C = {m: k[m].notna().astype(float) for m in METHODS}
        groups = [g.index for _, g in k.groupby(unit)]
        draws = [np.concatenate([groups[j] for j in rng.integers(0, len(groups), len(groups))]) for _ in range(1000)]
        ref = C["CloudProbe combined"]
        for m in METHODS:
            dt = (pd.to_datetime(k[m], utc=True) - pd.to_datetime(k.start, utc=True)).dt.total_seconds() / 3600
            bs = np.array([C[m].loc[x].mean() for x in draws]); df = np.array([(C[m].loc[x] - ref.loc[x]).mean() for x in draws])
            res[m] = {("false_reassurance" if kind == "persistent" else "recognized"): float(C[m].mean()), "count": int(C[m].sum()), "n": int(len(k)), "ci": [float(v) for v in np.quantile(bs, [.025, .975])],
                      "difference_vs_combined": [float((C[m] - ref).mean()), *[float(v) for v in np.quantile(df, [.025, .975])]],
                      **({"usable_days_of_7": float(k["days " + m].mean()), "no_usable_day": float((k["days " + m] == 0).mean()), "fewer_than_two": float((k["days " + m] < 2).mean()), "median_hours_to_first_window": float(k["first " + m].median())} if "days " + m in k else {}),
                      "median_hours_to_close": None if dt.notna().sum() == 0 else float(dt.median())}
        out[kind] = {"clusters": len(groups), "methods": res}
    return out


def main():
    R = {}
    def show(name, t, unit):
        R[name] = {"kinds": t.kind.value_counts().to_dict(), **summarize(t, unit)}
        print("\n==", name, R[name]["kinds"])
        for k in ("persistent", "restored"):
            for m, v in R[name].get(k, {}).get("methods", {}).items():
                print(f"  {k:10s} {m:30s} {v['count']:3d}/{v['n']:<4d}", [round(x, 2) for x in v["ci"]], "median h", v["median_hours_to_close"] and round(v["median_hours_to_close"], 1), {a: round(v[a], 2) for a in ("usable_days_of_7", "fewer_than_two", "median_hours_to_first_window") if a in v})
    c = ca(); show("California string outages", c, "unit")
    show("California string outages, after training years", c[c.block == "after training"], "unit")
    show("California, one qualifying day", ca(1), "unit")
    for src in ("measured", "model", "brightness"):
        t = shade(src); show(f"Maryland building shadow, beam from {src}", t, "week")
    show("Maryland building shadow, no sunlight reasoning (H1+H3)", shade("model", need_all=(0, 2)), "week")
    show("Maryland building shadow, one qualifying day", shade("model", 1), "week")
    c.to_parquet(ROOT / "results/bench_ca.parquet")
    (ROOT / "results/benchmark.json").write_text(json.dumps(R, indent=1, default=str))


if __name__ == "__main__":
    main()
