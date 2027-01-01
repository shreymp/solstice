"""Model C candidates against the simple rules. California: is a string loss present now (labels from DC current, never an input)?
UTFPR: which electrical fault, leave one day out. Adds the fitted methods to the alarm files that detect_rules.py wrote first.

Fold k is scored by a model and a threshold that saw only the other three folds, before June 2021. Thresholds use inner out-of-fold scores."""
import itertools, sys, warnings
import joblib, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from common import MODELS, OUT, SEED, json, save
from detect_features import CLASSIFIER, DAY, MODEL_B, STRONG, ca, neighbour
from detect_rules import CUT, D, FOLDS, fit_counts, labels, latch, local_day, matched, mechanism, quiet_max, show_utfpr, utfpr_alarms, utfpr_all, utfpr_score, utfpr_truth
warnings.filterwarnings("ignore")
KINDS = dict(logistic=lambda: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=.1, max_iter=2000)),
             boosted=lambda: HistGradientBoostingClassifier(max_iter=80, learning_rate=.08, max_leaf_nodes=8, min_samples_leaf=300, l2_regularization=5., early_stopping=False, random_state=SEED))


def training_rows(X):
    """Half-hourly rows of the fit period. Healthy days within 7 days of a loss on the same inverter are purged; days of unknown state never train."""
    healthy, ep = labels(); rows = []
    for u, x in X.items():
        g = x.iloc[::6]; g = g[g.t < CUT].copy(); d = local_day(g.t); loss = np.zeros(len(g), bool); near = loss.copy(); g["episode"] = ""
        for e in ep[(ep.unit == u) & ((ep.split == "fit") | (ep.split == "purged"))].itertuples():
            t1 = pd.Timestamp(e.end).timestamp(); k = ((g.t >= e.t0) & (g.t < t1)).to_numpy(); loss |= k; near |= ((g.t >= e.t0 - 7 * DAY) & (g.t < t1 + 7 * DAY)).to_numpy(); g.loc[k, "episode"] = e.id
        ok = np.isin(d, healthy[u]) & ~near; g["label"], g["unit"], g["day"] = np.where(loss, 1, 0), u, d; rows.append(g[loss | ok])
    d = pd.concat(rows); w = np.where(d.label == 1, 1 / d.groupby("episode").label.transform("size"), 1 / d.groupby(["unit", "day"]).label.transform("size"))   # an episode counts once, a healthy day counts once
    for c in (0, 1): w[d.label == c] /= w[d.label == c].sum()
    d["w"] = w * len(d); return d


def fit(kind, d, cols):
    m = KINDS[kind](); X = d[cols].to_numpy("float64"); return m.fit(X, d.label, **({"logisticregression__sample_weight": d.w} if kind == "logistic" else {"sample_weight": d.w}))


def logit(m, X):
    p = m.predict_proba(X.to_numpy("float64"))[:, 1]; return np.log(np.clip(p, 1e-12, 1) / np.clip(1 - p, 1e-12, 1))


def california():
    healthy, ep = labels(); X = {u: neighbour(ca(u)) for u in range(24)}; d = training_rows(X); print("training rows", len(d), "loss rows", int(d.label.sum()), "episodes", d[d.label == 1].episode.nunique(), "inverters with a loss", d[d.label == 1].unit.nunique())
    rows, R = [], {}
    for name, kind, cols in (("logistic", "logistic", CLASSIFIER), ("boosted", "boosted", CLASSIFIER), ("boosted_model_b", "boosted", CLASSIFIER + MODEL_B)):
        S = {None: {}, **{k: {} for k in FOLDS}}    # S[None]: fold k scored by the model that never saw fold k. S[k]: inner scores used only to set fold k's threshold
        for k in FOLDS:
            m = fit(kind, d[d.unit % 4 != k], cols)
            for u in range(k, 24, 4): S[None][u] = (X[u].t.to_numpy(), logit(m, X[u][cols]))
        for a, b in itertools.combinations(FOLDS, 2):
            m = fit(kind, d[~(d.unit % 4).isin([a, b])], cols)
            for k, j in ((a, b), (b, a)):
                for u in range(j, 24, 4): S[k][u] = (X[u].t.to_numpy(), logit(m, X[u][cols]))
        R[name] = matched(lambda k, u, S=S: S[k][u], healthy, ep, name, rows); print(name, {p: (round(v["rate"], 4), v["detected"], v["episodes"], round(v["median_delay_h"], 1), round(v["mean_capped_h"], 1)) for p, v in R[name].items()}, flush=True)
    final = {k: fit(k, d, CLASSIFIER) for k in KINDS}; MODELS.mkdir(exist_ok=True); joblib.dump(dict(models=final, features=CLASSIFIER, rows=len(d)), MODELS / "detect_ca.joblib")
    R["logistic_weights"] = dict(zip(CLASSIFIER, final["logistic"][-1].coef_[0]))
    f = D / "alarms_ca_2107.parquet"; old = pd.read_parquet(f); pd.concat([old[~old.method.isin(R)], *rows], ignore_index=True).to_parquet(f); R["paired"] = paired(healthy, ep); save(D / "models_ca_fit.json", R); return R


def paired(healthy, ep, a="boosted", b="rule", n=4000):
    """Fit-period out-of-fold difference a - b, inverters resampled whole."""
    d = pd.read_parquet(D / "alarms_ca_2107.parquet"); out = {}; rng = np.random.default_rng(SEED)
    for p in ("fa0.01", "fa0.05"):
        r = {m: [fit_counts(np.sort(d.t[(d.method == m) & (d.operating_point == p) & (d.unit == u)].to_numpy()), u, healthy, ep) for u in range(24)] for m in (a, b)}
        def stat(ix):
            f = lambda m: (sum(r[m][i][0] for i in ix) / sum(r[m][i][1] for i in ix), np.array([x for i in ix for x in r[m][i][2]]))
            (fa, da), (fb, db) = f(a), f(b); return [np.isfinite(da).mean() - np.isfinite(db).mean(), np.minimum(da, 168).mean() - np.minimum(db, 168).mean(), fa - fb] if len(da) else [np.nan] * 3
        B = np.array([stat(rng.integers(0, 24, 24)) for _ in range(n)]); q = np.nanquantile(B, [.025, .975], axis=0)
        out[p] = {k: [v, *q[:, i]] for i, (k, v) in enumerate(zip(("detected_share", "mean_capped_delay_h", "false_alarm_rate"), stat(range(24))))}
    return dict(a=a, b=b, difference=out)


UF = ["dv", "di", "dp", "light"]
def utfpr():
    A = utfpr_all(); lab, near = utfpr_truth(); ep = [e for e in json.loads((OUT / "data/episodes.json").read_text())["episodes"] if e["source"] == "utfpr"]; rows = []
    for u, a in A.items():
        x = a["x"].assign(light=a["light"], unit=u, day=a["day"], label="", w=0.); ok = np.isfinite(x.dv.to_numpy()); x.loc[ok & a["healthy"], "label"] = "healthy"
        for e in ep:
            if e["unit"] == u: x.loc[ok & ~near & (a["t"] >= e["start"]) & (a["t"] < e["end"]), "label"] = e["type"]
        rows.append(x)
    d = pd.concat(rows); d = d[d.label != ""]; d["w"] = 1 / d.groupby("label").label.transform("size"); d["w"] *= len(d) / 4; res, out = {}, []
    for kind in KINDS:
        P = {u: np.full(len(a["t"]), np.nan) for u, a in A.items()}; M = {u: np.full(len(a["t"]), "unknown", object) for u, a in A.items()}; th = {}
        for day in np.unique(d.day):
            tr = d[d.day != day]; m = KINDS[kind](); m.fit(tr[UF].to_numpy(), tr.label, **({"logisticregression__sample_weight": tr.w} if kind == "logistic" else {"sample_weight": tr.w})); h = list(m.classes_).index("healthy")
            th[day] = float(np.log(1 / m.predict_proba(tr[tr.label == "healthy"][UF].to_numpy())[:, h] - 1 + 1e-12).max())   # no false alarm on the training days
            for u, a in A.items():
                k = (a["day"] == day) & np.isfinite(a["x"].dv.to_numpy())
                if not k.any(): continue
                p = m.predict_proba(np.column_stack([a["x"].loc[k, c] if c != "light" else a["light"][k] for c in UF])); P[u][k] = np.log(1 / np.clip(p[:, h], 1e-12, 1) - 1 + 1e-12); q = p.copy(); q[:, h] = 0; M[u][k] = m.classes_[q.argmax(1)]
        for u, a in A.items(): a["S"][kind] = P[u]
        n = len(out); utfpr_alarms(A, kind, {**dict.fromkeys(np.unique(A[1]["day"]), np.inf), **th}, "fa0", out)
        for g in out[n:]:                           # named by the classifier itself, after the same settling time
            u = int(g.unit.iloc[0]); t = A[u]["t"]; g["hypothesis"] = M[u][np.minimum(np.searchsorted(t, g.t.to_numpy() + 180), len(t) - 1)]
        m = KINDS[kind](); m.fit(d[UF].to_numpy(), d.label, **({"logisticregression__sample_weight": d.w} if kind == "logistic" else {"sample_weight": d.w})); res[kind] = m
    joblib.dump(dict(models=res, features=UF, rows=len(d)), MODELS / "detect_utfpr.joblib"); f = D / "alarms_utfpr.parquet"; old = pd.read_parquet(f)
    al = pd.concat([old[~old.method.isin(KINDS)], *out], ignore_index=True); al.to_parquet(f); R = utfpr_score(al, A); save(D / "models_utfpr.json", R); show_utfpr(R)


if __name__ == "__main__":
    for step in sys.argv[1:] or ("utfpr", "california"): globals()[step]()
