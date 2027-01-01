"""v4 step 3: label repeats, score methods, run the history comparison and the ranking experiment. Reads results/v4 and data/work/v4.

usage:
  v4_analyze.py dev    train + tune blocks only. Picks the operating points and writes results/v4/operating_points.json
  v4_analyze.py test   refuses to run without that file; scores the held-out block with those exact settings
  v4_analyze.py ga     EXPLORATORY ONLY: Georgia with the California settings, plus the 30-day flag table. Tunes nothing.

The follow-up rule, repeat rule, splits and the gate for the ranking model are written here before the test block is scored.
"""
import hashlib, json, pathlib, sys, warnings
import numpy as np, pandas as pd
from solar import position
from sites import SITES
from v4_episodes import HORIZON_STEPS as H, follow_up, peer_median, stop_runs

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
RES, WORK = ROOT / "results/v4", ROOT / "data/work/v4"
GAP = 14 * 288                          # purge between blocks: 7 days of decision wait plus 7 days of follow-up
FRAC = (0.55, 0.75)                     # train | tune | test, by decision time
FLAG_DAYS = 30
GATE = dict(train_closed=150, train_repeats=30, tune_closed=60, tune_repeats=12, test_closed=60, test_repeats=12, train_units=12)
FAMILIES = {"app": ["app"], "fixed band": ["fixed0.05", "fixed0.1", "fixed0.15", "fixed0.2"],
            "model-free control": [f"free{n}_{p}" for n in (1, 2, 3, 5) for p in (0.05, 0.1, 0.2)]}
REFERENCE = ["immediate", "wait24", "ref"]
NAMES = {"immediate": "Close at once", "wait24": "Wait 24 hours, then look", "ref": "Frozen matching (reference, uses Model B)", "app": "App: four checks, learned range",
         "fixed": "Four checks, fixed band", "free": "Model-free matching control"}
rng = np.random.default_rng(20261223)


def load(site):
    meta = json.loads((RES / f"episodes_{site}.json").read_text())
    dec = json.loads((RES / f"decisions_{site}.json").read_text())
    m = meta["meta"]; g = np.fromfile(WORK / f"{site}_grid.f32", np.float32).reshape(m["n"], m["units"]).astype(float)
    s = SITES[site]; el = position(m["t0"] + 300 * np.arange(m["n"]) + 150, s["lat"], s["lon"])[0] > 5
    M = np.column_stack([peer_median(g, i)[0] for i in range(m["units"])])
    return m, meta["episodes"], dec, g, M, el


def table(site):
    m, eps, dec, g, M, el = load(site)
    E = pd.DataFrame(eps); t0 = m["t0"]
    E["alert_t"], E["clear_t"] = t0 + 300 * E.alert, t0 + 300 * E.clear.fillna(-1)
    alerts = {u: np.sort(x.alert.to_numpy()) for u, x in E.groupby("unit")}                      # one per distinct episode
    runs = {u: np.array(stop_runs(g[:, u], M[:, u])) for u in range(m["units"])}               # every stop run
    R = E[E.restart.notna()].copy().reset_index(drop=True)
    D = {d["id"]: d for d in dec["decisions"]}
    rows = []
    for _, e in R.iterrows():
        d, u = D[e.id], int(e.unit); y, mm = g[:, u], M[:, u]
        clear = int(e.clear)
        doc_end = np.inf if pd.isna(e.doc_end) else e.doc_end
        out = dict(id=e.id, unit=u, clear=clear, alert=int(e.alert), first_stop=int(e.first_stop), restart=int(e.restart), documented_return=bool(pd.notna(e.doc_end)))
        # What each method does. close = index of the interval where it closes, or None.
        close = {"immediate": clear}
        a = clear + 288
        ok = np.isfinite(y) & np.isfinite(mm) & (mm >= 0.2) & (y >= 0.95 * np.where(np.isfinite(mm), mm, 1))
        k = None
        for i in range(a, min(clear + H, m["n"]) - 2):
            if ok[i] and ok[i + 1] and ok[i + 2]:
                k = i + 3; break
        close["wait24"] = k
        for name, v in d.items():
            if isinstance(v, dict) and "sim" in v:
                close[name] = None if v["close_t"] is None else int((v["close_t"] - t0) // 300)
        for name, c in close.items():
            out[f"close_{name}"] = c
            out[f"kind_{name}"] = ""
            if c is None:
                out[f"label_{name}"] = "open"; continue
            hit = runs[u][(runs[u] > clear) & (runs[u] <= c + H)]      # a stop run after the apparent clearing and within 7 days of the close
            rep = len(hit) > 0
            if rep: out[f"kind_{name}"] = "continued" if (hit < doc_end).any() else "new episode"
            known = follow_up(y, mm, c, el)[0] if not rep else True
            out[f"label_{name}"] = "repeat" if rep else "quiet" if known else "unknown"
        out["hours_to_close_app"] = None if close["app"] is None else (close["app"] - clear) / 12
        rows.append(out)
    T = pd.DataFrame(rows)
    # History at decision time, from earlier episodes of the same unit only.
    E = E.sort_values(["unit", "first_stop"]); feats = {}
    for u, x in E.groupby("unit"):
        a, r = x.alert.to_numpy(), x.restart.to_numpy()
        for j, (_, e) in enumerate(x.iterrows()):
            feats[e.id] = (a[:j], r[:j])
    F = []
    for _, e in T.iterrows():
        pa, pr = feats[e.id]; c = e.close_app
        c = e.clear if pd.isna(c) else int(c)
        d30, d90 = FLAG_DAYS * 288, 90 * 288
        prev = pr[-1] if len(pr) else np.nan
        mm, y = M[:, e.unit], g[:, e.unit]
        run = np.isfinite(y[e.restart:c]) & np.isfinite(mm[e.restart:c]) & (mm[e.restart:c] >= 0.1) & (y[e.restart:c] >= 0.5 * mm[e.restart:c])
        F.append(dict(prior_30d=int(((e.alert - pa) <= d30).sum()), prior_90d=int(((e.alert - pa) <= d90).sum()), flag30=bool(len(pa) and (e.alert - pa[-1]) <= d30),
                      days_since_prev_restart=np.nan if np.isnan(prev) else (c - prev) / 288, stop_hours=(e.restart - e.first_stop) / 12, operating_hours=float(run.sum()) / 12))
    T = pd.concat([T, pd.DataFrame(F)], axis=1)
    T["decide_t"] = t0 + 300 * T.clear
    # Outage clusters: episodes of one unit with under 14 days between them stay together.
    T = T.sort_values(["unit", "clear"]).reset_index(drop=True); cl, last, k = [], {}, 0
    for _, e in T.iterrows():
        if e.unit not in last or e.alert - last[e.unit] > GAP: k += 1
        last[e.unit] = e.clear + H; cl.append(k)
    T["cluster"] = cl
    return T, m


def blocks(T):
    """Time-separated blocks by decision time, whole clusters only, purged by GAP either side of each boundary."""
    first = T.groupby("cluster").clear.transform("min"); end = T.groupby("cluster").clear.transform("max") + 2 * H
    b1, b2 = np.quantile(first, FRAC[0]), np.quantile(first, FRAC[1])
    B = np.where(end <= b1, "train", np.where((first >= b1 + GAP) & (end <= b2), "tune", np.where(first >= b2 + GAP, "test", "purged")))
    return pd.Series(B, T.index), (float(b1), float(b2))


def method_names(T):
    return sorted({c[6:] for c in T.columns if c.startswith("label_")})


def counts(x, name):
    L = x[f"label_{name}"]
    K = x[f"kind_{name}"]
    return dict(n=len(x), closed=int((L != "open").sum()), repeat=int((L == "repeat").sum()), continued=int((K == "continued").sum()), new_episode=int((K == "new episode").sum()), quiet=int((L == "quiet").sum()), unknown=int((L == "unknown").sum()), open=int((L == "open").sum()))


def per100(c):
    return dict(quiet_per_100=100 * c["quiet"] / max(c["n"], 1), repeat_per_100=100 * c["repeat"] / max(c["n"], 1),
                repeat_share_of_known_closes=c["repeat"] / max(c["repeat"] + c["quiet"], 1), unknown_follow_up_share_of_closes=c["unknown"] / max(c["closed"], 1))


def boot(x, names, B=1000):
    """Resample inverters. Returns, per method, a 95% interval for quiet/100 and repeat/100, and for the difference to each other method."""
    units = x.unit.unique(); idx = {u: np.flatnonzero(x.unit.to_numpy() == u) for u in units}
    A = {n: np.array([[(x[f"label_{n}"].to_numpy()[idx[u]] == lab).sum() for lab in ("quiet", "repeat")] for u in units]) for n in names}
    N = np.array([len(idx[u]) for u in units]); W = rng.multinomial(len(units), np.ones(len(units)) / len(units), size=B)
    tot = W @ N
    out = {n: (W @ A[n]) / tot[:, None] * 100 for n in names}
    return out


def ci(v):
    return [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))]


def pick(dev, names, ref_repeat):
    """Operating point rule, fixed before the test block: the most quiet closes per 100 whose repeats per 100 do not exceed the
    app's on the same development rows. If none qualifies, the one with fewest repeats."""
    rows = []
    for n in names:
        c = counts(dev, n); rows.append((n, c["quiet"] / max(c["n"], 1) * 100, c["repeat"] / max(c["n"], 1) * 100))
    good = [r for r in rows if r[2] <= ref_repeat]
    return max(good, key=lambda r: r[1])[0] if good else min(rows, key=lambda r: (r[2], -r[1]))[0]


def score(T, names, label):
    out = {}
    for n in names:
        c = counts(T, n); h = T[f"close_{n}"].dropna(); d = (h - T.loc[h.index, "clear"]) / 12
        out[n] = {**c, **per100(c), "median_hours_to_close": None if not len(d) else float(d.median())}
    return out


def history(T):
    """Recent-alert flag on the app's own closures: what happens when the previous alert on the same inverter was within 30 days."""
    c = T[T.label_app.isin(["quiet", "repeat"])]
    g = {}
    for k, x in c.groupby("flag30"):
        g["prior alert within 30 days" if k else "no prior alert within 30 days"] = dict(closes=len(x), repeat=int((x.label_app == "repeat").sum()), quiet=int((x.label_app == "quiet").sum()), repeat_share=float((x.label_app == "repeat").mean()))
    # leave-one-inverter-out range of the gap
    gaps = []
    for u in c.unit.unique():
        y = c[c.unit != u]; a = y[y.flag30], y[~y.flag30]
        if len(a[0]) and len(a[1]): gaps.append(100 * ((a[0].label_app == "repeat").mean() - (a[1].label_app == "repeat").mean()))
    return dict(groups=g, leave_one_inverter_out_gap_points=[float(min(gaps)), float(max(gaps))] if gaps else None)


def ranking(tr, tu, te=None):
    """Small L2 logistic regression on history only. Ranking for review, not a probability. Returns None if the gate is not met."""
    from sklearn.linear_model import LogisticRegression
    cols = ["prior_30d", "prior_90d", "days_since_prev_restart", "stop_hours", "operating_hours"]
    lab = lambda x: x[x.label_app.isin(["quiet", "repeat"])]
    tr, tu = lab(tr), lab(tu); te = None if te is None else lab(te)
    have = dict(train_closed=len(tr), train_repeats=int((tr.label_app == "repeat").sum()), train_units=int(tr.unit.nunique()), train_clusters=int(tr.cluster.nunique()),
                tune_closed=len(tu), tune_repeats=int((tu.label_app == "repeat").sum()))
    if te is not None: have.update(test_closed=len(te), test_repeats=int((te.label_app == "repeat").sum()))
    fails = [k for k, v in GATE.items() if k in have and have[k] < v]
    if fails: return dict(fitted=False, gate=GATE, have=have, failed=fails, note="Too little independent history: no model was fitted. The recent-alert flag is shown as a description only.")

    def prep(x, stats=None):
        z = np.column_stack([np.log1p(x.prior_30d), np.log1p(x.prior_90d), np.log1p(x.days_since_prev_restart.fillna(365).clip(upper=365)), x.days_since_prev_restart.isna().astype(float), np.log1p(x.stop_hours), np.log1p(x.operating_hours)])
        if stats is None: stats = (z.mean(0), z.std(0) + 1e-9)
        return (z - stats[0]) / stats[1], stats
    Xa, st = prep(tr); ya = (tr.label_app == "repeat").to_numpy()
    best = None
    for C in (0.01, 0.03, 0.1, 0.3, 1.0):
        mdl = LogisticRegression(C=C, max_iter=500).fit(Xa, ya); p = mdl.predict_proba(prep(tu, st)[0])[:, 1]; yb = (tu.label_app == "repeat").to_numpy()
        ll = -np.mean(yb * np.log(np.clip(p, 1e-6, 1)) + (1 - yb) * np.log(np.clip(1 - p, 1e-6, 1)))
        if best is None or ll < best[0]: best = (ll, C, mdl)
    out = dict(fitted=True, gate=GATE, have=have, C=best[1], tune_log_loss=float(best[0]), features=cols + ["(missing history flag)"], coefficients=[float(v) for v in best[2].coef_[0]])
    out["_model"], out["_stats"] = best[2], st
    if te is not None:
        p = best[2].predict_proba(prep(te, st)[0])[:, 1]; y = (te.label_app == "repeat").to_numpy(); flag = te.flag30.to_numpy()
        K = int(flag.sum()); res = {}
        def at(K, order): return int(y[order[:K]].sum())
        by_model = np.argsort(-p, kind="stable"); by_flag = np.argsort(-(flag.astype(float) + 1e-9 * p), kind="stable")   # flag first; its own ties broken by the model only for the matched-count helper
        res["review_count_flag"] = K
        res["repeats_in_test"] = int(y.sum())
        res["repeats_caught_by_flag"] = int(y[flag].sum())
        res["repeats_caught_by_model_same_count"] = at(K, by_model)
        res["fractions"] = {f"{int(f * 100)}%": dict(model=at(max(1, round(f * len(y))), by_model), flag=int(y[np.argsort(-(flag.astype(float) + rng.random(len(y)) * 1e-6))[: max(1, round(f * len(y)))]].sum())) for f in (0.1, 0.2, 0.3)}
        units = te.unit.to_numpy(); U = np.unique(units); d = []
        for _ in range(1000):
            s = rng.choice(U, len(U)); ix = np.concatenate([np.flatnonzero(units == u) for u in s]); yy, pp, ff = y[ix], p[ix], flag[ix]; k = int(ff.sum())
            d.append(int(yy[np.argsort(-pp, kind="stable")[:k]].sum()) - int(yy[ff].sum()))
        res["model_minus_flag_repeats_caught_ci95"] = ci(d)
        out["test"] = res
    return out


def clean(o):
    return {k: clean(v) for k, v in o.items() if not k.startswith("_")} if isinstance(o, dict) else o


def stage_dev(site="ca_2107"):
    T, m = table(site); B, cut = blocks(T); T["block"] = B
    dev = T[T.block.isin(["train", "tune"])]
    names = method_names(T)
    ref = counts(dev, "app"); ref_rep = ref["repeat"] / ref["n"] * 100
    op = {fam: pick(dev, fs, ref_rep) for fam, fs in FAMILIES.items() if fam != "app"}; op["app"] = "app"
    sc = {b: score(T[T.block == b], names, b) for b in ("train", "tune")}
    R = dict(version="v4-1", stage="dev", site=site, blocks={b: int((T.block == b).sum()) for b in ("train", "tune", "test", "purged")}, boundaries_unix=cut,
             operating_points=op, rule="most quiet closes per 100 returned episodes with repeats per 100 not above the app's, on train+tune", dev_app_repeat_per_100=ref_rep,
             dev_scores=sc, history=history(dev), ranking=clean(ranking(T[T.block == "train"], T[T.block == "tune"])))
    (RES / "dev_summary.json").write_text(json.dumps(R, indent=1))
    h = hashlib.sha256(json.dumps(op, sort_keys=True).encode() + pathlib.Path(__file__).read_bytes()).hexdigest()
    (RES / "operating_points.json").write_text(json.dumps(dict(operating_points=op, written_before_test_block=True, sha256_of_points_and_analysis_code=h), indent=1))
    print(json.dumps({k: R[k] for k in ("blocks", "operating_points", "dev_app_repeat_per_100", "history", "ranking")}, indent=1, default=str))
    for n in ["immediate", "wait24", "ref", "app", op["fixed band"], op["model-free control"]]:
        print(n, {b: {k: round(v, 2) if isinstance(v, float) else v for k, v in sc[b][n].items()} for b in sc})


def stage_test(site="ca_2107"):
    if not (RES / "operating_points.json").exists(): sys.exit("Run the dev stage first. The test block is scored only with operating points written before it.")
    op = json.loads((RES / "operating_points.json").read_text())["operating_points"]
    T, m = table(site); B, cut = blocks(T); T["block"] = B
    tr, tu, te = (T[T.block == b] for b in ("train", "tune", "test"))
    chosen = {"Close at once": "immediate", "Wait 24 hours, then look": "wait24", NAMES["ref"]: "ref", NAMES["free"]: op["model-free control"], NAMES["fixed"]: op["fixed band"], NAMES["app"]: "app"}
    sc = score(te, list(chosen.values()), "test"); names = list(chosen.values()); bs = boot(te, names)
    for lab, n in chosen.items():
        sc[n]["quiet_per_100_ci95"], sc[n]["repeat_per_100_ci95"] = ci(bs[n][:, 0]), ci(bs[n][:, 1])
    diff = {}
    for other in ("immediate", "wait24", "ref", op["model-free control"], op["fixed band"]):
        diff[f"app minus {other}"] = dict(quiet_per_100_ci95=ci(bs["app"][:, 0] - bs[other][:, 0]), repeat_per_100_ci95=ci(bs["app"][:, 1] - bs[other][:, 1]),
                                         quiet_per_100=float(sc["app"]["quiet_per_100"] - sc[other]["quiet_per_100"]), repeat_per_100=float(sc["app"]["repeat_per_100"] - sc[other]["repeat_per_100"]))
    # the whole control frontier, shown not tuned: every setting on the test block
    frontier = {n: score(te, [n], "t")[n] for n in FAMILIES["model-free control"] + FAMILIES["fixed band"] + ["app"]}
    # calendar-block sensitivity: resample 90-day blocks of decision time instead of inverters
    bl = ((te.clear - te.clear.min()) // (90 * 288)).to_numpy(); ub = np.unique(bl); cal = {}
    for n in names:
        L = te[f"label_{n}"].to_numpy(); v = []
        for _ in range(1000):
            ix = np.concatenate([np.flatnonzero(bl == b) for b in rng.choice(ub, len(ub))]); v.append(100 * (L[ix] == "repeat").sum() / len(ix))
        cal[n] = ci(v)
    # Equal review volume: the setting of each rival whose NUMBER of closes is nearest the app's. Only counts choose it, never outcomes.
    ew = {}
    for fam in ("model-free control", "fixed band"):
        m_ = min(FAMILIES[fam], key=lambda n: (abs(counts(te, n)["closed"] - counts(te, "app")["closed"]), n)); ew[fam] = m_
    units_te = te.unit.to_numpy(); Ut = np.unique(units_te); share = {k: [] for k in ew}
    lab = {n: te[f"label_{n}"].to_numpy() for n in ["app"] + list(ew.values())}
    for _ in range(1000):
        pick_ = rng.choice(Ut, len(Ut)); ix = np.concatenate([np.flatnonzero(units_te == u) for u in pick_])
        sh = lambda n: (lab[n][ix] == "repeat").sum() / max((lab[n][ix] != "open").sum(), 1)
        for k, n in ew.items(): share[k].append(sh("app") - sh(n))
    equal = {k: dict(setting=n, closed=counts(te, n)["closed"], app_closed=counts(te, "app")["closed"], repeats_per_close=counts(te, n)["repeat"] / max(counts(te, n)["closed"], 1),
                     app_repeats_per_close=counts(te, "app")["repeat"] / max(counts(te, "app")["closed"], 1), app_minus_rival_repeats_per_close_ci95=ci(share[k]), quiet=counts(te, n)["quiet"], app_quiet=counts(te, "app")["quiet"]) for k, n in ew.items()}
    # The app with a recent-alert flag: flagged closes go to a person instead of being closed.
    ap = te[te.label_app != "open"]; keep = ap[~ap.flag30]
    app_flag = dict(app_closed=len(ap), withheld_by_flag=int(ap.flag30.sum()), still_closed=len(keep), quiet=int((keep.label_app == "quiet").sum()), repeat=int((keep.label_app == "repeat").sum()), unknown=int((keep.label_app == "unknown").sum()),
                    quiet_per_100=100 * int((keep.label_app == "quiet").sum()) / len(te), repeat_per_100=100 * int((keep.label_app == "repeat").sum()) / len(te))
    after = T[T.decide_t > pd.Timestamp("2021-06-07", tz="UTC").timestamp()]
    ranking_res = clean(ranking(tr, tu, te))
    R = dict(version="v4-1", stage="test", site=site, operating_points=op, blocks={b: int((T.block == b).sum()) for b in ("train", "tune", "test", "purged")},
             returned_episodes_total=len(T), test_scores=sc, equal_workload=equal, app_plus_recent_alert_flag=app_flag, paired_differences=diff, frontier_test_block=frontier, calendar_block_repeat_per_100_ci95=cal,
             history_test=history(te), history_all=history(T), ranking=ranking_res,
             after_model_b_training_all_rows={n: score(after, [n], "a")[n] for n in ("immediate", "ref", op["model-free control"], op["fixed band"], "app")},
             trace_of_one_closed_episode=None)
    (RES / "summary_ca.json").write_text(json.dumps(R, indent=1))
    T.drop(columns=[]).to_csv(RES / "episodes_labeled_ca.csv", index=False)
    print(json.dumps({k: R[k] for k in ("blocks", "paired_differences", "history_test", "ranking")}, indent=1, default=str))
    for n in names: print(n, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in sc[n].items() if not isinstance(v, list)})


def stage_ga():
    """Exploratory. Georgia already informed the idea, so this cannot confirm it. Nothing is tuned here."""
    op = json.loads((RES / "operating_points.json").read_text())["operating_points"]
    T, m = table("ga_9069"); names = ["immediate", "wait24", "ref", op["model-free control"], op["fixed band"], "app"]
    sc = score(T, names, "ga"); bs = boot(T, names)
    for n in names: sc[n]["quiet_per_100_ci95"], sc[n]["repeat_per_100_ci95"] = ci(bs[n][:, 0]), ci(bs[n][:, 1])
    old = pd.read_parquet(ROOT / "results/trips_ga_9069.parquet").sort_values(["unit", "start"]).reset_index(drop=True)
    old["prior30"] = old.groupby("unit").start.diff() <= pd.Timedelta("30D")
    c = old[old["again CloudProbe combined"].astype(str).isin(["True", "False"])]
    rec = {str(k): dict(closes=len(x), repeat=int((x["again CloudProbe combined"].astype(str) == "True").sum())) for k, x in c.groupby("prior30")}
    R = dict(version="v4-1", stage="ga-exploratory", note="Georgia informed the 30-day idea. Exploratory only, no tuning, no claim.", v4_definitions_scores=sc, history_v4=history(T), reproduced_frozen_table=rec)
    (RES / "summary_ga_exploratory.json").write_text(json.dumps(R, indent=1))
    print(json.dumps(R, indent=1, default=str)[:3500])


if __name__ == "__main__":
    {"dev": stage_dev, "test": stage_test, "ga": stage_ga}[sys.argv[1]]()
