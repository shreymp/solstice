"""v5 step 6: with the same few review slots, does any ordering find more of the closes that will fail? Writes results/v5/queue.json.

Every ordering sees the same cases at the same session. Features use only what was known at the decision. Rankings are priorities, never probabilities.
"""
import json
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from v5_score import Bench, folds, OUT, V4

rng = np.random.default_rng(20261223); SLOTS = (1, 2, 3, 5); GATE = dict(closes=100, repeats=30, inverters=12)
COLS = ["log_episodes_30d", "log_episodes_90d", "log_rate_per_100h", "log_days_since_return", "no_history", "log_stop_hours", "normal_share", "log_exposure_min", "log_others_stopped"]
BASES = {"1-day watch": "W1", "Proposed v5": "fixed0.15+e60#h5", "5-day watch": "W5"}


def features(B, name):
    S = B.S; eps = pd.DataFrame(json.loads((V4 / "episodes_ca_2107.json").read_text())["episodes"]); c = B.closes(name); L = B.labels(name)[0]; ex = {r["id"]: x for r in B.d["decisions"] for x in [r]}; k = B.m["E+e900"]; rows = []
    strong = S.M >= .3; ok = np.isfinite(S.A); normal = strong & ok & (S.A >= .8 * S.M); by = {u: x for u, x in eps.groupby("unit")}
    for i in np.flatnonzero(c > 0):
        e, u, t = B.E.iloc[i], int(B.E.unit.iat[i]), int(c[i]); x = by[u]; p = x[(x.first_stop < e.first_stop) & (x.doc_end <= t)].doc_end.to_numpy(); h = (strong & ok)[max(0, t - 90 * 288):t, u].sum() / 12; a = slice(int(e.clear), t); n30, n90 = (p > t - 30 * 288).sum(), (p > t - 90 * 288).sum(); s = strong[a, u].sum(); lev = ex[e.id]["level"]
        rows.append(dict(i=i, unit=u, t=t, y=L[i] == "repeat", known=L[i] in ("repeat", "quiet"), flag=n30 > 0, n30=n30, rate=100 * n90 / max(h, 1), **dict(zip(COLS, (np.log1p(n30), np.log1p(n90), np.log1p(100 * n90 / max(h, 1)), np.log1p((t - p.max()) / 288 if len(p) else 365), float(not len(p)), np.log1p((e.clear - e.first_stop) / 12), normal[a, u].sum() / s if s else 1., np.log1p(5 * (normal[a, u] & (S.M[a, u] >= lev)).sum()), np.log1p(S.low[int(e.alert)].sum() - 1))))))
    return pd.DataFrame(rows)


def fit(d):
    z = d[COLS].to_numpy(float); mu, sd = z.mean(0), z.std(0) + 1e-9; Z = (z - mu) / sd; y = d.y.to_numpy(); g = d.unit.to_numpy() % 4; best = None
    for C in (.01, .1, 1.):
        ll = []
        for q in range(4):
            a, b = g != q, g == q
            if b.any() and len(set(y[a])) == 2: p = np.clip(LogisticRegression(C=C, max_iter=1000).fit(Z[a], y[a]).predict_proba(Z[b])[:, 1], 1e-6, 1 - 1e-6); ll.append(-(y[b] * np.log(p) + (1 - y[b]) * np.log(1 - p)))
        s = np.concatenate(ll).mean(); best = (s, C) if best is None or s < best[0] else best
    m = LogisticRegression(C=best[1], max_iter=1000).fit(Z, y); return dict(C=best[1], mu=mu, sd=sd, w=m.coef_[0], b=float(m.intercept_[0]), model=m)


def main():
    B = Bench("ca_2107"); E, F = folds(B); dv, te = set(F["C"][0]), set(F["C"][1]); R = dict(version="v5-queue-1", gate=GATE, slots_note="Slot counts are design examples. No operator has been asked.", bases={})
    for lab, name in BASES.items():
        X = features(B, name); X = X[X.known]; tr, t = X[X.i.isin(dv)], X[X.i.isin(te)].copy(); have = dict(closes=len(tr), repeats=int(tr.y.sum()), inverters=int(tr.unit.nunique()), inverters_with_a_repeat=int(tr[tr.y].unit.nunique())); out = dict(setting=name, training=have, cases=len(t), repeats=int(t.y.sum()), gate_met=all(have[k] >= v for k, v in GATE.items()))
        orders = {"Oldest first": 0 * t.t, "30-day flag": t.flag.astype(float), "Episodes in 30 days": t.n30, "Episodes per 100 bright hours": t.rate}
        if out["gate_met"]:
            m = fit(tr); hand = ((t[COLS].to_numpy(float) - m["mu"]) / m["sd"]) @ m["w"] + m["b"]; assert np.allclose(1 / (1 + np.exp(-hand)), m["model"].predict_proba((t[COLS].to_numpy(float) - m["mu"]) / m["sd"])[:, 1])   # the saved numbers rebuild the score
            out["model"] = dict(C=m["C"], coefficients=dict(zip(COLS, np.round(m["w"], 4).tolist())), intercept=m["b"], note="Per standard deviation. Priorities, not probabilities."); s = pd.Series(0., t.index)
            for q in range(4):
                a, b = tr[tr.unit % 4 != q], t.unit % 4 == q; mm = fit(a); s[b] = ((t.loc[b, COLS].to_numpy(float) - mm["mu"]) / mm["sd"]) @ mm["w"] + mm["b"]
            orders["Small learned model, unseen inverters"] = s
        week = ((B.S.t0 + 300 * t.t - 4 * 86400 - 16 * 3600) // (7 * 86400) + 1).to_numpy()   # next Monday 08:00 Pacific standard time
        def flagged(score, k):
            o = pd.DataFrame(dict(w=week, s=-np.asarray(score, float), t=t.t.to_numpy(), id=t.i.to_numpy())).sort_values(["w", "s", "t", "id"]); hit = np.zeros(len(t), bool); hit[o.groupby("w").head(k).index.to_numpy()] = True; return hit
        H = {n: {k: flagged(s, k) for k in SLOTS} for n, s in orders.items()}; y = t.y.to_numpy(); out["sessions_with_cases"] = int(len(set(week))); out["busiest_session"] = int(pd.Series(week).value_counts().max()); out["orders"] = {n: {str(k): dict(reviewed=int(h.sum()), repeats_flagged=int((h & y).sum()), quiet_delayed=int((h & ~y).sum())) for k, h in v.items()} for n, v in H.items()}
        U = t.unit.to_numpy(); G, inv = np.unique(U, return_inverse=True); W = rng.multinomial(len(G), np.ones(len(G)) / len(G), size=2000).astype(float); dif = lambda a, b, k: (lambda d: [int(d.sum()), *np.quantile(np.einsum("ij,j->i", W, np.bincount(inv, weights=d, minlength=len(G))), [.025, .975]).round(1).tolist()])(((H[a][k] & y).astype(float) - (H[b][k] & y)))
        simple = [n for n in H if "model" not in n]; out["best_simple"] = {str(k): max(simple, key=lambda n: (H[n][k] & y).sum()) for k in SLOTS}; out["rate_minus_oldest"] = {str(k): dif("Episodes per 100 bright hours", "Oldest first", k) for k in SLOTS}; out["count_minus_oldest"] = {str(k): dif("Episodes in 30 days", "Oldest first", k) for k in SLOTS}
        if out["gate_met"]: out["model_minus_best_simple"] = {str(k): dif("Small learned model, unseen inverters", out["best_simple"][str(k)], k) for k in SLOTS}; out["keep_model"] = all(v[1] > 0 for v in out["model_minus_best_simple"].values())
        R["bases"][lab] = out; print(lab, json.dumps(out, indent=0))
    (OUT / "queue.json").write_text(json.dumps(R, indent=1))


if __name__ == "__main__": main()
