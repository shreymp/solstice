"""Model D: predict V(x) = P(an alarm's threshold is active at this reading | a string is known to be missing, conditions x). California only: nothing else has enough devices.

Tested on inverters it never saw, after June 2021. Fitted on the other three folds before June 2021. Calibration uses only those training inverters.
Main targets: the ordinary alarm and the v6 alarm, with no input from any trained model. Fold k learns and is tested on the v6 rule that fold k chose.
The v5 rule stays as an exploratory target: it needs Model B, whose band was widened on later California days.
Severity enters only as `seen`: the median loss while the ordinary alarm was on in the previous 7 days. The DC level is never a feature.
A model replaces the table only if it beats it with the 95% interval below zero. It is NOT a probability of repair.
"""
import warnings
import joblib, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler
import common as C
from vis_table import LIMITS, NB, add_bins, load, supported

warnings.filterwarnings("ignore", message=".*matmul.*")   # macOS Accelerate raises false ones; the scores below are checked finite
PRIOR = 1 / 6                                  # before any sighting: one string of six, the usual size here, never this case's label
FEATS = ["ref", "light", "spread", "sd30", "rng30", "loss_seen", "never_seen"]
FEATS_B = [*FEATS, "half", "margin"]           # exploratory v5 rule only: both extra numbers come from Model B's band
CELL = ["light_bin", "output_bin", "seen_bin"]
CLEAN, EXPLORATORY = ("conventional", "model_c"), ("evidence",)
at = lambda y, k: f"v6_rule{k}" if y == "model_c" else y      # the column fold k learns and is tested on


def features(d, y="conventional"):
    """Everything known at the reading before the target is read. shows: the physical guess, a loss of 10% or more inside the alarm's limits.
    For the v5 rule only, margin: how far the predicted reading falls below Model B's band, in half widths."""
    s = (d.seen_b if y == "evidence" else d.seen).fillna(PRIOR); lo, hi = LIMITS[y]; ok = (d.ref >= lo) & (d.ref <= (hi or np.inf)); d = d.assign(loss_seen=s, never_seen=(d.seen_b if y == "evidence" else d.seen).isna().astype(float), shows=(ok & (s >= .10)).astype(int))
    if y != "evidence": return d
    half = (d.hi - d.lo) / 2; m = ((d.lo - (1 - s) * d.hi) / half).clip(-20, 20).fillna(-20); return add_bins(d.assign(seen=d.seen_b)).assign(half=half.fillna(1), margin=m, shows=(ok & (m > 0)).astype(int))


class Table:
    """Counts by cell, backed off from (light, output, severity) to (light, output) to all when a cell is not supported."""
    def __init__(self, cell=CELL): self.cell = cell
    def fit(self, d, y):
        self.levels = [{k: float(g[y].mean()) for k, g in d.groupby(c) if supported(g)} for c in (self.cell, self.cell[:2])]; self.base = float(d[y].mean()); return self
    def covered(self, d): return np.array([k in self.levels[1] for k in zip(d.light_bin, d.output_bin)])
    def predict(self, d):
        a, b = self.levels; return np.array([a.get(k, b.get(k[:2], self.base)) for k in zip(*(d[c] for c in self.cell))])


class Rule:
    """Physical rule: visible when `shows` says so. Its two hit rates come from training."""
    q = staticmethod(lambda d: (d.shows > 0).to_numpy())
    def fit(self, d, y): q = self.q(d); self.p = float(d[y][q].mean()), float(d[y][~q].mean()); return self
    def predict(self, d): return np.where(self.q(d), *self.p)


class Base:
    def fit(self, d, y): self.p = float(d[y].mean()); return self
    def predict(self, d): return np.full(len(d), self.p)


class Learned:
    """Scores from inverters left out of the inner fit train a one-line logistic calibration, so calibration never sees an inverter it was fitted on."""
    def __init__(self, make, feats=FEATS): self.make, self.feats = make, feats
    def raw(self, m, d): return np.log((p := m.predict_proba(d[self.feats].to_numpy("float64"))[:, 1].clip(1e-4, 1 - 1e-4)) / (1 - p))
    def fit(self, d, y):
        o = np.full(len(d), np.nan); g = pd.factorize(d.unit)[0] % 3
        for k in range(3): o[g == k] = self.raw(self.make().fit(d[self.feats].to_numpy("float64")[g != k], d[y][g != k]), d[g == k])
        self.cal = LogisticRegression(C=1e6).fit(o[:, None], d[y]); self.m = self.make().fit(d[self.feats].to_numpy("float64"), d[y]); return self
    def predict(self, d): return self.cal.predict_proba(self.raw(self.m, d)[:, None])[:, 1]


def boosted(feats=FEATS): return Learned(lambda: HistGradientBoostingClassifier(max_iter=120, max_leaf_nodes=8, min_samples_leaf=400, learning_rate=.06, l2_regularization=5., random_state=C.SEED), feats)


def models(feats=FEATS):
    return {"base rate": Base, "physical rule": Rule, "table": Table, "logistic": lambda: Learned(lambda: make_pipeline(StandardScaler(), SplineTransformer(n_knots=5, degree=2), LogisticRegression(C=.1, max_iter=2000)), feats),
            "table + rule flag (post hoc)": lambda: Table([*CELL[:2], "shows"]),      # added after the first scores were seen: is the boosted gain just this one physical flag?
            "boosted": lambda: boosted(feats)}


def folds(d):
    """(train, test) masks: other folds before the cut, this fold after it."""
    for k in range(4): yield k, ((d.unit % 4 != k) & (d.period == "fit")).to_numpy(), ((d.unit % 4 == k) & (d.period == "score")).to_numpy()


def boot(v, unit, w=None):
    """Mean with a 95% interval, inverters resampled whole. Rows of v are intervals."""
    t = pd.DataFrame(dict(v=v, n=1.)).groupby(np.asarray(unit)).sum().to_numpy(); z = t[np.random.default_rng(C.SEED).integers(0, len(t), (NB, len(t)))].sum(1); return [float(np.mean(v)), *np.quantile(z[:, 0] / z[:, 1], [.025, .975]).tolist()]


def evaluate(d, y, keep=None):
    """keep: a dict that receives each row's fold, support and predictions."""
    d = d.assign(target=False); MODELS = models(FEATS_B if y in EXPLORATORY else FEATS); p, cov, fold = {m: np.full(len(d), np.nan) for m in MODELS}, np.zeros(len(d), bool), np.full(len(d), -1)
    for k, tr, te in folds(d):
        assert not set(d.unit[tr]) & set(d.unit[te]) and d.t[tr].max() < d.t[te].min(); fold[te] = k; d.loc[te, "target"] = d[at(y, k)][te]
        for m, make in MODELS.items():
            f = make().fit(d[tr], at(y, k)); p[m][te] = f.predict(d[te])
            if m == "table": cov[te] = f.covered(d[te])
    if keep is not None: keep.update(fold=fold, supported=cov, **p)
    k = fold >= 0; assert all(np.isfinite(v[k]).all() for v in p.values()); t, u = d.target.to_numpy(float)[k], d.unit.to_numpy()[k]; R = dict(rows=int(k.sum()), devices=int(len(set(u))), outages=int(d.outage[k].nunique()), days=int(d.day[k].nunique()), fired=int(t.sum()), covered_by_table=float(cov[k].mean()), models={}); P = {m: v[k].clip(1e-4, 1 - 1e-4) for m, v in p.items()}
    for region, s in (("all", np.ones(len(t), bool)), ("supported cells", cov[k])):
        R["models"][region] = {}
        for m, q in P.items():
            a, b, z = t[s], q[s], np.log(q[s] / (1 - q[s])); br = (b - a) ** 2; ll = -(a * np.log(b) + (1 - a) * np.log(1 - b)); e = np.digitize(b, np.arange(.1, 1, .1)); r = dict(brier=boot(br, u[s]), log_loss=boot(ll, u[s]), brier_minus_table=boot(br - (P["table"][s] - a) ** 2, u[s]), mean_predicted=float(b.mean()), observed=float(a.mean()),
                     reliability=[dict(bin=int(j), n=int((e == j).sum()), predicted=float(b[e == j].mean()), observed=float(a[e == j].mean())) for j in np.unique(e)]); r["calibration_error"] = float(sum(x["n"] * abs(x["predicted"] - x["observed"]) for x in r["reliability"]) / len(a))
            if len(np.unique(b)) > 1:
                c = LogisticRegression(C=1e6).fit(z[:, None], a); r["calibration_slope"], r["calibration_intercept"] = float(c.coef_[0, 0]), float(c.intercept_[0])
            R["models"][region][m] = r
    dev = pd.DataFrame(dict(u=u, t=t, **{m: (q - t) ** 2 for m, q in P.items()})).groupby("u").mean(); R["by_inverter_brier"] = {str(i + 1): r.round(4).to_dict() for i, r in dev.iterrows()}; R["weakest_inverter"] = str(int(dev["table"].idxmax()) + 1); return R


def main():
    d = load()[0]; d = d[(d.source == "ca_2107") & d.period.isin(["fit", "score"]) & ~d.missing & (d.light_bin >= 0)].reset_index(drop=True); out, P = {}, {}
    for y in (*CLEAN, *EXPLORATORY):
        f = features(d, y); out[y] = dict(exploratory=y in EXPLORATORY, inputs=FEATS_B if y in EXPLORATORY else FEATS, all_levels=evaluate(f, y, keep=(keep := {})), one_string=evaluate(f[f.level == "5/6"].reset_index(drop=True), y))
        if y in CLEAN: P[y] = keep
        if y == "model_c":                     # what is left to predict once the alarm accepts a reading?
            q = d[(d.period == "score") & d.v6_judged]; out[y]["readings_it_judges"] = dict(rows=len(q), on=int(q.model_c.sum()), quiet=int((~q.model_c).sum()), note="The alarm looks back over 36 or 72 usable readings. A day into a loss it is on at nearly every reading it judges, so this target is mostly WHETHER it judges: neighbours at 10 to 80%, in agreement, inverter running. A good score here is the alarm's own switch learned again, not foresight."); print(out[y]["readings_it_judges"])
        for part in ("all_levels", "one_string"):
            r = out[y][part]
            print(y, part, {k: r[k] for k in ("rows", "devices", "outages", "days", "fired", "covered_by_table", "weakest_inverter")})
            for m, x in r["models"]["all"].items(): print("   %-14s brier %s  minus table %s  logloss %.3f  ece %.3f slope %s" % (m, np.round(x["brier"], 4), np.round(x["brier_minus_table"], 4), x["log_loss"][0], x["calibration_error"], round(x.get("calibration_slope", np.nan), 2)))
        wins = [m for m, x in out[y]["all_levels"]["models"]["all"].items() if x["brier_minus_table"][2] < 0]; out[y]["beats_table"] = wins; print("  beats the table:", wins or "nothing")
    k = P["conventional"]["fold"] >= 0; pd.DataFrame(dict(t=d.t, unit=d.unit, level=d.level, fold=P["conventional"]["fold"], **{f"{y}_{c}": v for y in CLEAN for c, v in dict(on=d[y], supported=P[y]["supported"], table=P[y]["table"], boosted=P[y]["boosted"]).items()}))[k].to_parquet(C.OUT / "visibility/model_d_predictions.parquet")
    fit = features(d[d.period == "fit"]); f = {y: boosted().fit(fit, y) for y in ("conventional", "v6_shipped")}; C.MODELS.mkdir(parents=True, exist_ok=True)
    joblib.dump(dict(features=FEATS, prior=PRIOR, targets={y: dict(trees=m.m, calibration=m.cal) for y, m in f.items()}, fitted_on="all inverters, before 2021-06-01", note="Target: this alarm's threshold is active at a reading while a string is missing. v6_shipped: 72 readings, 9.7905%. No input from Model A or Model B. No decision uses it."), C.MODELS / "vis_model_d.joblib"); C.save(C.OUT / "visibility/model_d.json", out)


if __name__ == "__main__": main()
