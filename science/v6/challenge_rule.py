"""Challenge 1 and 3. My own running-median rule and CUSUM from the documented definition, on raw streams. Two detectors, kept apart:
  rule     out of fold: windows 72/36/72/72 and limits from results/v6_1/detect/rules_ca_fit.json (the scored one)
  shipped  9.7905% over 72 usable readings on every inverter (the one in the app)
Maximum-age choice, fixed here BEFORE the score period was looked at: the smallest age in AGES that loses no fit-period detection and adds under 0.1 h to the fit-period mean capped delay.
usage: challenge_rule.py -> results/v6_1/challenge/rule.json, stale.json"""
import pickle
import numpy as np, pandas as pd
from challenge_base import *
AGES = (1, 1.5, 2, 3, 5, 7, 14, None); SPANS = (1, 2, 3, 5, 7)
r, ep, K, L = pickle.load(open(TMP / "labels.pkl", "rb")); RF = json.loads((ROOT / "results/v6_1/detect/rules_ca_fit.json").read_text()); fold = lambda m, k: (RF["rule"]["fa0.01"]["window"][str(k)] if m == "rule" else None, RF[m]["fa0.01"]["thresholds"][str(k)])
SC = [e for e in L if e["split"] == "score" and e["level"] == "5/6"]; FT = [e for e in L if e["split"] == "fit"]; F = {u: pd.read_parquet(TMP / f"u{u:02d}.parquet") for u in range(N)}


def cusum20(x, k=.05, cap=20.):
    s, out = 0., np.empty(len(x))
    for i, v in enumerate(np.clip(x, -.3, .3).tolist()): s = min(cap, max(0., s + v - k)); out[i] = s
    return out


def trace(name, u):
    """start times of usable readings, over-limit flags, window span in days"""
    f = F[u]; k, q = usable(f) if name != "cusum" else usable(f, hi=9, guard=False); t, x = f.t.to_numpy()[k], 1 - q[k]
    if name == "cusum": return t, cusum20(x) >= fold("cusum", u % 4)[1], np.zeros(len(t))
    w, v = fold("rule", u % 4) if name == "rule" else (72, .097905); m = pd.Series(np.clip(x, -.5, 1)).rolling(w).median().to_numpy(); return t, m >= v, np.r_[np.full(w - 1, np.nan), (t[w - 1:] - t[:len(t) - w + 1]) / DAY]


def score(T, period="score"):
    """T[u] = (t, hot, span). Decision at t + 300 s. Alarms latched 24 h for counting; delays from every over-limit moment (score) or latched alarms (fit)."""
    n = dict(healthy=0, loss=0, unknown=0); D, A = {}, []; hotdays = 0
    for u, (t, hot, sp) in T.items():
        e = t[hot] + 300; s = sp[hot]; i, ix = 0, []
        while i < len(e): ix.append(i); i = np.searchsorted(e, e[i] + DAY)
        ix = np.array(ix, int); d = local_date(e[ix] - 1); ok = (d >= S0) & (d <= S1) if period == "score" else d < FIT_LABEL_END
        for j, q in zip(ix[ok], d[ok]): k = K.at[q, u] if q in K.index else "unknown"; n[k] += 1; A.append(dict(unit=u, t=e[j], day=q, kind=k, span=float(s[j]), ratio=float(r.at[q, u]) if q in r.index else np.nan))
        hd = local_date(e - 1).unique(); hd = hd[(hd >= S0) & (hd <= S1)] if period == "score" else hd[hd < FIT_LABEL_END]; hotdays += int((K[u].reindex(hd) == "healthy").sum())
        for x in (SC if period == "score" else FT):
            if x["unit"] != u: continue
            z = local_midnight(x["start"]); src, sps = (e, s) if period == "score" else (e[ix], s[ix]); stop = min(local_midnight(x["end"] + pd.Timedelta("1D")), z + 14 * DAY) if period == "score" else z + 7 * DAY; j = np.searchsorted(src, z, "right"); hit = j < len(src) and src[j] <= stop
            before = src[(src > z - DAY) & (src <= z)]; last = t[t + 300 <= z]; standing = bool(len(last) and hot[np.searchsorted(t, last[-1])]); D[x["id"]] = dict(delay_h=(src[j] - z) / 3600 if hit else np.inf, span=float(sps[j]) if hit else None, over_limit_in_day_before=len(before), standing_at_midnight=standing)
    dl = np.array([v["delay_h"] for v in D.values()]); return dict(false_alarms=n["healthy"], alarms_in_loss=n["loss"], alarms_unknown_day=n["unknown"], alarms=sum(n.values()), found=int((dl <= 168).sum()), of=len(dl), median_delay_h=float(np.median(np.minimum(dl, 336))), mean_capped_h=float(np.minimum(dl, 168).mean()), healthy_days_with_any_over_limit_reading=hotdays), D, pd.DataFrame(A)


def boot(ids, a, b, group, draws=4000):
    g = {}; [g.setdefault(group[i], []).append(k) for k, i in enumerate(ids)]; g = [np.array(v) for v in g.values()]; rng = np.random.default_rng(1); v = []
    for _ in range(draws): j = np.concatenate([g[x] for x in rng.integers(0, len(g), len(g))]); v.append(np.median(a[j]) - np.median(b[j]))
    return dict(value=float(np.median(a) - np.median(b)), ci95=np.quantile(v, [.025, .975]).tolist(), groups=len(g))


if __name__ == "__main__":
    T = {m: {u: trace(m, u) for u in range(N)} for m in ("rule", "shipped", "cusum")}; S = {m: score(T[m]) for m in T}; R = dict(score={m: S[m][0] for m in S}, fit={m: score(T[m], "fit")[0] for m in T}, delays={m: S[m][1] for m in S})
    ids = [x["id"] for x in SC]; E = {e["id"]: e for e in json.loads((ROOT / "results/v6_1/data/episodes.json").read_text())["episodes"]}; cal, g, last = {}, 0, None
    for x in sorted(SC, key=lambda x: x["start"]): g += last is not None and (x["start"] - last).days >= 7; last = x["start"]; cal[x["id"]] = g
    a, b = (np.array([S[m][1][i]["delay_h"] / 24 for i in ids]) for m in ("rule", "cusum")); R["rule_minus_cusum_days"] = {k: boot(ids, a, b, q) for k, q in dict(inverter={x["id"]: x["unit"] for x in SC}, outage={i: E[i]["outage"] for i in ids}, calendar=cal).items()}; R["pairs"] = dict(rule_first=int((a < b).sum()), tie=int((a == b).sum()), paired_median_days=float(np.median(b - a)), paired_min=float((b - a).min()), paired_max=float((b - a).max()))
    # The arithmetic behind the gap: how many usable readings a one-sixth loss must supply, against how many a day has.
    N_ = []
    for x in SC:
        t = T["cusum"][x["unit"]][0]; z = local_midnight(x["start"]); N_.append([int(((t >= z + d * DAY) & (t < z + (d + 1) * DAY)).sum()) for d in (0, 1)])
    h = [fold("cusum", k)[1] for k in range(4)]; R["cusum_arithmetic"] = dict(limits=h, gain_per_reading_for_a_16_5_percent_loss=.115, readings_needed=[round(v / .115) for v in h], usable_readings_on_first_labelled_day=[n[0] for n in N_], median_first_day=float(np.median([n[0] for n in N_])), losses_where_the_first_day_could_suffice=int(sum(n[0] >= fold("cusum", x["unit"] % 4)[1] / .115 for n, x in zip(N_, SC))))
    q = S["rule"][2]; q = q[q.kind == "unknown"].ratio; R["rule_alarms_on_unknown_days_by_dc_ratio"] = dict(missing=int(q.isna().sum()), under_080=int((q < .80).sum()), five_sixths_080_087=int(q.between(.80, .87).sum()), r087_096=int(((q > .87) & (q < .96)).sum()), over_104=int((q > 1.04).sum()))
    # against the saved alarm file: same times?
    P = pd.read_parquet(ROOT / "results/v6_1/detect/alarms_ca_2107.parquet"); R["same_as_saved_alarm_file"] = {}
    for m in T:
        s = P[(P.method == m) & (P.operating_point == "fa0.01")]; same = mine = theirs = 0
        for u in range(N): x, y = latched(T[m][u][0][T[m][u][1]]), np.sort(s.t[s.unit == u].to_numpy()); same += len(np.intersect1d(x, y)); mine += len(x); theirs += len(y)
        R["same_as_saved_alarm_file"][m] = dict(same=same, mine=mine, saved=theirs)
    save("rule", R); print(json.dumps({k: v for k, v in R.items() if k != "delays"}, indent=1, default=float)); [print(i, {m: (round(S[m][1][i]["delay_h"], 1), S[m][1][i]["standing_at_midnight"], S[m][1][i]["over_limit_in_day_before"]) for m in S}) for i in ids]
    # ---- 3. stale windows
    Z = dict(note="Post hoc. Span = time from the oldest to the newest of the readings in the window.", choice_rule=__doc__.split("Maximum-age choice, ")[1].split("\nusage")[0], spans={}, max_age={})
    for m in ("rule", "shipped"):
        A = S[m][2]; c = lambda s: {f"over_{d}d": int((s > d).sum()) for d in SPANS}; sp = pd.Series([v["span"] for v in S[m][1].values()], dtype=float); Z["spans"][m] = dict(all_alarms=dict(n=len(A), median=float(A.span.median()), **c(A.span)), false_alarms=dict(n=int((A.kind == "healthy").sum()), median=float(A.span[A.kind == "healthy"].median()), **c(A.span[A.kind == "healthy"]), list=[dict(inverter=x.unit + 1, day=str(x.day.date()), span_days=round(x.span, 2), dc_ratio=round(x.ratio, 3)) for x in A[A.kind == "healthy"].itertuples()]), detections=dict(n=len(sp), median=float(sp.median()), **c(sp)))
        W = {a: {u: (t, hot & (sp_ <= (a or 1e9)), sp_) for u, (t, hot, sp_) in T[m].items()} for a in AGES}; fit = {a: score(W[a], "fit")[0] for a in AGES}; base = fit[None]; pick = next(a for a in AGES if fit[a]["found"] >= base["found"] and fit[a]["mean_capped_h"] <= base["mean_capped_h"] + .1)
        Z["max_age"][m] = dict(chosen_days_on_fit=pick, fit={str(a): fit[a] for a in AGES}); save("stale", Z); Z["max_age"][m]["score_POST_HOC"] = {str(a): score(W[a])[0] for a in AGES}
    save("stale", Z); print(json.dumps({**Z, "spans": {m: {k: {a: b for a, b in v.items() if a != "list"} for k, v in x.items()} for m, x in Z["spans"].items()}}, indent=1))
