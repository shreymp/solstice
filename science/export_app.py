"""Write everything the offline app reads: measured cases, tree models as JSON, and golden values for the parity tests.

usage: export_app.py cases | models | golden | samples | heat | evidence
"""
import json, pathlib, sys, warnings
import joblib
import numpy as np, pandas as pd
import benchmark as B
from data import WORK, load, orientation
from features import peer_table, peers_of
from model_b import predict, widen
from sites import SITES

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = ROOT / "app/data"
SEC = lambda ix: ix.as_unit("s").astype("int64").tolist()
R = lambda x, n=4: [None if not np.isfinite(v) else round(float(v), n) for v in np.asarray(x, float)]

# id, site, circuit, local alert time, minutes shown before, minutes shown after, local pause time
CASES = [
    ("md-shadow", "md_canopy", 1, "2018-03-09 15:58", "2018-03-09 16:15", "2018-03-09 16:24"),
    ("ca-string", "ca_2107", 21, "2020-07-27 09:15", "2020-07-27 09:50", "2020-07-27 10:45"),
    ("ca-cleared", "ca_2107", 12, "2023-02-23 10:35", "2023-02-23 11:05", "2023-02-23 12:05"),
    ("ca-unknown", "ca_2107", 22, "2020-12-16 09:15", "2020-12-16 09:45", "2020-12-16 10:45"),
    ("ca-nowindow", "ca_2107", 6, "2019-12-23 14:05", "2019-12-23 14:35", "2019-12-23 15:35"),
    ("ca-stop", "ca_2107", 21, "2020-01-28 12:20", "2020-01-28 13:35", "2020-01-28 14:25"),
    ("ga-miss", "ga_9069", 35, "2016-09-27 11:05", "2016-09-27 13:10", "2016-09-27 13:50"),   # both chosen by rule in pick_georgia.py
    ("ga-stop", "ga_9069", 16, "2016-09-09 16:25", "2016-09-09 17:15", "2016-09-09 18:00"),
]
CLOCK = {"ga_9069": "America/New_York"}   # shown in wall time; every calculation is in UTC


def week(key, c, tz, start):
    """8 days of 5 minute readings from the day of the alert: neighbours, target and light. The app computes the rest."""
    P, env, s, day, d = load(key)
    w = slice(pd.Timestamp(start, tz=tz).normalize().tz_convert("UTC"), pd.Timestamp(start, tz=tz).normalize().tz_convert("UTC") + pd.Timedelta("8D") - B.STEP)
    pi = peers_of(c - 1, P.shape[1])
    ix = P.loc[w].index
    out = dict(t0=int(SEC(ix[:1])[0]), step=300, n=len(ix), peers=[p + 1 for p in pi], P=[R(P.iloc[:, p].loc[w], 10) for p in pi], y=R(P.iloc[:, c - 1].loc[w], 10))
    if key == "md_canopy":
        for name, src in (("beam_measured", "measured"), ("beam_model", "model")):
            q, lo = B.canopy_beam(d, day, src)
            out[name] = R(pd.Series(q, d.index).loc[w], 6)
            if src == "model": out["beam_model_lo"] = R(pd.Series(lo, d.index).loc[w], 6)
    else:
        out["brightness"] = R(pd.Series(B.beam_ca(P.iloc[:, pi], env, s), d.index).loc[w], 6)
    return out


def case(cid, key, c, a, p, z):
    s = SITES[key]; tz = CLOCK.get(key, s.get("tz", "Etc/GMT+5"))
    ts = lambda x: pd.Timestamp(x, tz=tz).tz_convert("UTC")
    pi = peers_of(c - 1, len(s["capacity_kw"])); cap = np.array(s["capacity_kw"], float)
    if key == "md_canopy":
        g = pd.read_parquet(WORK / "nist_canopy_1min.parquet").loc[ts(a):ts(z)]
        w = pd.read_parquet(WORK / "nist_ws_2_1min.parquet").reindex(g.index)
        kw = g[[f"p{i}" for i in range(1, 8)]]; tilt = orientation(g, s["east_share"]); N = (kw / cap).div(tilt); step = 60
        light = {"beam": R(w.dni2.clip(lower=0), 0), "tilted": R((g.poa_east + g.poa_west) / 2, 0)}
    else:
        g = pd.read_parquet(WORK / f"{key}_5min.parquet").loc[ts(a):ts(z)]
        kw = g[[f"p{i}" for i in range(1, len(cap) + 1)]]; N = kw / cap; step, tilt = 300, None
        light = {"volts": R(g[f"vdc{c}"], 0), "amps": R(g[f"idc{c}"], 1)} if key == "ca_2107" else {}
    m = N.iloc[:, pi].median(axis=1)
    y = N.iloc[:, c - 1]
    r = y / m
    j = {"id": cid, "site": key, "circuit": c, "tz": tz, "step": step, "t": SEC(g.index), "ratio": R(r), "kw": R(kw.iloc[:, c - 1], 2), "peer": R(m), "peer_kw": R(m * cap[c - 1] * (1 if tilt is None else np.asarray(tilt)[:, c - 1]), 2),
         "light": light, "pause": int(SEC(pd.DatetimeIndex([ts(p)]))[0]), "week": week(key, c, tz, a)}
    k = int(np.flatnonzero(g.index == ts(p))[0])
    print(cid, "peers", [i + 1 for i in pi], "ratio", R(r, 2), "\n   kw", R(kw.iloc[:, c - 1], 1), "peer kw", R(m * cap[c - 1], 1), "pause", k, "light", {a: b for a, b in light.items()})
    return j


def cases():
    (APP / "cases").mkdir(parents=True, exist_ok=True)
    for x in CASES:
        (APP / f"cases/{x[0]}.json").write_text(json.dumps(case(*x), separators=(",", ":")))


def trees(ms):
    out = {}
    for q, m in ms.items():
        T = []
        for p in m._predictors:
            n = p[0].nodes
            leaf = n["is_leaf"].astype(bool)
            T.append([np.where(leaf, -1, n["feature_idx"]).astype(int).tolist(), [float(np.format_float_positional(v, unique=True)) if not l else round(float(w), 7) for v, w, l in zip(n["num_threshold"], n["value"], leaf)],
                      np.where(leaf, 0, n["left"]).astype(int).tolist(), np.where(leaf, 0, n["right"]).astype(int).tolist(), n["missing_go_to_left"].astype(int).tolist()])
        out[str(q)] = {"base": float(np.ravel(m._baseline_prediction)[0]), "trees": T}
    return out


def models():
    b = joblib.load(ROOT / "models/model_b_pooled.joblib")
    (APP / "model_b.json").write_text(json.dumps({"name": "expected-output interval", "version": "B-pooled-1", "features": b["features"], "conformal": b["conformal"], "q": trees(b["models"])}, separators=(",", ":")))
    print({f.name: f.stat().st_size for f in APP.glob("model_*.json")})


def golden():
    """Python's answers for real weeks. tests/parity.test.js must reproduce them from the exported case files."""
    G = {}
    b = joblib.load(ROOT / "models/model_b_pooled.joblib")
    for cid, key, c, a, p, z in CASES:
        P, env, s, day, d = load(key)
        f = B._band(P, env, s, c - 1, b)
        q, lo = B.canopy_beam(d, day, "model") if key == "md_canopy" else (B.beam_ca(P, env, s),) * 2
        f["beam"], f["beam_lo"], f["day"] = q, lo, np.asarray(day)
        tz = CLOCK.get(key, s.get("tz", "Etc/GMT+5")); ts = lambda x: pd.Timestamp(x, tz=tz).tz_convert("UTC")
        st = ts(p).ceil("5min")
        ev0 = ts(a).floor("5min")
        o, info = B.close_times(f, dict(t=ev0 + 2 * B.STEP), st, 2, detail=True)
        w = slice(ts(a).tz_convert(tz).normalize().tz_convert("UTC"), ts(a).tz_convert(tz).normalize().tz_convert("UTC") + pd.Timedelta("8D") - B.STEP)
        g = f.loc[w].iloc[8:]     # the app sees no earlier day, so skip the first lags
        k = g.ok.to_numpy()
        G[cid] = {"start": int(st.timestamp()), "evidence_from": int(ev0.timestamp()), "lo": R(np.where(k, g.lo_, np.nan), 5), "hi": R(np.where(k, g.hi_, np.nan), 5), "el": R(g.el, 3), "az": R(g.az, 3),
                  "tests": {m: [[int(t.timestamp()), v] for t, v in info[m]] for m in info}, "close": {m: (None if o[m] is None else int(pd.Timestamp(o[m]).timestamp())) for m in B.METHODS}}
        print(cid, {m: [v for _, v in x] for m, x in G[cid]["tests"].items()}, G[cid]["close"])
    (ROOT / "tests/golden.json").write_text(json.dumps(G, separators=(",", ":")))


def samples():
    """Three files for the import screen: a template, a valid public example, and the same example broken on purpose."""
    d = pd.read_parquet(WORK / "ca_2107_5min.parquet"); tz = "America/Los_Angeles"
    lo = pd.Timestamp("2020-07-26", tz=tz); g = d.loc[lo.tz_convert("UTC"):(lo + pd.Timedelta("9D")).tz_convert("UTC")]
    ids = [16, 17, 18, 19, 20, 21, 22, 23, 24]; f = g[[f"p{i}" for i in ids]].round(2); f.columns = [f"Inverter {c}" for c in "ABCDEFGHI"]
    f.insert(0, "timestamp", g.index.tz_convert(tz).strftime("%Y-%m-%d %H:%M")); out = APP / "samples"; out.mkdir(exist_ok=True)
    f.to_csv(out / "example.csv", index=False)
    b = f.copy(); b["Inverter C"] *= 1000; b["Inverter H"] = b["Inverter H"].shift(6); b.loc[b.index[400:470], "Inverter B"] = np.nan
    b = pd.concat([b.iloc[:300], b.iloc[290:300], b.iloc[300:]]).astype({"timestamp": str}); b.iloc[500, 0] = "2020-07-27 25:10"; b.iloc[501, 0] = "n/a"
    b.to_csv(out / "flawed.csv", index=False)
    pd.DataFrame({"timestamp": ["2024-06-30 12:00", "2024-06-30 12:05"], **{f"Circuit {c} kW": ["", ""] for c in "ABCD"}, "Global tilted irradiance": ["", ""], "Diffuse tilted irradiance": ["", ""]}).to_csv(out / "template.csv", index=False)


def heat():
    """One real day for the loop chart plus the matched comparison. The day is chosen by rule: the clearest full day of the held-out year."""
    import heattrace as H
    j = json.loads((ROOT / "results/heattrace.json").read_text()); d = H.table(); d = d[pd.to_datetime(pd.Series(d.day.values, d.index)).dt.year == 2017]
    g = d.groupby("day").agg(n=("y", "size"), rough=("poa_sd", "mean"), lo=("tm", "min"), hi=("tm", "max")); g = g[g.n >= 95].sort_values("rough"); day = g.index[0]
    x = d[d.day == day]; tz = "Etc/GMT+5"; print("heat day", day, g.head(3).to_string())
    keep = [k for k in j if k.startswith(("matched", "also"))]
    (APP / "heat.json").write_text(json.dumps({"day": str(day), "days_eligible": len(g), "t": SEC(x.index), "tz": tz, "temp": R(x.tm, 1), "perf": R(x.perf, 4), "light": R(x.poa, 0), "ramp": R(x.dT15, 2), "rows": j["rows"], "days": j["days"],
        "matched": [{"name": k, **j[k]} for k in keep], "held_out": {k: round(v["mae_pct_capacity"], 3) for k, v in j["held_out_2017"].items()}, "gain": j["gain"]}, separators=(",", ":")))


def left_open():
    """Georgia stops that came back but CloudProbe did not close, and how many of those stayed fine for the next week."""
    t = pd.read_parquet(ROOT / "results/trips_ga_9069.parquet"); a, b = t["immediate acceptance"].notna(), t["CloudProbe combined"].notna()
    return {"came_back": int(a.sum()), "left_open": int((a & ~b).sum()), "of_those_fine": int((a & ~b & (t["again immediate acceptance"].astype(str) == "False")).sum())}


def evidence():
    """Every number on the evidence page, copied from results/. Nothing is typed by hand."""
    L = lambda f: json.loads((ROOT / f"results/{f}.json").read_text())
    names = {"gradient boosted quantiles": "si", "peer median, constant band": "constant", "peer median, proportional band": "proportional", "ridge regression": "ridge", "matching on peer power and variability": "matching"}
    slim = lambda m: {names[k]: {x: round(v[x], 4) for x in ("interval_score", "mae", "coverage", "width")} for k, v in m.items() if k in names}
    b, x, c, v, a, u = L("model_b_dev"), L("external_ga_9069"), L("confirm_canopy_2015_16"), L("benchmark_v3_dev"), L("model_a"), L("model_a_us"); tri = L("trips_ga_9069")
    gain = lambda t: {names[k]: [round(q, 3) for q in g] for k, g in t["interval_score_gain_vs"].items()}
    dev = b["pooled"]["test"]
    out = {"expected": {s: {k: slim(dev[s][k]) for k in ("typical days", "all eligible")} for s in ("md_ground", "ca_2107")}, "expected_ga": {k: {"scores": slim(x["first_use"][k]["methods"]), "gain": gain(x["first_use"][k])} for k in ("typical days", "all eligible")},
           "only_md_on_ca": slim(b["only_md_ground"]["test"]["ca_2107"]["typical days"]), "only_ca_on_md": slim(b["only_ca_2107"]["test"]["md_ground"]["typical days"]), "ga_rows": x["eligible_rows"], "ga_days": x["eligible_days"]}
    pers = lambda t: {k: [m["count"], m["n"]] for k, m in t["methods"].items()}
    stops = lambda t: {"alerts": t["alerts"], "units": t["inverters"], "methods": {k: [m["false"], m["right"], m["unresolved"], round(m["median_hours_to_right_close"], 1)] for k, m in t["methods"].items()}}
    out["decisions"] = {"shadow_confirm": pers(c["two days"]["persistent"]), "shadow_confirm_one_day": pers(c["one day"]["persistent"]), "shadow_brightness_only": pers(c["one day, brightness only"]["persistent"])["CloudProbe combined"], "shadow_foreign_light": pers(c["one day, light model that never saw Maryland"]["persistent"])["CloudProbe combined"],
        "primary": c["primary"], "shadow_dev": pers(v["shade 2"]["persistent"]), "strings": pers(v["strings 2"]["persistent"]), "restored": {k: [m["count"], m["n"], round(m["median_hours_to_close"], 1)] for k, m in v["strings 2"]["restored"]["methods"].items()}, "stops_ca": stops(v["stops 2"]), "stops_ga": stops(tri["2 day"]), "ga_left_open": left_open(), "stops_ga_one_day": {k: [m["false"], m["right"]] for k, m in tri["1 day"]["methods"].items()}, "what_si_adds": {"light": {k: pers(c[n]["persistent"])["CloudProbe combined"] for k, n in (("none", "one day, brightness only"), ("instrument", "one day, measured beam"), ("model", "one day"))}, "simple_one_day": pers(c["one day"]["persistent"])["simple matching"], "fixed_range": L("fixed_range")}, "stops_ga_paired": L("georgia_cases")["paired_by_inverter"]}
    A = lambda m: {k: round(m[k], 2) for k in ("mae_pp",)}
    out["light"] = {"reunion": {"si": A(a["native"]["la_reunion_test"]["boosted trees"]), "lookup": A(a["native"]["la_reunion_test"]["solar angle and power lookup"]), "ridge": A(a["native"]["la_reunion_test"]["ridge regression"]), "variability": A(a["native"]["la_reunion_test"]["recent variability rule"])}, "reunion_fast_removed": A(a["coarse"]["la_reunion_test"]["boosted trees"]),
        "md_first_use": {"si": A(a["coarse"]["maryland_transfer"]["boosted trees"]), "lookup": A(a["coarse"]["maryland_transfer"]["solar angle and power lookup"])}, "md_adapted": {k: {"si": A(u["us_coarse | both"][k]["trees"]), "lookup": A(u["us_coarse | both"][k]["lookup"]), "coverage": round(u["us_coarse | both"][k]["trees"]["coverage90"], 3)} for k in ("ground_2018", "canopy_2018")}}
    out["transitions"], out["events"], out["events_minute"], out["audit"] = L("model_a_transitions"), L("events"), L("events_minute"), L("site_audit")
    m = L("split_manifest"); out["sites"] = {k: {q: w for q, w in s.items() if q != "files"} | {"files": len(s["files"])} for k, s in m["sites"].items()}
    (APP / "evidence.json").write_text(json.dumps(out, separators=(",", ":")))
    files = ROOT / "app/files"; files.mkdir(exist_ok=True)
    for f in ("results/split_manifest.json", "docs/freeze_log.json", "docs/PROTOCOL.md", "docs/MODEL_CARDS.md", "docs/FINDINGS.md", "docs/DATA.md", "docs/BACKGROUND.md", "docs/AUTHORSHIP.md", "results/external_ga_9069.json", "results/confirm_canopy_2015_16.json", "results/trips_ga_9069.json", "results/georgia_cases.json", "results/benchmark_v3_dev.json"):
        if (ROOT / f).exists(): (files / pathlib.Path(f).name).write_bytes((ROOT / f).read_bytes())
        else: print("missing", f)


if __name__ == "__main__":
    for f in sys.argv[1:] or ("cases", "models", "golden", "samples", "heat", "evidence"):
        globals()[f]()
