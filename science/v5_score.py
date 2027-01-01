"""v5 step 2: label and score the engine's decisions as docs/V5_PROTOCOL.md says. Writes results/v5/scores.json.

The engine (JavaScript) decides and never sees an outcome. This file (Python) finds stops again on its own and never decides. Reads results/v4 only.
"""
import json, pathlib, sys
import numpy as np, pandas as pd
from v5_audit import peer_mid, run_ends, V4, OUT, ROOT

H, GAP = 7 * 288, 14 * 288
rng = np.random.default_rng(20261223)
PLAIN = [f"W{k}" for k in range(7)]
EXPO = ["+e60", "+e120", "+e300", "+e600", "+e900"]; WAIT = ["", "+w1", "+w2", "+w3"]
MATCH = [f"match{n}_{p}" for n in (1, 2, 3, 5) for p in ("0.05", "0.1", "0.2")]; FIXED = [f"fixed{b}" for b in ("0.05", "0.1", "0.15", "0.2")]
FAM = {"Plain watch": PLAIN, "Plain watch, history hold": [f"{w}#h{h}" for w in PLAIN for h in (1, 3, 5)],
       "Exposure alone": [f"E{e}" for e in EXPO],
       "Matching, no model": [m + w for m in MATCH for w in WAIT], "Matching + exposure": [m + e for m in MATCH for e in EXPO],
       "Four checks, fixed range": [f + w for f in FIXED for w in WAIT], "Four checks, learned range": ["learned" + w for w in WAIT],
       "Four checks, fixed + exposure": [f + e for f in FIXED for e in EXPO], "Four checks, learned + exposure": ["learned" + e for e in EXPO]}
FAM["Proposed v5"] = [m + h for m in FAM["Four checks, fixed + exposure"] + FAM["Four checks, learned + exposure"] for h in ("", "#h1", "#h3", "#h5")]


class Site:
    """Stops, reference and follow-up for one site under one definition."""
    def __init__(self, site, wide=False, stop=.02, peer=.30, run=3, like=None):
        meta = json.loads((V4 / f"episodes_{site}.json").read_text())["meta"]; self.t0, self.n, self.U = meta["t0"], meta["n"], meta["units"]
        self.A = like.A if like else np.fromfile(ROOT / f"data/work/v4/{site}_grid.f32", np.float32).reshape(self.n, self.U).astype(float)
        self.M = like.M if like else np.column_stack([peer_mid(self.A, u) for u in range(self.U)]); self.ref = self.M
        if wide: self.ref = np.fmax(self.M, np.column_stack([sixth(np.delete(self.A, u, 1)) for u in range(self.U)]))
        self.low = (self.A < stop) & (self.ref >= peer); self.conf = np.column_stack([run_ends(self.low[:, u], run) for u in range(self.U)])
        self.at = [np.flatnonzero(self.conf[:, u]) for u in range(self.U)]
        strong = self.M >= .30; z = np.zeros((1, self.U)); self.cs = np.vstack([z, np.cumsum(strong, 0)]); self.cr = np.vstack([z, np.cumsum(strong & np.isfinite(self.A), 0)])

    def next_stop(self, u, c):
        a = self.at[u]; j = np.searchsorted(a, c); return int(a[j]) if j < len(a) else 10**9

    def label(self, u, c, chances=24):
        """repeat | quiet | unknown for a recommendation at decision index c. A stop confirmed at interval c or later is after the decision."""
        s = self.next_stop(u, c)
        if s < c + H: return "repeat", s
        if c + H > self.n: return "unknown", None
        k = self.cs[c + H, u] - self.cs[c, u]; r = self.cr[c + H, u] - self.cr[c, u]
        return ("quiet" if k >= chances and r / max(k, 1) >= .8 else "unknown"), None


def sixth(X):
    Y = np.where(np.isfinite(X), X, -1.); return np.where(np.isfinite(X).sum(1) >= 6, np.partition(Y, -6, axis=1)[:, -6], np.nan)


def load(tag):
    d = json.loads((OUT / f"decisions_{tag}.json").read_text()); ids = [r["id"] for r in d["decisions"]]
    act = np.array([[x[0] for x in r["rows"]] for r in d["decisions"]]); ix = np.array([[x[1] for x in r["rows"]] for r in d["decisions"]]); code = np.array([[x[2] for x in r["rows"]] for r in d["decisions"]])
    return d, ids, {m: i for i, m in enumerate(d["methods"])}, act, ix, code


def earlier(site, days, file=None):
    """Distinct earlier episodes whose documented return was complete at clearing, in the last `days`. Computed here, apart from the engine."""
    eps = json.loads((file or V4 / f"episodes_{site}.json").read_text())["episodes"]; out = {}
    for u in {e["unit"] for e in eps}:
        x = [e for e in eps if e["unit"] == u]
        for e in x:
            if e["clear"] is not None: out[e["id"]] = sum(1 for p in x if p["first_stop"] < e["first_stop"] and p["doc_end"] is not None and e["clear"] - days * 288 < p["doc_end"] <= e["clear"])
    return out


class Bench:
    def __init__(self, site, tag=None, chances=24, hist_days=30, S=None, file=None):
        self.S = S or Site(site); self.d, ids, self.m, self.act, self.ix, self.code = load(tag or site); self.chances = chances
        eps = {e["id"]: e for e in json.loads((file or V4 / f"episodes_{site}.json").read_text())["episodes"]}; h = earlier(site, hist_days, file)
        self.E = pd.DataFrame([dict(id=i, unit=eps[i]["unit"], clear=eps[i]["clear"], alert=eps[i]["alert"], first_stop=eps[i]["first_stop"], prior=h[i]) for i in ids]); self.cache = {}

    def closes(self, name):
        """Decision index of each recommended close (0 = none). '#hN' holds cases with at least N earlier episodes."""
        base, _, hold = name.partition("#h"); k = self.m[base]; c = np.where(self.act[:, k] == "c", self.ix[:, k], 0)
        return np.where(self.E.prior >= int(hold), 0, c) if hold else c

    def labels(self, name):
        if name not in self.cache:
            c = self.closes(name); L = [("open", None) if not x else self.S.label(u, x, self.chances) for u, x in zip(self.E.unit, c)]
            self.cache[name] = (np.array([a for a, _ in L]), np.array([-1 if b is None else b for _, b in L]), c)
        return self.cache[name]

    def score(self, name, rows):
        L, at, c = (a[rows] for a in self.labels(name)); clear, unit = self.E.clear.to_numpy()[rows], self.E.unit.to_numpy()[rows]; n = len(rows)
        q, r, k = (L == "quiet"), (L == "repeat"), (L == "unknown"); done = L != "open"; d = (c[done] - clear[done]) / 288
        late = sum(1 for u, a, b in zip(unit[done], c[done], clear[done]) if self.S.next_stop(u, a) < b + 2 * H)
        cross = sum(1 for u, a in zip(unit[done], c[done]) if self.S.low[a - 1, u])
        return dict(n=n, closed=int(done.sum()), quiet=int(q.sum()), repeat=int(r.sum()), unknown=int(k.sum()), to_person=int(n - done.sum()), quiet_per_100=100 * q.sum() / n, repeat_per_100=100 * r.sum() / n,
                    repeat_share=float(r.sum() / max(r.sum() + q.sum(), 1)), repeat_per_100_if_unknown_repeat=100 * (r.sum() + k.sum()) / n, repeat_by_day_14=int(late), low_run_crossing_decision=int(cross),
                    distinct_repeat_stops=len(set(zip(unit[r], at[r]))), inverters_with_repeats=len(set(unit[r])), delay_days=dict(zip(("p10", "median", "p90"), np.quantile(d, [.1, .5, .9]).round(2).tolist())) if done.any() else None)


def choose(B, names, rows, budget):
    """The protocol's rule. Returns the setting name."""
    s = [(n, B.score(n, rows)) for n in names]; fit = [x for x in s if x[1]["repeat_per_100"] <= budget + 1e-9]; med = lambda x: x["delay_days"]["median"] if x["delay_days"] else 99
    if fit: return min(fit, key=lambda x: (-x[1]["quiet"], x[1]["repeat"], med(x[1]), x[0]))[0]
    return min(s, key=lambda x: (x[1]["repeat"], -x[1]["quiet"], x[0]))[0]


def paired(B, a, b, rows, group, N=2000):
    """Paired difference a minus b per 100 episodes, resampling whole groups."""
    g = np.asarray(group)[rows]; G, inv = np.unique(g, return_inverse=True); W = rng.multinomial(len(G), np.ones(len(G)) / len(G), size=N); out = {}
    dot = lambda x: np.einsum("ij,j->i", W.astype(float), x.astype(float))      # einsum, because macOS matmul raises false warnings
    tot = dot(np.bincount(inv))
    La, Lb = B.labels(a)[0][rows], B.labels(b)[0][rows]; cnt = lambda x: np.bincount(inv, weights=x.astype(float), minlength=len(G))
    for k in ("quiet", "repeat"):
        v = 100 * dot(cnt(La == k) - cnt(Lb == k)) / tot; assert np.isfinite(v).all(); out[k] = dict(diff=float(100 * ((La == k).sum() - (Lb == k).sum()) / len(rows)), ci95=np.quantile(v, [.025, .975]).round(2).tolist())
    sh = lambda L: dot(cnt(L == "repeat")) / np.maximum(dot(cnt((L == "repeat") | (L == "quiet"))), 1)
    v = 100 * (sh(La) - sh(Lb)); out["repeat_share_points"] = dict(diff=float(100 * (B.score(a, rows)["repeat_share"] - B.score(b, rows)["repeat_share"])), ci95=np.quantile(v, [.025, .975]).round(1).tolist())
    return out


def folds(B):
    """v4 clusters. Rows for (A) early, (B) v4 train -> tune, (C) v4 train+tune -> the 434."""
    T = pd.read_csv(V4 / "episodes_labeled_ca.csv")[["id", "cluster", "block"]]; E = B.E.merge(T, on="id", how="left"); assert E.block.notna().all() and (E.id == B.E.id).all()
    f, e = E.groupby("cluster").clear.transform("min"), E.groupby("cluster").clear.transform("max") + 2 * H; b0, b1 = np.quantile(f, .35), np.quantile(f, .55); w = lambda m: np.flatnonzero(np.asarray(m))
    return E, {"A": (w(e <= b0), w((f >= b0 + GAP) & (e <= b1))), "B": (w(E.block == "train"), w(E.block == "tune")), "C": (w(E.block.isin(["train", "tune"])), w(E.block == "test"))}


def tickets(B, name, rows):
    """Later episodes join the ticket that is still open. A ticket closes only when the method recommends it."""
    L, at, c = B.labels(name); E = B.E.iloc[rows].assign(c=c[rows], L=L[rows]).sort_values(["unit", "alert"]); T = dict(tickets=0, closed=0, back_within_7_days=0, quiet=0, unknown=0, still_open=0, open_days=0., episodes_joined=0)
    for u, x in E.groupby("unit"):
        start = None
        for e in x.itertuples():
            if start is None: start = e.alert; T["tickets"] += 1
            else: T["episodes_joined"] += 1
            if e.c: T["closed"] += 1; T["open_days"] += (e.c - start) / 288; T[{"repeat": "back_within_7_days"}.get(e.L, e.L)] += 1; start = None
        if start is not None: T["still_open"] += 1; T["open_days"] += (x.clear.max() + H - start) / 288
    T["open_days"] = round(T["open_days"]); return T


def main():
    B = Bench("ca_2107"); E, F = folds(B); unit, S = B.E.unit.to_numpy(), B.S; R = dict(version="v5-score-1", engine=B.d["version"], note="Retrospective. California outcomes were known before v5 was designed.")
    # Reconcile with v4, episode by episode: with the check off the engine must give v4's closes for all 17 settings.
    T = pd.read_csv(V4 / "episodes_labeled_ca.csv").set_index("id").loc[B.E.id]; bad = {}
    old = lambda s: "app" if s == "learned" else s.replace("match", "free")
    for s in ["learned"] + FIXED + MATCH: bad[s] = int((T[f"close_{old(s)}"].fillna(0).astype(int).to_numpy() != B.closes(s + "|nocheck")).sum())
    # Engine and scorer must agree on every held stop.
    k = B.m["W6"]; held = B.code[:, k] == "stopped"; mine = np.array([S.next_stop(u, a) + 1 for u, a in zip(unit, B.E.clear)])
    R["reconcile"] = dict(v4_close_mismatches=bad, stop_time_mismatches=int((mine[held] != B.ix[held, k]).sum()), stops_checked=int(held.sum()))
    te = F["C"][1]; ev = {}
    for m in ("learned", "fixed0.05", "match1_0.1"):
        a, b = B.closes(m + "|nocheck")[te], B.closes(m)[te]; why = pd.Series(B.code[te][:, B.m[m]][(a > 0) & (b == 0)]).value_counts().to_dict(); ev[m] = dict(v4_closes=int((a > 0).sum()), kept=int(((a > 0) & (a == b)).sum()), moved_later=int(((a > 0) & (b > 0) & (a != b)).sum()), withheld=why)
    R["changes_from_v4"] = ev
    # Settings by fold
    R["folds"] = {}
    for f, (dv, evl) in F.items():
        bud = B.score("match1_0.1", dv)["repeat_per_100"]; pick = {n: choose(B, s, dv, bud) for n, s in FAM.items()}
        R["folds"][f] = dict(choose_on=len(dv), scored=len(evl), learned_range_in_sample=f != "C", budget_repeats_per_100=bud, picked=pick, scores={n: B.score(s, evl) for n, s in pick.items()}, dev_scores={n: B.score(s, dv) for n, s in pick.items()},
                             v5_minus_plain=paired(B, pick["Proposed v5"], pick["Plain watch"], evl, unit))
    pick = R["folds"]["C"]["picked"]; dv = F["C"][0]; bud = R["folds"]["C"]["budget_repeats_per_100"]; R["selected"] = pick
    R["other_budgets"] = {str(x): {n: dict(setting=(s_ := choose(B, FAM[n], dv, bud * x)), **{q: B.score(s_, te)[q] for q in ("closed", "quiet", "repeat", "unknown")}, delay=B.score(s_, te)["delay_days"]) for n in ("Plain watch", "Exposure alone", "Matching, no model", "Four checks, fixed range", "Proposed v5")} for x in (.5, 2)}
    # Unseen inverters: choose on 3/4 of inverters (earlier dates), score on the other quarter (later dates)
    held = {n: dict(quiet=0, repeat=0, unknown=0, n=0, settings=[]) for n in FAM}
    for q in range(4):
        d_, t_ = dv[unit[dv] % 4 != q], te[unit[te] % 4 == q]; b_ = B.score("match1_0.1", d_)["repeat_per_100"]
        for n, s in FAM.items():
            x = choose(B, s, d_, b_); y = B.score(x, t_); held[n]["settings"].append(x)
            for z in ("quiet", "repeat", "unknown", "n"): held[n][z] += y[z]
    R["unseen_inverters"] = held
    # Main table on the 434
    main_ = {"Close at clearing": "W0", "v4 app, as published": "learned|nocheck", "v4 app + stop check": "learned", "v4 matcher, as published": "match1_0.1|nocheck", "v4 matcher + stop check": "match1_0.1", "v4 fixed range + stop check": "fixed0.05", **{n: pick[n] for n in FAM}}
    R["main"] = {n: dict(setting=s, **B.score(s, te)) for n, s in main_.items()}; ref = pick["Plain watch"]; v5 = pick["Proposed v5"]
    block = (B.E.clear.to_numpy() - B.E.clear.min()) // (90 * 288)
    cmp_ = {"v5 minus plain watch": (v5, ref), "v5 minus v4 app + stop check": (v5, "learned"), "v5 minus matching": (v5, pick["Matching, no model"]), "v5 minus exposure alone": (v5, pick["Exposure alone"]), "learned minus fixed, with exposure": (pick["Four checks, learned + exposure"], pick["Four checks, fixed + exposure"]),
            "v4 app + stop check minus plain watch": ("learned", ref), "exposure alone minus plain watch": (pick["Exposure alone"], ref)}
    R["paired"] = {n: dict(a=a, b=b, by_inverter=paired(B, a, b, te, unit), by_90_days=paired(B, a, b, te, block)) for n, (a, b) in cmp_.items()}
    p = R["paired"]["v5 minus plain watch"]["by_inverter"]; R["question_1_passed"] = bool(p["quiet"]["ci95"][0] > 0 and p["repeat"]["ci95"][1] <= 0)
    # The published v4 labels (stops before OR after) for the v4 rows, so the change in counting is visible
    R["frontier"] = {n: dict((k, B.score(n, te)[k]) for k in ("closed", "quiet", "repeat", "unknown", "delay_days")) for n in sorted({x for s in FAM.values() for x in s})}
    # Question 2: exposure against waiting at the nearest number of closes, and against shuffled exposure delays
    q2 = {}
    for base in ("learned", "fixed0.05", "E"):
        for e in EXPO:
            x = base + e; n = B.score(x, te)["closed"]; pool = PLAIN if base == "E" else [base + w for w in ("+w1", "+w2", "+w3")]; w = min(pool, key=lambda s: (abs(B.score(s, te)["closed"] - n), s))
            q2[x] = dict(wait_setting=w, exposure={k: B.score(x, te)[k] for k in ("closed", "quiet", "repeat", "delay_days")}, wait={k: B.score(w, te)[k] for k in ("closed", "quiet", "repeat", "delay_days")}, diff=paired(B, x, w, te, unit, 1000), shuffled=shuffle(B, base, x, te))
    R["exposure_vs_wait"] = q2
    # Question 4: parts removed one at a time from the proposed v5
    b0, _, h0 = v5.partition("#"); sel, _, add = b0.partition("+"); add = "+" + add; h0 = "#" + h0 if h0 else ""; other = "learned" if sel != "learned" else pick["Four checks, fixed + exposure"].split("+")[0]
    ab = {"Proposed v5": v5, "without the history hold": b0, "without exposure": sel + h0, "one retest instead of two": f"{sel}{add}|one{h0}", ("learned" if other == "learned" else "fixed") + " range instead": other + add + h0, "without any retest (exposure only)": "E" + add + h0, "without the stop check": b0 + "|nocheck" + h0, "none of the additions (v4 form)": sel + "|nocheck"}
    R["ablation"] = {n: dict(setting=s, **B.score(s, te), vs_v5=paired(B, s, v5, te, unit, 1000)) for n, s in ab.items()}
    # The same number of closes: each method beside the plain watch whose close count is nearest. Counts choose the pair, never outcomes.
    R["equal_closes"] = {}
    for n in ("v4 app + stop check", "v4 matcher + stop check", "v4 fixed range + stop check", "Matching, no model", "Four checks, fixed range", "Exposure alone", "Proposed v5"):
        s = main_[n]; k = B.score(s, te); w = min(PLAIN + FAM["Plain watch, history hold"], key=lambda x: (abs(B.score(x, te)["closed"] - k["closed"]), "#" in x, x)); z = B.score(w, te); R["equal_closes"][n] = dict(setting=s, watch=w, closed=[k["closed"], z["closed"]], quiet=[k["quiet"], z["quiet"]], repeat=[k["repeat"], z["repeat"]], diff=paired(B, s, w, te, unit, 1000))
    R["already_stopped_before_close"] = {n: int(sum(B.S.next_stop(u, a) < c for u, a, c in zip(unit[te], B.E.clear.to_numpy()[te], B.closes(s)[te]) if c)) for n, s in {"v4 app, as published": "learned|nocheck", "v4 matcher, as published": "match1_0.1|nocheck", "1-day watch without the check": "W1|nocheck", "5-day watch without the check": "W5|nocheck"}.items()}
    R["watch_without_check"] = {k: B.score(k + "|nocheck", te) for k in ("W1", "W5")}
    R["matcher_with_loss_check"] = {n: B.score(n, te) for n in ("match1_0.1", "match1_0.1|loss", pick["Matching, no model"] + "|loss")}
    # Concentration
    keys = ["Plain watch", "Exposure alone", "Matching, no model", "Four checks, fixed range", "Proposed v5"]; U = [5, 6]; loo = {}
    for lab, drop in {"without inverter 6": [5], "without inverter 7": [6], "without both": U}.items(): t_ = te[~np.isin(unit[te], drop)]; loo[lab] = {k: {q: B.score(pick[k], t_)[q] for q in ("n", "closed", "quiet", "repeat", "repeat_share")} for k in keys} | {"v5 minus plain watch": paired(B, v5, ref, t_, unit, 1000)}
    R["high_volume_removed"] = loo
    g = [paired(B, v5, ref, te[unit[te] != u], unit, 1) for u in np.unique(unit[te])]; R["leave_one_inverter_out_v5_minus_plain"] = {k: [min(x[k]["diff"] for x in g), max(x[k]["diff"] for x in g)] for k in ("quiet", "repeat")}
    R["by_inverter"] = {str(u + 1): dict(episodes=int((unit[te] == u).sum()), **{k: [B.score(pick[k], te[unit[te] == u])[q] for q in ("closed", "quiet", "repeat")] for k in ("Plain watch", "Proposed v5")}) for u in np.unique(unit[te])}
    half = pd.to_datetime(S.t0 + 300 * B.E.clear, unit="s"); lab = half.dt.year.astype(str) + np.where(half.dt.month <= 6, " H1", " H2"); R["by_period"] = {h: {k: {q: B.score(pick[k], te[lab.to_numpy()[te] == h])[q] for q in ("n", "closed", "quiet", "repeat")} for k in ("Plain watch", "Proposed v5")} for h in sorted(set(lab.to_numpy()[te]))}
    R["tickets"] = {n: tickets(B, s, te) for n, s in {"Close at clearing": "W0", "v4 app + stop check": "learned", **{k: pick[k] for k in keys}}.items()}
    R["cover"] = dict(note="Strong-light readings since clearing, to day 7, for every episode", median_share_read=float(np.nanmedian([r["cover"]["share"] if r["cover"]["share"] is not None else np.nan for r in B.d["decisions"]])), under_80_percent=int(sum((r["cover"]["share"] or 0) < .8 for r in B.d["decisions"])), no_strong_light=int(sum(r["cover"]["strong"] == 0 for r in B.d["decisions"])))
    (OUT / "scores.json").write_text(json.dumps(R, indent=1)); show(R)


def shuffle(B, base, name, te, N=300):
    """Give each case another case's exposure delay (or 'never reached'). Same stop check. If choosing conditions matters, the real pairing wins."""
    E, S = B.E, B.S; st = (E.clear + 288 * 0).to_numpy() if base == "E" else B.closes(base); c = B.closes(name); k = np.array([i for i in te if st[i]])
    held = B.code[k, B.m[name]] == "stopped"; dl = np.where(c[k] > 0, c[k] - st[k], np.where(held, -2, -1)); pool = np.flatnonzero(dl != -2)   # cases stopped before reaching exposure have no known delay
    out = []
    for _ in range(N):
        d = dl[rng.choice(pool, len(k))]; q = r = 0
        for i, x in zip(k, d):
            if x < 0: continue
            t = st[i] + x; u = E.unit.iat[i]
            if t > E.clear.iat[i] + H or S.next_stop(u, E.clear.iat[i]) < t: continue
            L = S.label(u, t)[0]; q += L == "quiet"; r += L == "repeat"
        out.append((q, r, 100 * r / max(q + r, 1)))
    o = np.array(out); s = B.score(name, te); return dict(real=[s["quiet"], s["repeat"], round(100 * s["repeat_share"], 1)], shuffled_mean=o.mean(0).round(1).tolist(), share_ci95=np.quantile(o[:, 2], [.025, .975]).round(1).tolist())


def show(R):
    print(json.dumps(R["reconcile"])); print(json.dumps(R["changes_from_v4"])); f = R["folds"]
    for k in f: print(k, f[k]["choose_on"], f[k]["scored"], "budget", round(f[k]["budget_repeats_per_100"], 1)); [print("   %-34s %-22s q %3d r %3d u %d d %s" % (n, f[k]["picked"][n], s["quiet"], s["repeat"], s["unknown"], s["delay_days"] and s["delay_days"]["median"])) for n, s in f[k]["scores"].items()]
    print("MAIN"); [print("%-34s %-22s closed %3d quiet %3d repeat %3d unk %d share %.2f d14 %d delay %s" % (n, s["setting"], s["closed"], s["quiet"], s["repeat"], s["unknown"], s["repeat_share"], s["repeat_by_day_14"], s["delay_days"])) for n, s in R["main"].items()]
    for n, p in R["paired"].items(): print(n, p["a"], p["b"], {k: (round(v["diff"], 1), v["ci95"]) for k, v in p["by_inverter"].items()}, "| 90d", {k: v["ci95"] for k, v in p["by_90_days"].items()})
    print("Q1 passed", R["question_1_passed"]); print("UNSEEN", {n: (v["quiet"], v["repeat"], v["settings"]) for n, v in R["unseen_inverters"].items()})


if __name__ == "__main__":
    main()
