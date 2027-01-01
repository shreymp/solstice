"""The shipped detector: one frozen spec, one causal function. app/src/v6/lib/detect.js mirrors `detect` line for line.

detect(series, spec): series is the contract's dict of equal-length lists (None = missing), t in seconds.
A column that is a list is declared, even if it is empty: values never decide the kind of recording. `evidence` dates the readings a statement rests on.
Optional extras: `el` (sun height, lets it tell a site-wide stop from night) and `cal` {v, i} (past-days string shares for a file too short to hold them).
Levels kept apart: abnormal output, circuit located, mechanism suggested, damage confirmed (always false).
Run: detect_decide.py export | transfer | checks
"""
import hashlib, sys
import numpy as np, pandas as pd
from common import MODELS, OUT, ROOT, json, save, stream, utfpr
from detect_features import HI, LO, SPREAD, STOP, STRONG, ca, electrical, neighbour
from detect_rules import CUT, CUTS, D, FOLDS, KS, SETTLE, fit_counts, labels, latch, local_day, mechanism, quiet_max, rearm, rule_scores, run, summary, threshold, utfpr_all
VERSION, SPEC = "v6-detect-2", ROOT / "app/data/v6_1/detector.json"
COLS = ("y", "ref", "spread", "light", "v", "i", "v_ref", "i_ref", "el")
BINS = [0, .1, .2, .4, .6, .8, 9]
NAMES = dict(open_circuit="Open circuit", short_circuit="Shorted module", series_resistance="Added series resistance", string_loss="Part of the array missing", shading="Shade", common_cause="Something shared by the neighbours", sensor_or_logger="Sensor or logger", unknown="Unknown")


def h(id, score, why):
    return dict(id=id, name=NAMES[id], score=score, why=why)          # score ranks the evidence. It is not a probability


def frame(series):
    n = len(series["t"]); f = pd.DataFrame({c: np.array(series.get(c) or [None] * n, float) for c in COLS}); f.index = np.array(series["t"], float); return f


def detect(series, spec, point=None):
    f = frame(series); has = all(series.get(c) is not None for c in ("v", "i", "v_ref", "i_ref"))
    return _electrical(f, series, spec["electrical"]) if has and series["step"] == spec["electrical"]["step"] else _neighbour(f, spec["neighbour"], point or spec["neighbour"]["default"], has)


def dated(t, y, use, size):
    """Which readings a statement rests on. use: rows that could be judged. size: how many the score takes."""
    n, w = len(t), [float(t[k]) for k in use[-size:]]; m = n
    while m > 0 and not np.isfinite(y[m - 1]): m -= 1
    return dict(as_of=float(t[-1]) if n else None, last_usable=w[-1] if w else None, age_s=float(t[-1]) - w[-1] if w else None, readings=len(w), span_s=w[-1] - w[0] if w else None, longest_gap_s=max(b - a for a, b in zip(w, w[1:])) if len(w) > 1 else None, missing_since=float(t[m]) if m < n else None)


def finish(f, expected, lo, hi, score, states, alarms, hyp, stage, evidence, stops=()):
    c = lambda a: [None if not np.isfinite(v) else float(v) for v in a]
    return dict(points=[dict(t=t, expected=e, lo=a, hi=b, residual=r, score=s, state=q) for t, e, a, b, r, s, q in zip(map(float, f.index), c(expected), c(lo), c(hi), c(f.y.to_numpy() - expected), c(score), states)],
                alarms=alarms, hypotheses=sorted(hyp, key=lambda x: -x["score"]), state=states[-1] if len(states) else "abstain", stage=dict(stage, damage_confirmed=False), evidence=evidence, stops=list(stops))


def _neighbour(f, sp, point, has):
    """Median shortfall over the last K usable readings."""
    t, y, ref, thr, K = f.index.to_numpy(), f.y.to_numpy(), f.ref.to_numpy(), sp["points"][point]["threshold"], sp["points"][point]["window"]; f = f.assign(t_mod=np.nan, az=np.nan)
    x = neighbour(f); pos = np.searchsorted(t, x.t.to_numpy()); med = x.e.rolling(K).median().to_numpy(); score = np.full(len(t), np.nan); score[pos] = med; spread = np.full(len(t), np.nan); spread[pos] = x.iqr36.to_numpy()
    with np.errstate(all="ignore"): day = (f.el.to_numpy() > 15) | (f.light.to_numpy() > .3 * np.fmax.accumulate(f.light.to_numpy())); r = y / np.where(ref > 0, ref, np.nan); off = (r <= STOP) & (ref >= LO); messy = f.spread.to_numpy() / np.where(ref > 0, ref, np.nan) > SPREAD
    b = np.digitize(np.nan_to_num(ref), BINS) - 1; lo, hi = (ref * np.array(sp["band"])[np.clip(b, 0, 5), j] for j in (0, 1)); stop3 = off & np.r_[False, off[:-1]] & np.r_[False, False, off[:-2]]
    st = np.where(~np.isfinite(y) | ~np.isfinite(ref), "missing", np.where(ref < LO, np.where(day & (ref < .02), np.where(y < .02, "common_cause", "reference_suspect"), "dark"), np.where(stop3, "stopped", np.where(messy, "neighbours_disagree", np.where(ref > HI, "clipped",
        np.where(~np.isfinite(score), "warming_up", np.where(score >= thr, "loss", np.where(score <= -thr, "reference_suspect", "watching")))))))).tolist()
    a = latch(t, score >= thr); first = np.flatnonzero(stop3 & ~np.r_[False, stop3[:-1]]); judged = bool(len(pos) and pos[-1] == len(t) - 1 and np.isfinite(score[-1])); hyp, stage = [], dict(judged=judged, abnormal_output=False, circuit_located=False, mechanism_suggested=False)
    alarms = [dict(t=float(t[k]), reason=f"typical shortfall {score[k]*100:.0f}% over the last {K} usable readings", kind="loss") for k in a]
    if len(a):                                      # what the readings since the first alarm of this spell look like now
        k0 = a[-1]
        for j in a[::-1]:
            if t[k0] - t[j] <= 2 * 86400: k0 = j
            else: break
        since = int((pos >= k0).sum()); now, q = med[-1], spread[pos[-1]]; w = np.flatnonzero(np.isfinite(ref) & (ref >= LO))[-36:]; mess = float(messy[w].mean()); settled = since >= max(K, 36)
        hyp = [h("unknown", .4, "Power readings alone cannot name an electrical fault." if not has else "The fault-naming rule was only checked on 10 second readings from one plant."), h("sensor_or_logger", .1, "A meter that reads low would look the same.")]
        if not settled: hyp[0] = h("unknown", .9, "Too few readings since the alarm.")
        elif now >= thr and q <= sp["steady"]: lv = np.floor(ref[pos[-36:]] * 100 + .5).astype(int); hyp.append(h("string_loss", .6, f"About the same share has been missing in the last 36 usable readings, with the neighbours at {lv.min()}% to {lv.max()}% of rated power."))
        elif now < thr / 2: hyp.append(h("shading", .5, "The loss faded, as shade does. A brief fault would too."))
        if mess > .25: hyp.append(h("common_cause", .5, "The neighbours disagree with each other."))
        stage.update(abnormal_output=bool(judged and now >= thr), circuit_located=bool(judged and now >= thr and mess <= .25))
    return finish(f, ref, lo, hi, score, st, alarms, hyp, stage, dated(t, y, pos, K), [dict(t=float(t[k])) for k in first])


def _electrical(f, series, sp):
    t = f.index.to_numpy(); x = electrical(f, cal=series.get("cal")); thr, s, dv, di = sp["threshold"], x.dp.to_numpy(), x.dv.to_numpy(), x.di.to_numpy(); exp = f.ref.to_numpy() * (x.bv * x.bi).to_numpy()
    st = np.where(x.state == 2, "missing", np.where(x.state == 1, "weak_light", np.where(x.state == 3, "reference_dead", np.where(x.state == 4, "common_cause", np.where(~np.isfinite(s), "warming_up", np.where(s >= thr, "loss", np.where(s <= -thr, "reference_suspect", "watching"))))))).tolist()
    a = rearm(t, s >= thr, np.isfinite(s)); alarms = [dict(t=float(t[k]), reason=f"power {s[k]*100:.0f}% under the other string", kind="loss") for k in a]; hyp, stage = [], dict(judged=bool(len(s) and (np.isfinite(s[-1]) or st[-1] == "common_cause")), abnormal_output=False, circuit_located=False, mechanism_suggested=False)
    if st and st[-1] == "common_cause": hyp = [h("common_cause", .8, "Both strings stopped in strong light."), h("sensor_or_logger", .3, "A logger fault would look the same."), h("unknown", .2, "")]; stage["abnormal_output"] = True
    elif st and st[-1] in ("reference_dead", "reference_suspect"): hyp = [h("unknown", .8, "The comparison string is the one that changed, so this string cannot be judged."), h("sensor_or_logger", .3, "A logger fault on the comparison string would look the same.")]
    elif st and st[-1] == "loss":
        stage.update(abnormal_output=True, circuit_located=True); m = str(mechanism(dv[-1], di[-1], sp["cuts"])); early = t[-1] - t[a[-1]] < SETTLE; out = h("unknown", .3, "Checked on one plant, in strong sun only.")
        if early or m == "none": hyp = [h("unknown", .9, "Too soon after the alarm to name it." if early else "The voltage and current do not fit a pattern we have seen.")]
        elif m == "open_circuit": hyp = [h(m, .8, "Almost no current while the other string carries current."), h("sensor_or_logger", .3, "A dead current sensor would look the same."), out]
        elif m == "short_circuit": hyp = [h(m, .6, "At least one module's worth of voltage is gone and the current is kept."), h("shading", .5, "A covered module gives the same readings. It did at La Réunion."), h("series_resistance", .35, "A large enough resistance would also do this."), out]
        else: hyp = [h(m, .6, "A little voltage is gone, less than one module's worth, and the current is kept."), h("shading", .5, "Partial shade can do the same."), out]
        stage["mechanism_suggested"] = hyp[0]["id"] != "unknown"
    return finish(f, exp, exp * (1 - thr), exp * (1 + thr), s, st, alarms, hyp, stage, dated(t, np.where(x.state == 2, np.nan, 1.), np.flatnonzero(x.state == 0), sp["window"]))


# ---- freeze
def fit_spec():
    healthy, ep = labels(); digest = hashlib.sha256(); S, R = {}, []
    for u in range(24):
        f = ca(u); S[u] = {k: v for k, v in rule_scores(f).items() if k in {f"median{K}" for K in KS}}; q = f[f.index < pd.Timestamp(CUT, unit="s", tz="UTC")]
        digest.update(q[["y", "ref", "spread"]].to_numpy().tobytes()); digest.update(healthy[u].tobytes()); k = np.isin(q.day.to_numpy("datetime64[D]"), healthy[u]) & (q.ref > 0).to_numpy() & (q.y > STOP * q.ref).to_numpy(); R.append(q[k][["y", "ref"]])
    digest.update(ep[ep.split == "fit"].t0.to_numpy().tobytes()); points = {}
    for g in (.01, .05):
        c = []
        for K in KS:
            v = threshold({u: S[u][f"median{K}"] for u in S}, range(24), healthy, ep, g); r = summary([fit_counts(S[u][f"median{K}"][0][latch(S[u][f"median{K}"][0], S[u][f"median{K}"][1] >= v)], u, healthy, ep) for u in S]); c.append((r["mean_capped_h"], K, v, r))
        b = min(c, key=lambda z: z[:2]); points[f"fa{g}"] = dict(window=b[1], threshold=round(b[2], 6), fit=b[3])
    R = pd.concat(R); g = (R.y / R.ref).groupby(np.digitize(R.ref, BINS) - 1).quantile([.05, .95]).unstack(); A = utfpr_all(); days = np.unique(A[1]["day"])
    return dict(version=VERSION, training_hash=digest.hexdigest(), features=["median shortfall against the neighbour median", "voltage share, current share and power share of the other string, against their own past days"], not_used=["Model A", "Model B", "temperature", "device or site id", "date", "clock time"],
        neighbour=dict(step=300, default="fa0.01", points=points, band=[[round(float(g.loc[i, q]), 5) for q in (.05, .95)] for i in range(6)], steady=.02, lo=LO, hi=HI, spread=SPREAD, stop=STOP, latch_s=86400, labels="23,599 healthy inverter-days and 31 losses at one California farm, before June 2021"),
        electrical=dict(step=10, window=18, threshold=.08, highest_healthy=round(quiet_max(A, "power", days), 5), cuts=CUTS, strong_light=STRONG, settle_s=SETTLE, rearm_s=120, labels="32 trials and 130 healthy string-hours at one two-string plant"))


def as_series(f, step, digits=5, **extra):
    """Stream rows as the contract's dict. Rounded first, so Python and JavaScript read identical numbers."""
    t = f.index.as_unit("s").asi8 if isinstance(f.index, pd.DatetimeIndex) else f.index; L = lambda a: [None if not np.isfinite(v) else round(float(v), digits) for v in a]; return dict(t=[int(v) for v in t], step=step, **{c: (L(f[c]) if f[c].notna().any() else None) for c in COLS}, **extra)


def past_shares(u, before):
    f = utfpr(u); x = electrical(f); k = np.searchsorted(f.index, before); return dict(v=round(float(x.bv.iloc[k]), 6), i=round(float(x.bi.iloc[k]), 6))


def export():
    sp = fit_spec(); save(SPEC, sp); print(json.dumps({k: sp[k] for k in ("neighbour", "electrical")}, indent=1)); c = ca(9); u1, u0 = utfpr(1), utfpr(0); hours = u1[(u1.light > 600) & u1.day.between(4, 8)].groupby("day").head(400)
    cases = dict(ca_loss=as_series(c["2021-04-12":"2021-04-18"], 300), ca_healthy=as_series(ca(3)["2021-04-05":"2021-04-08"], 300), utfpr_day16=as_series(u1.loc[1330400:1333600], 10, cal=past_shares(1, 1330000)),
        utfpr_reference_open=as_series(u1.loc[1155900:1158900], 10, cal=past_shares(1, 1155900)), utfpr_string1=as_series(u0.loc[1155900:1158900], 10, cal=past_shares(0, 1155900)), utfpr_past_days=as_series(hours, 10))
    out = {}
    for k, z in cases.items():                      # points as columns, 9 decimals: small file, still far inside 1e-6
        r = detect(z, sp); r["points"] = {c: [round(q[c], 9) if isinstance(q[c], float) else q[c] for q in r["points"]] for c in r["points"][0]}; out[k] = dict(series=z, out=r); print(k, len(z["t"]), len(r["alarms"]), r["state"], [x["id"] for x in r["hypotheses"]])
    f = D / "alarms_ca_2107.parquet"; old = pd.read_parquet(f); healthy, ep = labels(); rows = []; w = sp["neighbour"]["points"]      # the frozen spec on every whole stream, so the app path can be compared with the evaluator
    S = {g: {u: rule_scores(ca(u))[f"median{w[g]['window']}"] for u in range(24)} for g in w}
    for g in w: run(S[g], healthy, ep, dict.fromkeys(FOLDS, w[g]["threshold"]), "shipped", g, rows)
    pd.concat([old[old.method != "shipped"], *rows], ignore_index=True).to_parquet(f)
    p = ROOT / "tests/fixtures_v6/detect.json"; p.write_text(json.dumps(out, separators=(",", ":"))); print("fixture bytes", p.stat().st_size)


def transfer():
    """Does the fault-naming step stay silent away from its own plant? And what would it have said without the gate?"""
    import joblib
    sp = json.loads(SPEC.read_text()); R = {}; ids = {"open_circuit", "short_circuit", "series_resistance", "shunt_loss"}; cut = lambda f, a, b: f[(f.index >= pd.Timestamp(a, tz="UTC")) & (f.index < pd.Timestamp(b, tz="UTC"))]
    d = pd.read_parquet(ROOT / "data/work/re_reunion_1min.parquet"); re = pd.DataFrame(dict(y=d.p1 / 2000, ref=d.p2 / 2000, spread=np.nan, light=d.gti, v=d.v1, i=d.i1, v_ref=d.v2, i_ref=d.i2, el=np.nan), index=d.index).asfreq("1min"); fault = d.fault.reindex(re.index).fillna(0)
    ep = [e for e in json.loads((OUT / "data/episodes.json").read_text())["episodes"] if e["source"] == "re_reunion"]; out = []
    for e in ep: a = pd.Timestamp(e["start"]); r = detect(as_series(re[a - pd.Timedelta("1D"):pd.Timestamp(e["end"])], 60), sp); out.append({x["id"] for x in r["hypotheses"]} & ids)
    R["re_reunion"] = dict(trials=len(ep), electrical_name_given=sum(map(bool, out)))
    for key, units, a, b in (("ca_2107", range(24), "2020-05-01", "2020-07-01"), ("md_canopy", range(7), "2018-01-01", "2018-03-01"), ("md_ground", range(7), "2018-02-15", "2018-04-15")):
        rs = [detect(as_series(cut(ca(u) if key == "ca_2107" else stream(key, u), a, b), 300), sp) for u in units]; R[key] = dict(streams=len(rs), with_alarm=sum(bool(r["alarms"]) for r in rs), electrical_name_given=sum(bool({x["id"] for x in r["hypotheses"]} & ids) for r in rs))
    # Ungated: the same rule and the fitted classifiers, forced onto La Réunion's shading trials in strong light.
    x = electrical(re, window=3); m = joblib.load(MODELS / "detect_utfpr.joblib"); k = ((fault > 0) & (re.light >= STRONG)).to_numpy() & np.isfinite(x.dv.to_numpy()); X = np.column_stack([x.dv[k], x.di[k], x.dp[k], re.light[k]]); n = lambda a: pd.Series(a).value_counts().to_dict()
    R["reunion_shading_minutes_if_not_gated"] = dict(minutes=int(k.sum()), rule=n(mechanism(x.dv[k], x.di[k], CUTS)), **{c: n(m["models"][c].predict(X)) for c in m["models"]}); R["california_if_missing_channels_were_filled"] = {c: str(m["models"][c].predict(np.array([[np.nan, np.nan, .167, 800.]]))[0]) for c in m["models"]}
    save(D / "transfer.json", R); print(json.dumps(R, indent=1, ensure_ascii=False))


def checks():
    """Two numbers the card quotes: the 10% alarm told to ignore full stops, and what the pattern name says 72 usable readings after an alarm (fit period only)."""
    from collections import Counter
    sp = json.loads(SPEC.read_text()); healthy, ep = labels(); A = {u: rule_scores(ca(u))["fixed_running"] for u in range(24)}; R = dict(conventional_ignoring_stops=summary([fit_counts(t[latch(t, s >= .10)], u, healthy, ep) for u, (t, s) in A.items()]))
    p = sp["neighbour"]["points"]["fa0.01"]; ep = ep[ep.split == "fit"]; C = {k: Counter() for k in ("ca_string_loss", "ca_healthy_day", "canopy_known_shadow")}
    for key, u, f in [("ca", u, ca(u)) for u in range(24)] + [("canopy", 0, stream("md_canopy", 0))]:
        x = neighbour(f); t = x.t.to_numpy(); a = latch(t, x.e.rolling(p["window"]).median().to_numpy() >= p["threshold"]); a = a[(t[a] < CUT) & (a + 73 < len(t))]; first = a[np.r_[True, np.diff(t[a]) > 2 * 86400]] if len(a) else a
        for k in first:
            end = x.index[k + 73]; name = lambda: detect(as_series(f[x.index[k] - pd.Timedelta("20D"):end], 300, digits=9), sp)["hypotheses"][0]["id"]
            if key == "canopy": C["canopy_known_shadow"][name()] += 1
            elif ((ep.unit == u) & (ep.t0 <= t[k]) & (t[k] < ep.t0 + 7 * 86400)).any(): C["ca_string_loss"][name()] += 1
            elif np.isin(local_day(t[k:k + 1]), healthy[u])[0]: C["ca_healthy_day"][name()] += 1
    R["top_name_72_readings_after_first_alarm_of_a_spell"] = {k: dict(v) for k, v in C.items()}; save(D / "checks.json", R); print(json.dumps(R, indent=1))


if __name__ == "__main__":
    for step in sys.argv[1:] or ("export", "transfer", "checks"): globals()[step]()
