"""Score the primaries under docs/V6_PROTOCOL.md. Reads agents 2 and 3's saved alarms and decisions; the rules are in eval_metrics.py.
usage: eval_score.py california | utfpr | recovery | tuned | at005 | shipped     -> results/v6_1/eval/scores.json (one section each)"""
import json, sys, warnings
import numpy as np, pandas as pd
from common import OUT, SEED, WORK, save, stream, utfpr, utfpr_raw
import eval_metrics as M

warnings.filterwarnings("ignore"); T0, T1, TZ = pd.Timestamp("2021-06-15"), pd.Timestamp("2023-11-07"), "America/Los_Angeles"; PATH = OUT / "eval/scores.json"; DAY = 86400
REG = json.loads((OUT / "data/episodes.json").read_text())["episodes"]


def put(name, obj):
    S = json.loads(PATH.read_text()) if PATH.exists() else dict(note="Development data. Same team, outcomes partly known, no outside witness. Not a blind test.", protocol="results/v6/eval/protocol_lock.json"); S[name] = obj; save(PATH, S)


def ca_world():
    loc = lambda t: pd.Timestamp(t).tz_convert(TZ).tz_localize(None).normalize(); A = [dict(id=e["id"], unit=e["unit"], start=loc(e["start"]), end=loc(e["end"]) - M.day_td, split=e["split"], level=e["level"], outage=e["outage"], fold=e["fold"]) for e in REG if e["source"] == "ca_2107" and e["type"] == "string_loss"]
    if not (p := WORK / "eval/ca_daily.pkl").exists(): from common import site; from labels import ca_daily; p.parent.mkdir(parents=True, exist_ok=True); ca_daily(site("ca_2107")[4]).to_pickle(p)      # a cache, rebuilt when missing
    R = pd.read_pickle(p); R.columns = range(24); ep = [e for e in A if e["split"] == "score" and e["level"] == "5/6"]; K = M.day_kind(R, A, T0, T1); extra = [e for e in A if e["split"] == "score" and e["level"] != "5/6"]
    o = sorted(ep, key=lambda e: e["start"]); cal, g, last = {}, 0, None
    for e in o: g += last is not None and (e["start"] - last).days >= 7; last = e["start"]; cal[e["id"]] = g
    assert (len(ep), len({e["unit"] for e in ep}), len(set(cal.values())), int((K == "healthy").sum().sum())) == (19, 14, 14, 17093), "sample differs from the locked protocol"
    return ep, extra, K, dict(outage={e["id"]: e["outage"] for e in ep}, calendar=cal)


def thin(hot, onsets):
    """From every moment a method was over its threshold (decision times, s), keep what scoring needs: the 24 h latched alarms, and the first hot moment after each onset and in the week before it."""
    hot = np.sort(np.asarray(hot, float)); n, keep = 0, []
    while n < len(hot): keep.append(hot[n]); n = np.searchsorted(hot, hot[n] + M.LATCH * 3600)
    for a in onsets:
        for lo in (a, a - 8 * DAY): j = np.searchsorted(hot, lo, "right"); keep += [hot[j]] if j < len(hot) else []
    return pd.to_datetime(sorted(set(keep)), unit="s", utc=True)


def own(f):
    """My own conventional alarm and change detector, written from the protocol text, not from agent 2's code. Returns decision seconds."""
    y, r, t = f.y.to_numpy(), f.ref.to_numpy(), f.index.as_unit("s").asi8 + 300; low = (r >= .2) & (y <= .9 * r); c = np.convolve(low, [1, 1, 1])[: len(low)] == 3; s, S = 0., np.zeros(len(y))
    for k in np.flatnonzero(np.isfinite(y) & (r >= .1) & (y > .05 * r)): s = min(20., max(0., s + min(.3, max(-.3, 1 - y[k] / r[k])) - .05)); S[k] = s
    return t[c], t, S


def california():
    from detect_rules import rule_scores                       # agent 2's scores, needed to undo the latch; checked against own() below
    from detect_features import ca
    ep, extra, K, groups = ca_world(); d = pd.read_parquet(OUT / "detect/alarms_ca_2107.parquet"); d = d[d.method != "shipped"]; rules = json.loads((OUT / "detect/rules_ca_fit.json").read_text()); on = {u: [pd.Timestamp(e["start"], tz=TZ).timestamp() for e in ep + extra if e["unit"] == u] for u in range(24)}
    th = d.groupby(["method", "operating_point", "fold"]).threshold.first(); alarms, stops, agree, mine_cusum = {}, {}, dict(conventional=[0, 0, 0], cusum=[0, 0, 0]), {}
    for u in range(24):
        f = stream("ca_2107", u); low = (f.y.to_numpy() < .02) & (f.ref.to_numpy() >= .3); three = np.convolve(low, [1, 1, 1])[: len(low)] == 3; stops[u] = set(f.index[three].tz_convert(TZ).tz_localize(None).normalize()); A = rule_scores(ca(u)); conv, t, S = own(f)
        for m in d.method.unique():
            for p in d.operating_point[d.method == m].unique():
                if (m, p, u % 4) not in th.index: hot = []
                elif m in ("logistic", "boosted", "boosted_model_b"): hot = d.t[(d.method == m) & (d.operating_point == p) & (d.unit == u)].to_numpy() + 300      # classifiers: only the latched file exists
                else:
                    base = "fixed" if m == "conventional" or (m.startswith("fixed_") and m != "fixed_running") else f"median{rules['rule'][p]['window'][str(u % 4)]}" if m == "rule" else m; ts, sc = A[base]; hot = ts[sc >= th[m, p, u % 4]] + 300
                alarms.setdefault((m, p), {})[u] = thin(hot, on[u])
        for name, hot, p in (("conventional", conv, "native"), ("cusum", t[S >= th.get(("cusum", "fa0.01", u % 4), np.inf)], "fa0.01")):
            got, theirs = np.array(M.latch(hot.tolist(), DAY), float), np.sort(d.t[(d.method == name) & (d.operating_point == p) & (d.unit == u)].to_numpy()) + 300; agree[name][0] += len(np.intersect1d(got, theirs)); agree[name][1] += len(got); agree[name][2] += len(theirs)
        print("inverter", u + 1, {k: v for k, v in agree.items()}, flush=True)
    W = {k: M.score_ca(a, ep, K, stops=stops) for k, a in alarms.items()}; latched = {k: M.score_ca({u: pd.to_datetime(np.sort(g.t.to_numpy()) + 300, unit="s", utc=True) for u, g in x.groupby("unit")}, ep, K) for k, x in d.groupby(["method", "operating_point"]) if k in (("conventional", "native"), ("rule", "fa0.01"), ("rule", "fa0.05"), ("cusum", "fa0.01"), ("cusum", "fa0.05"))}
    name = lambda k: f"{k[0]} @ {k[1]}"; methods = {name(k): M.summary(*w) for k, w in W.items()}
    fam = lambda m: sorted({(M.rate(w[1]), M.share(w[0])) for k, w in W.items() if k[0] == m or (m == "fixed" and k[0].startswith("fixed_") and k[0].endswith("pct"))}); curves = {m: fam(m) for m in ("rule", "cusum", "fixed", "fixed_running", "daily_energy", "logistic", "boosted", "boosted_model_b") if fam(m)}
    pair = lambda a, b: M.compare(W[a], W[b], groups); P = {}
    for p in ("fa0.01", "fa0.05"):
        P[p] = {name(b): pair(("rule", p), b) for b in (("cusum", p), ("fixed_running", p), ("daily_energy", p), ("fixed", p), ("conventional", "native"), ("daily_energy", "native")) if b in W}
        P[p + " parts removed or added"] = {name(b): pair(("rule", p), b) for b in (("median36", p), ("median36_no_spread_guard", p), ("median36_self_calibrated", p), ("median36_with_stops", p), ("logistic", p), ("boosted", p), ("boosted_model_b", p)) if b in W}
    dev = []
    for k in (("rule", "fa0.01"), ("cusum", "fa0.01"), ("conventional", "native")):
        E, T = W[k]; x = T.assign(method=name(k), losses=[int((E.unit == u).sum()) for u in T.unit], detected_7d=[int(((E.unit == u) & (E.delay <= 7)).sum()) for u in T.unit], delays_days=[[None if np.isinf(v) else round(v, 3) for v in E.delay[E.unit == u]] for u in T.unit]); x["inverter"] = x.unit + 1; dev += x.drop(columns="unit").to_dict("records")
    fold = {f"fold {k}": {name(m): dict(false_per_healthy_day=M.rate(W[m][1][W[m][1].unit % 4 == k]), detected_7d=int((W[m][0].delay[W[m][0].unit % 4 == k] <= 7).sum()), losses=int((W[m][0].unit % 4 == k).sum())) for m in (("rule", "fa0.01"), ("cusum", "fa0.01"))} for k in range(4)}
    ex = {name(k): M.score_ca(alarms[k], extra, K)[0].drop(columns="fired_before").to_dict("records") for k in (("rule", "fa0.01"), ("cusum", "fa0.01"), ("conventional", "native"))}
    per_ep = {name(k): W[k][0].set_index("id").delay.round(3).replace(np.inf, None).to_dict() for k in (("rule", "fa0.01"), ("rule", "fa0.05"), ("cusum", "fa0.01"), ("cusum", "fa0.05"), ("conventional", "native"))}
    put("primary_1_california", dict(sample=dict(losses=19, inverters=14, outages=19, calendar_groups=14, healthy_device_days=17093, unknown_device_days=int((K == "unknown").sum().sum())), v6="rule", strongest_rival="cusum", verdict={p: P[p][f"cusum @ {p}"]["verdict"] for p in ("fa0.01", "fa0.05")}, comparisons_v6_minus_other=P, methods=methods, curves=curves,
        curve_gaps_rule_minus={m: M.curve_gap(curves["rule"], c) for m, c in curves.items() if m != "rule"}, using_the_latched_file={name(k): M.summary(*w) for k, w in latched.items()}, independent_recompute={k: dict(same=v[0], mine=v[1], agent2=v[2]) for k, v in agree.items()},
        per_device=dev, per_fold=fold, delay_days_per_loss=per_ep, worsening_to_4_of_6_not_in_the_19=ex, not_used=dict(model_a="California has no measured direct light", thermal="no module temperature at this site", model_b="only in boosted_model_b")))
    for k in methods:
        if k.split(" @ ")[1] in ("native", "fa0.01", "fa0.05"): s = methods[k]; print(f"{k:38s} rate {s['false_per_healthy_day']:.4f} det {s['detected']} missed {s['missed']} med {s['median_delay_days_missed_as_14']:.2f} luck {s['alarmed_in_the_week_before']} prec {s['precision_known_days']:.2f} rev {s['alarms_to_review']}")
    for p, q in P.items():
        for b, c in q.items(): print(p, "rule -", b, c["verdict"], [round(x, 4) for x in c["rates"]], c["detected_7d_difference"], c["median_delay_difference_days"], c["false_rate_difference"], c["detected_7d_difference_other_groups"])


def tuned_rival():
    """POST HOC, after the locked verdict: the rule picked its window from five on fit data, the change detector had one slack. Give it the same five tries, same data, same criterion."""
    from detect_features import ca
    from detect_rules import FOLDS, STOP, fit_counts, labels, latch, saturating_cusum, seconds, summary, threshold
    healthy, fe = labels(); ep, _, K, groups = ca_world(); S, slacks, rows = {}, (.02, .05, .08, .10, .12), {}
    for u in range(24):
        f = ca(u); y, r = f.y.to_numpy(float), f.ref.to_numpy(float); k = np.isfinite(y) & (r >= .1) & (y > STOP * r); S[u] = {c: (seconds(f.index)[k], saturating_cusum((1 - y / np.where(r > 0, r, np.nan))[k], slack=c)) for c in slacks}
    for g in (.005, .01, .02, .05):
        al, pick = {}, {}
        for k in FOLDS:
            tr = [u for u in range(24) if u % 4 != k]; c = {}
            for x in slacks: v = threshold({u: S[u][x] for u in tr}, tr, healthy, fe, g); c[x] = (summary([fit_counts(S[u][x][0][latch(S[u][x][0], S[u][x][1] >= v)], u, healthy, fe) for u in tr])["mean_capped_h"], x, v)
            _, pick[k], v = min(c.values())
            for u in range(k, 24, 4): t, z = S[u][pick[k]]; al[u] = thin(t[z >= v] + 300, [pd.Timestamp(e["start"], tz=TZ).timestamp() for e in ep if e["unit"] == u])
        rows[g] = (M.score_ca(al, ep, K), pick)
    d = pd.read_parquet(OUT / "detect/alarms_ca_2107.parquet"); W = {n: M.score_ca({u: pd.to_datetime(np.sort(x.t.to_numpy()) + 300, unit="s", utc=True) for u, x in d[(d.method == n) & (d.operating_point == "fa0.01")].groupby("unit")}, ep, K) for n in ("rule", "logistic", "boosted")}
    put("post_hoc_tuned_change_detector", dict(note="Post hoc and after the outcome was seen. It can weaken the locked verdict, never strengthen it. The rule uses agent 2's latched file here, which moves its median delay by 5 minutes.", slacks_tried=slacks, points={f"fa{g}": dict(slack_per_fold=p, **M.summary(*w)) for g, (w, p) in rows.items()}, rule_minus_tuned={f"fa{g}": M.compare(W["rule"], w, groups) for g, (w, _) in rows.items()}, learned_minus_tuned={f"{n} fa{g}": M.compare(W[n], w, groups) for n in ("logistic", "boosted") for g, (w, _) in rows.items()}))
    for g, (w, p) in rows.items(): s, c = M.summary(*w), M.compare(W["rule"], w, groups); print(g, p, round(s["false_per_healthy_day"], 5), s["detected"], round(s["median_delay_days_missed_as_14"], 3), "| rule minus tuned", c["verdict"], c["median_delay_difference_days"], c["false_rate_difference"])


def locked_at_005():
    """Addition 3 of the protocol: at 0.05 the fit-period interval put `boosted` ahead of `rule`, so `boosted` is v6 there. Classifier alarms exist only latched, which can only slow them."""
    ep, _, K, groups = ca_world(); d = pd.read_parquet(OUT / "detect/alarms_ca_2107.parquet"); th = d.groupby(["method", "operating_point", "fold"]).threshold.first(); on = lambda u: [pd.Timestamp(e["start"], tz=TZ).timestamp() for e in ep if e["unit"] == u]; A = {}
    for u in range(24):
        conv, t, S = own(stream("ca_2107", u)); A.setdefault("conventional @ native", {})[u] = thin(conv, on(u))
        for q in ("fa0.01", "fa0.02", "fa0.05", "fa0.1"): A.setdefault(f"cusum @ {q}", {})[u] = thin(t[S >= th["cusum", q, u % 4]], on(u))
    W = {n: M.score_ca(a, ep, K) for n, a in A.items()}; L = lambda m, q: M.score_ca({u: pd.to_datetime(np.sort(x.t.to_numpy()) + 300, unit="s", utc=True) for u, x in d[(d.method == m) & (d.operating_point == q)].groupby("unit")}, ep, K)
    B = {f"{m} @ {q}": L(m, q) for m in ("boosted", "logistic") for q in ("fa0.01", "fa0.05")}; R = {f"{b} minus {n}": M.compare(w, x, groups) for b, w in B.items() for n, x in W.items()}
    put("primary_1_at_0.05_locked_v6_is_boosted", dict(note=locked_at_005.__doc__, v6="boosted @ fa0.05", strongest_rival="cusum @ fa0.05", verdict=R["boosted @ fa0.05 minus cusum @ fa0.05"]["verdict"], other_points="Every pairing except boosted @ fa0.05 minus cusum @ fa0.05 is descriptive.", comparisons=R))
    for n, c in R.items(): print(f"{n:48s}", c["verdict"], [round(x, 4) for x in c["rates"]], "7d", c["detected_7d_difference"]["value"], "median d", round(c["median_delay_difference_days"]["value"], 3), [round(x, 3) for x in c["median_delay_difference_days"]["ci95"]])


def shipped():
    """The detector that ships (app/data/v6_1/detector.json). Its settings were chosen on ALL 24 inverters before June 2021, so the dates are new but the inverters are not. Latched files on both sides."""
    ep, _, K, groups = ca_world(); d = pd.read_parquet(OUT / "detect/alarms_ca_2107.parquet"); L = lambda m, q: M.score_ca({u: pd.to_datetime(np.sort(x.t.to_numpy()) + 300, unit="s", utc=True) for u, x in d[(d.method == m) & (d.operating_point == q)].groupby("unit")}, ep, K); W = {(m, q): L(m, q) for m in ("shipped", "rule", "cusum") for q in ("fa0.01", "fa0.05")}
    put("shipped_detector", dict(note=shipped.__doc__, methods={f"shipped @ {q}": M.summary(*W["shipped", q]) for q in ("fa0.01", "fa0.05")}, comparisons={f"shipped minus {m} @ {q}": M.compare(W["shipped", q], W[m, q], groups) for m in ("rule", "cusum") for q in ("fa0.01", "fa0.05")}))
    for q in ("fa0.01", "fa0.05"): s = M.summary(*W["shipped", q]); print(q, s["false_per_healthy_day"], s["false_alarms"], s["detected"], s["median_delay_days_missed_as_14"], {m: M.compare(W["shipped", q], W[m, q])["verdict"] for m in ("rule", "cusum")})


def physical_baseline(f, lab, strong=600):
    """Electrical baseline with NO second string: voltage expected from module temperature and light, current expected from light. Straight lines fitted on the other days' healthy strong light."""
    x = np.log(f.light.clip(lower=1)); V, I = np.column_stack([np.ones(len(f)), f.t_mod, x]), np.column_stack([np.zeros(len(f)), f.light, f.light * f.t_mod]); ok = f[["v", "i", "t_mod", "light"]].notna().all(axis=1).to_numpy() & (f.light >= strong).to_numpy(); good = ok & lab; day = f.day.to_numpy(); hot, kind = np.zeros(len(f), bool), np.full(len(f), "", object)
    fit = lambda X, y, k: np.linalg.lstsq(X[k], y[k], rcond=None)[0]; med = lambda e: pd.Series(np.where(ok, e, np.nan)).rolling(18, min_periods=12).median().to_numpy()
    for d in np.unique(day[ok]):
        tr = good & (day != d); v, i = 1 - f.v.to_numpy() / (V @ fit(V, f.v.to_numpy(), tr)), 1 - f.i.to_numpy() / (I @ fit(I, f.i.to_numpy(), tr)); mv, mi = med(v), med(i); cv, ci = np.nanmax(np.where(tr, mv, np.nan)), np.nanmax(np.where(tr, mi, np.nan)); k = day == d
        hot |= k & ok & ((mv > cv) | (mi > ci)); kind[k] = np.where(mi[k] > .5, "open_circuit", np.where(mv[k] > .11, "short_circuit", "series_resistance"))
    return hot, kind


def trials():
    """UTFPR, string 2, leave one day out. A decision time is the END of its 10 s step."""
    d = pd.read_parquet(OUT / "detect/alarms_utfpr.parquet"); f = utfpr(1); lab = utfpr_raw().f_nv.astype(int).to_numpy(); g = np.arange(len(lab)) // 10; z = pd.Series(lab != 0).groupby(g).max().to_numpy(); mask = pd.Series(z.astype(float)).rolling(13, center=True, min_periods=1).max().to_numpy() > 0; light = f.light.to_numpy()
    U = [e for e in REG if e["source"] == "utfpr"]; tr = [dict(type=e["type"], day=e["split"], start_s=e["start"], end_s=e["end"]) for e in U if e["unit"] == 1]; ref = [e for e in U if e["unit"] == 0]; assert (len(tr), len(ref)) == (28, 4); bands = {"600 and over": (600, 9e9), "400 to 600": (400, 600), "200 to 400": (200, 400), "100 to 200": (100, 200)}
    hot, kind = physical_baseline(f, ~mask); t = f.index.to_numpy(); sets = {f"{m} @ {p}": (x.t.to_numpy() + 10, x.hypothesis.to_numpy()) for (m, p), x in d[d.unit == 1].groupby(["method", "operating_point"])}; first = np.array(M.latch((t[hot] + 10).tolist(), 600)); sets["own lines, no second string @ fa0"] = (first, kind[np.searchsorted(t, first - 10)])
    raw_hot = {"own lines, no second string @ fa0": np.sort(t[hot] + 10)}; R = {}
    for m, (a, hyp) in sets.items():
        o = np.argsort(a); a, hyp = np.asarray(a)[o], np.asarray(hyp)[o]; b = raw_hot.get(m, a); E = None; fa = {}
        for n, (lo, hi) in bands.items(): E, fa[n] = M.score_trials(b, tr, pd.Series(~mask & (light >= lo) & (light < hi), f.index)); fa[n].pop("at_s")
        conf = {}
        for e in tr:
            j = np.flatnonzero((a > e["start_s"]) & (a <= e["end_s"])); conf.setdefault(e["type"], {}); q = str(hyp[j[0]]) if len(j) else "missed"; conf[e["type"]][q] = conf[e["type"]].get(q, 0) + 1
        got = np.isfinite(E.delay_s); n = int(got.sum()); right = sum(v.get(k, 0) for k, v in conf.items()); R[m] = dict(detected=n, of=28, exact_ci95=M.exact(n, 28), day_ci95=M.boot_mean(got, E.day)["ci95"], days=int(E.day.nunique()), by_type={k: [int(np.isfinite(x.delay_s).sum()), len(x)] for k, x in E.groupby("type")}, median_seconds=float(E.delay_s[got].median()) if n else None, already_on=int(E.already_on.sum()),
            named_right=right, named=conf, false_alarms_by_light=fa, false_per_strong_hour=fa["600 and over"]["false_per_healthy_hour"], blamed_string_2_when_string_1_was_open=sum(bool(((b > e["start"]) & (b <= e["end"])).any()) for e in ref), missed=[f"{x.type} {x.start_s}" for x in E[~got].itertuples()])
        print(f"{m:36s}", n, "/28", R[m]["by_type"], "med", R[m]["median_seconds"], "on", R[m]["already_on"], "right", right, "FA", {k: (v["false_alarms"], round(v["healthy_hours"], 1)) for k, v in fa.items()}, "blamed", R[m]["blamed_string_2_when_string_1_was_open"])
    put("utfpr_trials", dict(note="One plant, one string worked on, scripted trials in strong sun: a case study. Trials end after about 10 minutes, so a miss is 'not within the trial'.", trials=28, days=int(pd.Series([x["day"] for x in tr]).nunique()), methods=R))


def recovery():
    import eval_audit as A
    X, D = A.decisions(); X = X[X.set == "v5 alerts"]; J = json.loads((OUT / "recovery/decisions.json").read_text())["decisions"]; lab = {i: dict(site=s, **l) for s, x in json.loads((A.ROOT / "results/v5/partial_labels.json").read_text()).items() for i, l in x.items()}; act = dict(clear="close", hold="hold", wait="open", abstain="open", incomplete="open")
    Y = pd.DataFrame([dict(site=lab[r["episode_or_stream"]]["site"], id=r["episode_or_stream"], kind=lab[r["episode_or_stream"]]["kind"], cluster=lab[r["episode_or_stream"]]["cluster"], method=("" if r["method"].startswith("v6") else "a3 ") + r["method"], act=act[r["action"]], days=(r["detail"]["index"] - lab[r["episode_or_stream"]]["clear"]) / 288) for r in J])
    chk = {}                                                    # same method, two engines
    for a3, mine in (("a3 learned", {"md_canopy": "learned @ Model A", "ca_2107": "learned @ past peer brightness"}), ("a3 W5|loss", "W5|loss"), ("a3 fixed0.005", {"md_canopy": "fixed0.005 @ Model A", "ca_2107": "fixed0.005 @ past peer brightness"}), ("a3 fixed0.01", {"md_canopy": "fixed0.01 @ Model A", "ca_2107": "fixed0.01 @ past peer brightness"}), ("a3 match2_0.1", "match2_0.1"), ("a3 v5_router", "app router")):
        for s in ("md_canopy", "ca_2107"):
            z = Y[(Y.method == a3) & (Y.site == s)].merge(X[(X.site == s) & (X.method == (mine[s] if isinstance(mine, dict) else mine))], on="id"); chk[f"{a3[3:]} | {s}"] = [int(((z.act_x == z.act_y) & (abs(z.days_x - z.days_y) < 1e-9)).sum()), len(z)]
    # v6.1: accept at the clearing, and plain waits from the recovery engine. A wait both engines have keeps its first row, and the second engine is a check on it. W7 gets two more hours there, so it is named apart.
    new = Y[Y.method.str.match(r"a3 (accept at clearance|W[1-7](\|loss)?)$") & (Y.method != "a3 W5|loss")]; new = new.assign(method=new.method.str[3:].str.replace("W7", "W7 and two hours")); both = new.merge(X[["site", "id", "method", "act", "days"]], on=["site", "id", "method"]); chk.update({f"{m} | {s}": [int(((z.act_x == z.act_y) & (abs(z.days_x - z.days_y) < 1e-9)).sum()), len(z)] for (m, s), z in both.groupby(["method", "site"])})
    Z = pd.concat([Y[Y.method.str.startswith("v6")], new[~new.method.isin(X.method)], X.drop(columns=["set", "code"])]); R = dict(engine_agreement=chk, tables={}, v6_minus_rival={}, never_close="holds nothing, closes nothing: 0 false reassurance, 0 restorations, every alert stays with a person")
    order = pd.Series({i: l.get("start") for i, l in lab.items()})
    for s, x in Z.groupby("site"):
        R["tables"][s] = {m: M.score_recovery(x, m) for m in x.method.unique()}; kinds = ["persistent", "not repeated"] if s == "md_canopy" else ["restored", "persistent"]
        R["v6_minus_rival"][s] = {k: {m: M.compare_recovery(x, "v6", m, k) for m in x.method.unique() if m != "v6"} for k in kinds}
    r = Z[(Z.site == "ca_2107") & (Z.kind == "restored")]; day = {i: int(order[i]) // 288 for i in r.id.unique()}; w = r.pivot(index="id", columns="method", values="act"); R["restorations_resampled_by_shared_day"] = {m: M.boot_mean((w["v6"] == "close").astype(float) - (w[m] == "close"), [day[i] for i in w.index]) for m in w if m != "v6"}
    put("primary_2_recovery", R); print(chk)
    for s, T in R["tables"].items():
        for m, v in T.items(): print(f"{s:10s}{m:36s}", {k: (q["closed"], q["held"], q["undecided"], q["median_days_to_close"] and round(q["median_days_to_close"], 2), q["median_days_to_hold"] and round(q["median_days_to_hold"], 2)) for k, q in v.items()})
    for s, T in R["v6_minus_rival"].items():
        for k, q in T.items():
            for m, c in q.items(): print(s, k, "v6 -", m, "held", c["held_difference"]["value"], c["held_difference"]["ci95"], "closed", c["closed_difference"]["value"], c["closed_difference"]["ci95"], "days", c["days_to_close_difference_where_both"] and (c["days_to_close_difference_where_both"]["value"], c["days_to_close_difference_where_both"]["ci95"]))


if __name__ == "__main__":
    for s in sys.argv[1:]: dict(california=california, tuned=tuned_rival, at005=locked_at_005, shipped=shipped, utfpr=trials, recovery=recovery)[s]()
