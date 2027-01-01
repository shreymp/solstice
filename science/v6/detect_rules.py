"""Simple detectors, one shared latch, threshold choice on fit data only, and the alarm files every other agent scores.

Every method is a causal score. An alarm is score >= threshold. California alarms are latched for 24 h. UTFPR alarms re-arm after
two judged-quiet minutes, because trials there are 5 minutes apart. Run: detect_rules.py  -> results/v6_1/detect/alarms_*.parquet
"""
import numpy as np, pandas as pd
from common import OUT, json, save, utfpr, utfpr_raw
from detect_features import DAY, STOP, STRONG, ca, electrical, neighbour, seconds
D = OUT / "detect"; CUT = pd.Timestamp("2021-06-01", tz="UTC").timestamp()
TARGETS = (.002, .005, .01, .02, .05, .1, .2, .5)   # false alarms per healthy device-day; .01 and .05 are the protocol's operating points
KS, FOLDS = (3, 12, 36, 72, 144), range(4)


def latch(t, hot, hold=DAY):
    """Indices of alarms: fire when hot, then stay silent for `hold` seconds."""
    k = np.flatnonzero(hot); tk, out, n = t[k], [], 0
    while n < len(k): out.append(k[n]); n = np.searchsorted(tk, tk[n] + hold)
    return np.array(out, int)


def saturating_cusum(d, slack=.05, top=20.):
    """Page's CUSUM on the plain neighbour shortfall, clipped and capped so one long loss cannot ring for months."""
    s, out = 0., np.empty(len(d))
    for k, x in enumerate(np.clip(d, -.3, .3) - slack): s = min(top, max(0., s + x)); out[k] = s
    return out


def rule_scores(f):
    """{method: (t, score)} for one inverter."""
    t, y, ref = seconds(f.index), f.y.to_numpy(float), f.ref.to_numpy(float); short = 1 - y / np.where(ref > 0, ref, np.nan)
    d = pd.Series(np.where(ref >= .2, short, np.nan)); out = {"fixed": (t, d.rolling(3).min().to_numpy())}      # 15 straight minutes; 10% is the conventional alarm
    out["fixed_running"] = (t, d.where(y > STOP * ref).rolling(3).min().to_numpy())       # the same alarm, told to ignore full stops: the fairest simple rival
    k = np.isfinite(y) & (ref >= .05); g = pd.DataFrame(dict(y=np.where(k, y, 0), r=np.where(k, ref, 0), k=k)).groupby(f.day.to_numpy(), sort=False).sum()
    first = np.flatnonzero(np.r_[True, f.day.to_numpy()[1:] != f.day.to_numpy()[:-1]]); e = np.full(len(t), np.nan); e[first[1:]] = (1 - g.y / g.r).where(g.k >= 36).to_numpy()[:-1]
    out["daily_energy"] = (t, e)                    # known only once the local day has ended
    k = np.isfinite(short) & (ref >= .1) & (y > STOP * ref); out["cusum"] = (t[k], saturating_cusum(short[k]))
    x = neighbour(f)
    for K in KS: out[f"median{K}"] = (x.t.to_numpy(), x.e.rolling(K).median().to_numpy())
    for name, kw in dict(self_calibrated=dict(bias=True), no_spread_guard=dict(guard=False), with_stops=dict(stops=True)).items():      # one part changed at a time
        z = neighbour(f, **kw); out[f"median36_{name}"] = (z.t.to_numpy(), z.e.rolling(36).median().to_numpy())
    return out


def labels():
    s = pd.read_parquet(OUT / "data/ca_day_status.parquet"); s = s[(s.status == "healthy") & (pd.to_datetime(s.day) < "2021-06-01")]
    s = {u: np.sort(pd.to_datetime(g.day).to_numpy("datetime64[D]")) for u, g in s.groupby("device")}      # healthy fit-period days of each inverter
    e = pd.DataFrame([x for x in json.loads((OUT / "data/episodes.json").read_text())["episodes"] if x["source"] == "ca_2107" and x["type"] == "string_loss"])
    e["t0"] = [pd.Timestamp(x).timestamp() for x in e.start]; return s, e


def local_day(t):
    return pd.DatetimeIndex(np.asarray(t, "int64").astype("datetime64[s]"), tz="UTC").tz_convert("America/Los_Angeles").tz_localize(None).to_numpy("datetime64[D]")


def fit_counts(al, u, healthy, ep):
    """One inverter, fit period only: false alarms on healthy days, healthy days, and hours from onset to the first alarm (inf = none in 7 days)."""
    al = al[al < CUT]; fa = int(np.isin(local_day(al), healthy[u]).sum()) if len(al) else 0; delay = []
    for t0 in ep.t0.to_numpy()[(ep.unit == u) & (ep.split == "fit")]: a = al[(al >= t0) & (al < t0 + 7 * DAY)]; delay.append((a[0] - t0) / 3600 if len(a) else np.inf)
    return fa, len(healthy[u]), delay


def summary(rows):
    fa, n, d = sum(r[0] for r in rows), sum(r[1] for r in rows), np.array([x for r in rows for x in r[2]])
    return dict(false_alarms=fa, healthy_days=n, rate=fa / n, episodes=len(d), detected=int(np.isfinite(d).sum()), median_delay_h=float(np.median(d)) if len(d) else None, mean_capped_h=float(np.minimum(d, 168).mean()) if len(d) else None)


def threshold(S, units, healthy, ep, target, grid=160):
    """Lowest threshold whose fit-period false alarm rate on `units` stays at or under `target`. S[u] = (t, score)."""
    pool = np.concatenate([s[(t < CUT) & np.isfinite(s)] for t, s in (S[u] for u in units)]); q = np.unique(np.quantile(pool, 1 - np.geomspace(.3, 1e-6, grid))); lo, hi, best = 0, len(q) - 1, q[-1] + 1e-9
    while lo <= hi:                                 # the rate falls as the threshold rises (small latch wobble aside)
        m = (lo + hi) // 2; r = summary([fit_counts(S[u][0][latch(S[u][0], S[u][1] >= q[m])], u, healthy, ep) for u in units])["rate"]
        if r <= target: best, hi = q[m], m - 1
        else: lo = m + 1
    return float(best)


def run(S, healthy, ep, thresholds, method, point, rows):
    """Alarms for whole streams, each inverter using its own fold's threshold. Returns the fit-period summary."""
    out = []
    for u, (t, s) in S.items():
        a = latch(t, s >= thresholds[u % 4]); out.append(fit_counts(t[a], u, healthy, ep)); rows.append(pd.DataFrame(dict(method=method, unit=u, t=t[a], score=s[a], fold=u % 4, operating_point=point, threshold=thresholds[u % 4])))
    return summary(out)


def matched(S, healthy, ep, method, rows, targets=TARGETS):
    """Thresholds for fold k come from the other three folds before the cut. S may map fold -> {unit: score} when the score itself was fitted per fold."""
    res = {}
    for g in targets:
        th = {k: threshold({u: S(k, u) for u in range(24) if u % 4 != k}, [u for u in range(24) if u % 4 != k], healthy, ep, g) for k in FOLDS}
        res[f"fa{g}"] = dict(run({u: S(None, u) for u in range(24)}, healthy, ep, th, method, f"fa{g}", rows), thresholds=th)
    return res


def ca_rules():
    healthy, ep = labels(); A = {u: rule_scores(ca(u)) for u in range(24)}; rows, R = [], {}
    for x in range(1, 21): R[f"fixed_{x}pct"] = {"native": run({u: A[u]["fixed"] for u in A}, healthy, ep, dict.fromkeys(FOLDS, x / 100), f"fixed_{x}pct", "native", rows)}
    R["conventional"] = {"native": run({u: A[u]["fixed"] for u in A}, healthy, ep, dict.fromkeys(FOLDS, .10), "conventional", "native", rows)}
    R["daily_energy"] = {"native": run({u: A[u]["daily_energy"] for u in A}, healthy, ep, dict.fromkeys(FOLDS, .10), "daily_energy", "native", rows)}
    for m in A[0]: R.setdefault(m, {}).update(matched(lambda k, u, m=m: A[u][m], healthy, ep, m, rows))
    # Window length picked per fold on the other folds, so the shipped family is scored without a peek.
    out, pick = [], {}
    for g in TARGETS:
        th, best = {}, {}
        for k in FOLDS:
            tr = [u for u in range(24) if u % 4 != k]; c = {}
            for K in KS:
                v = R[f"median{K}"][f"fa{g}"]["thresholds"][k]; c[K] = (summary([fit_counts(A[u][f"median{K}"][0][latch(A[u][f"median{K}"][0], A[u][f"median{K}"][1] >= v)], u, healthy, ep) for u in tr])["mean_capped_h"], K, v)
            _, best[k], th[k] = min(c.values())
        pick[f"fa{g}"] = best; R.setdefault("rule", {})[f"fa{g}"] = dict(run({u: A[u][f"median{best[u % 4]}"] for u in A}, healthy, ep, th, "rule", f"fa{g}", rows), thresholds=th, window=best)
    pd.concat(rows, ignore_index=True).to_parquet(D / "alarms_ca_2107.parquet"); save(D / "rules_ca_fit.json", R); return R


def false_alarm_days(method="rule", point="fa0.01"):
    """How many fit-period false alarms fall on days when the inverter's own power really was over 7% down all day, though DC current looked healthy?"""
    healthy, _ = labels(); d = pd.read_parquet(D / "alarms_ca_2107.parquet"); d = d[(d.method == method) & (d.operating_point == point) & (d.t < CUT)]; n = low = summer = 0
    for u, g in d.groupby("unit"):
        f = ca(u); day = f.day.to_numpy("datetime64[D]"); k = (f.ref > .1) & (f.ref < .6); q = (f.y / f.ref)[k].groupby(day[k]).median(); a = local_day(g.t); a = a[np.isin(a, healthy[u])]
        n += len(a); low += int((q.reindex(a) < .93).sum()); summer += int(((a >= np.datetime64("2018-07-01")) & (a < np.datetime64("2018-10-01"))).sum()) if u in (2, 11, 15, 17) else 0
    r = dict(method=method, point=point, false_alarms=n, own_power_low_that_day=low, units_2_11_15_17_in_jul_to_sep_2018=summer); save(D / "false_alarm_days.json", r); return r


# ---- UTFPR: documented trials
def utfpr_truth(window=18):
    """10-second label codes, and a mask from 60 s before every label edge (switching blips included) to 60 s after the score window has passed it."""
    lab = utfpr_raw().f_nv.astype(int).to_numpy(); g = np.arange(len(lab)) // 10; edge = pd.Series(np.r_[False, lab[1:] != lab[:-1]]).groupby(g).max().astype(float)
    after = edge.rolling(window + 7, min_periods=1).max(); before = edge[::-1].rolling(7, min_periods=1).max()[::-1]
    return pd.Series(lab).groupby(g).median().to_numpy(), np.maximum(after, before).to_numpy() > 0


def rearm(t, hot, judged, quiet=120, step=10):
    """Alarm on the first hot row, then again only after `quiet` seconds of judged, cool readings. Time that nobody read does not count."""
    out, armed, cool, seen = [], True, 0, None
    for k in np.flatnonzero(judged):
        if hot[k]:
            if armed: out.append(k); armed = False
            cool, seen = 0, None
        elif not armed:
            cool += 0 if seen is None else min(t[k] - seen, step); seen = t[k]; armed = cool >= quiet
    return np.array(out, int)


def mechanism(dv, di, cut):
    """Which electrical share fell. cut: open (current), short and resistance (voltage)."""
    return np.where(di >= cut["open"], "open_circuit", np.where(dv >= cut["short"], "short_circuit", np.where(dv >= cut["resistance"], "series_resistance", "none")))


# Physics first: an open string carries no current. One shorted module of eight costs 1/8 of the voltage. Less than that, with current kept, points to resistance.
CUTS = dict(open=.5, short=.11, resistance=.04)


SETTLE = 180                                        # s after an alarm before the fault is named: the 3 minute window must hold only new readings


def name_at(x, a, cut=CUTS):
    """Mechanism suggested once the window has settled. `unknown` if the readings stopped being judgeable by then."""
    t = x.t.to_numpy(); k = np.minimum(np.searchsorted(t, t[a] + SETTLE), len(t) - 1); m = mechanism(x.dv.to_numpy()[k], x.di.to_numpy()[k], cut); return np.where(np.isfinite(x.dv.to_numpy()[k]) & (m != "none"), m, "unknown")


def utfpr_scores(f):
    x = electrical(f); ok = f.y.notna() & f.ref.notna() & (f.light >= 200); short = pd.Series(np.where(ok, 1 - f.y / f.ref.where(f.ref > .01), np.nan), f.index)
    return x, {"conventional": short.rolling(90).min().to_numpy(), "power": x.dp.to_numpy(), "voltage": x.dv.to_numpy(), "current": x.di.to_numpy(), "both": np.fmax(x.dv, x.di).to_numpy()}


def utfpr_all():
    lab, near = utfpr_truth(); out = {}
    for u in (0, 1): f = utfpr(u); x, S = utfpr_scores(f); out[u] = dict(x=x, S=S, t=seconds(f.index), day=f.day.to_numpy(), light=f.light.to_numpy(), healthy=(lab == 0) & ~near)
    return out


def quiet_max(A, m, days):
    """Highest score on confirmed-label-0 strong light of the training days, both strings: the lowest threshold with no training false alarm."""
    return max(float(np.nanmax(np.where(a["healthy"] & (a["light"] >= STRONG) & np.isin(a["day"], days), a["S"][m], np.nan))) for a in A.values())


def utfpr_alarms(A, m, th, point, rows):
    """th: {day: threshold}. Whole recording, both strings, every light level the method can judge."""
    for u, a in A.items():
        v = np.array([th[d] for d in a["day"]]); s = a["S"][m]; k = rearm(a["t"], s > v, np.isfinite(s))
        rows.append(pd.DataFrame(dict(method=m, unit=u, t=a["t"][k], score=s[k], fold=a["day"][k], operating_point=point, threshold=v[k], hypothesis=name_at(a["x"], k))))


def utfpr_score(d, A):
    """Trials caught, delay, false alarms per strong-light hour with label 0. Label 4 (unverified shade) is counted apart, never as true or false."""
    ep = [e for e in json.loads((OUT / "data/episodes.json").read_text())["episodes"] if e["source"] == "utfpr"]; lab = utfpr_truth()[0]; R = {}
    for (m, p), g in d.groupby(["method", "operating_point"]):
        hit, named, wrong, blamed = [], [], 0, 0; fa = shade = weak = 0
        for u, a in A.items():
            q = g[g.unit == u]; free = np.ones(len(q), bool); tq = q.t.to_numpy()
            for e in ep:
                i = (tq >= e["start"]) & (tq < e["end"] + 60); free &= ~((tq >= e["start"] - 60) & (tq < e["end"] + 240)); inside = i & (tq < e["end"])
                if e["unit"] == u: hit.append(dict(id=e["id"], type=e["type"], delay=float(tq[inside][0] - e["start"]) if inside.any() else None, named=str(q.hypothesis.to_numpy()[inside][0]) if inside.any() else None))
                else: blamed += int(inside.any())
            j = (tq[free] // 10).astype(int); L, li = lab[j], a["light"][j]; fa += int(((L == 0) & (li >= STRONG)).sum()); weak += int(((L == 0) & (li < STRONG)).sum()); shade += int((L == 4).sum())
        h = sum((a["healthy"] & (a["light"] >= STRONG)).sum() for a in A.values()) / 360; dl = [x["delay"] for x in hit if x["delay"] is not None]
        R.setdefault(m, {})[p] = dict(trials=len(hit), detected=len(dl), median_delay_s=float(np.median(dl)) if dl else None, mechanism_right=sum(x["named"] == x["type"] for x in hit), false_alarms_strong_light=fa, healthy_strong_hours=float(h),
            false_alarms_weak_light=weak, alarms_in_unverified_shade=shade, healthy_string_blamed_in_a_trial_on_the_other=blamed, trials_detail=hit)
    return R


def utfpr_rules():
    A = utfpr_all(); rows, native, days = [], dict(conventional=.10, power=.08, voltage=CUTS["resistance"], current=.05, both=CUTS["resistance"]), np.unique(A[1]["day"])
    for m, v in native.items():
        utfpr_alarms(A, m, dict.fromkeys(days, v), "native", rows)
        if m != "conventional": utfpr_alarms(A, m, {d: quiet_max(A, m, days[days != d]) for d in days}, "fa0", rows)
    d = pd.concat(rows, ignore_index=True); d.to_parquet(D / "alarms_utfpr.parquet"); R = utfpr_score(d, A); save(D / "rules_utfpr.json", R); return R


def show_utfpr(R):
    for m, r in R.items():
        for p, v in r.items(): print(f"{m:14s}{p:7s} caught {v['detected']}/{v['trials']} in {v['median_delay_s']} s, named right {v['mechanism_right']}, false {v['false_alarms_strong_light']} in {v['healthy_strong_hours']:.0f} h strong, weak {v['false_alarms_weak_light']}, shade {v['alarms_in_unverified_shade']}, other blamed {v['healthy_string_blamed_in_a_trial_on_the_other']}")


if __name__ == "__main__":
    D.mkdir(parents=True, exist_ok=True); show_utfpr(utfpr_rules()); R = ca_rules()
    for m, r in R.items():
        for p, v in r.items():
            if p in ("native", "fa0.01", "fa0.05"): print(f"{m:22s}{p:8s} rate {v['rate']:.4f} ({v['false_alarms']}/{v['healthy_days']}) detected {v['detected']}/{v['episodes']} median {v['median_delay_h']:.1f} h  capped {v['mean_capped_h']:.1f}", v.get("window", ""))
    print(false_alarm_days())
