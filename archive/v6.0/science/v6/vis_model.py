"""Model D: predict V(x) = P(frozen rule fires in this interval | a string is known to be missing, conditions x). California only: nothing else has enough devices.

Tested on inverters it never saw, after June 2021. Fitted on the other three folds before June 2021. Calibration uses only those training inverters.
Severity enters only as `seen`: the median loss while the rule fired on the previous 7 days. The DC level is never a feature.
A model replaces the table only if it beats it with the 95% interval below zero. It is NOT a probability of repair.
"""
import warnings
import joblib, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler
import common as C
from vis_table import NB, add_bins, load, supported

warnings.filterwarnings("ignore", message=".*matmul.*")   # macOS Accelerate raises false ones; the scores below are checked finite
PRIOR = 1 / 6                                  # before any sighting: one string of six, the usual size here, never this case's label
FEATS = ["ref", "light", "spread", "sd30", "rng30", "half", "loss_seen", "never_seen", "margin"]
CELL = ["light_bin", "output_bin", "seen_bin"]


def features(d):
    """Everything known at the interval before the target is read. margin: how far the predicted reading falls below the band, in half widths (v5's 'can this test show it' rule)."""
    half = (d.hi - d.lo) / 2; s = d.seen.fillna(PRIOR); return d.assign(half=half.fillna(1), loss_seen=s, never_seen=d.seen.isna().astype(float), margin=(m := ((d.lo - (1 - s) * d.hi) / half).clip(-20, 20).fillna(-20)), shows=(m > 0).astype(int))


class Table:
    """Counts by cell, backed off from (light, output, severity) to (light, output) to all when a cell is not supported."""
    def __init__(self, cell=CELL): self.cell = cell
    def fit(self, d, y):
        self.levels = [{k: float(g[y].mean()) for k, g in d.groupby(c) if supported(g)} for c in (self.cell, self.cell[:2])]; self.base = float(d[y].mean()); return self
    def covered(self, d): return np.array([k in self.levels[1] for k in zip(d.light_bin, d.output_bin)])
    def predict(self, d):
        a, b = self.levels; return np.array([a.get(k, b.get(k[:2], self.base)) for k in zip(*(d[c] for c in self.cell))])


class Rule:
    """Physical rule: visible when the predicted loss clears the band and neighbours are at 20%. Its two hit rates come from training."""
    q = staticmethod(lambda d: ((d.margin > 0) & (d.ref >= .2)).to_numpy())
    def fit(self, d, y): q = self.q(d); self.p = float(d[y][q].mean()), float(d[y][~q].mean()); return self
    def predict(self, d): return np.where(self.q(d), *self.p)


class Base:
    def fit(self, d, y): self.p = float(d[y].mean()); return self
    def predict(self, d): return np.full(len(d), self.p)


class Learned:
    """Scores from inverters left out of the inner fit train a one-line logistic calibration, so calibration never sees an inverter it was fitted on."""
    def __init__(self, make): self.make = make
    def raw(self, m, d): return np.log((p := m.predict_proba(d[FEATS].to_numpy("float64"))[:, 1].clip(1e-4, 1 - 1e-4)) / (1 - p))
    def fit(self, d, y):
        o = np.full(len(d), np.nan); g = pd.factorize(d.unit)[0] % 3
        for k in range(3): o[g == k] = self.raw(self.make().fit(d[FEATS].to_numpy("float64")[g != k], d[y][g != k]), d[g == k])
        self.cal = LogisticRegression(C=1e6).fit(o[:, None], d[y]); self.m = self.make().fit(d[FEATS].to_numpy("float64"), d[y]); return self
    def predict(self, d): return self.cal.predict_proba(self.raw(self.m, d)[:, None])[:, 1]


MODELS = {"base rate": Base, "physical rule": Rule, "table": Table,
          "logistic": lambda: Learned(lambda: make_pipeline(StandardScaler(), SplineTransformer(n_knots=5, degree=2), LogisticRegression(C=.1, max_iter=2000))),
          "table + rule flag (post hoc)": lambda: Table([*CELL[:2], "shows"]),      # added after the first scores were seen: is the boosted gain just this one physical flag?
          "boosted": lambda: Learned(lambda: HistGradientBoostingClassifier(max_iter=120, max_leaf_nodes=8, min_samples_leaf=400, learning_rate=.06, l2_regularization=5., random_state=C.SEED))}


def folds(d):
    """(train, test) masks: other folds before the cut, this fold after it."""
    for k in range(4): yield k, ((d.unit % 4 != k) & (d.period == "fit")).to_numpy(), ((d.unit % 4 == k) & (d.period == "score")).to_numpy()


def boot(v, unit, w=None):
    """Mean with a 95% interval, inverters resampled whole. Rows of v are intervals."""
    t = pd.DataFrame(dict(v=v, n=1.)).groupby(np.asarray(unit)).sum().to_numpy(); z = t[np.random.default_rng(C.SEED).integers(0, len(t), (NB, len(t)))].sum(1); return [float(np.mean(v)), *np.quantile(z[:, 0] / z[:, 1], [.025, .975]).tolist()]


def evaluate(d, y, only=None):
    """only: score just these rows. Fitting is unchanged."""
    p, cov, fold = {m: np.full(len(d), np.nan) for m in MODELS}, np.zeros(len(d), bool), np.full(len(d), -1)
    for k, tr, te in folds(d):
        assert not set(d.unit[tr]) & set(d.unit[te]) and d.t[tr].max() < d.t[te].min(); fold[te] = k
        for m, make in MODELS.items():
            f = make().fit(d[tr], y); p[m][te] = f.predict(d[te])
            if m == "table": cov[te] = f.covered(d[te])
    k = (fold >= 0) & (True if only is None else only); assert all(np.isfinite(v[k]).all() for v in p.values()); t, u = d[y].to_numpy(float)[k], d.unit.to_numpy()[k]; R = dict(rows=int(k.sum()), devices=int(len(set(u))), outages=int(d.outage[k].nunique()), days=int(d.day[k].nunique()), fired=int(t.sum()), covered_by_table=float(cov[k].mean()), models={}); P = {m: v[k].clip(1e-4, 1 - 1e-4) for m, v in p.items()}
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
    d = load()[0]; d = d[(d.source == "ca_2107") & d.period.isin(["fit", "score"]) & ~d.missing & (d.light_bin >= 0)].reset_index(drop=True); d = features(d); out = {}
    for y in [c for c in ("evidence", "conventional", "model_c") if c in d]:
        e = d[d.level == "5/6"].reset_index(drop=True); out[y] = dict(all_levels=evaluate(d, y), one_string=evaluate(e, y))
        if y == "model_c": k = d.ref.between(.10, .80).to_numpy(); out[y]["inside_its_own_limits_post_hoc"] = evaluate(d, y, k)      # agent 2's rule is off outside 0.10 to 0.80, limits that fall inside our output bins
        for part, r in out[y].items():
            print(y, part, {k: r[k] for k in ("rows", "devices", "outages", "days", "fired", "covered_by_table", "weakest_inverter")})
            for m, x in r["models"]["supported cells"].items(): print("   %-14s brier %s  minus table %s  logloss %.3f  ece %.3f slope %s" % (m, np.round(x["brier"], 4), np.round(x["brier_minus_table"], 4), x["log_loss"][0], x["calibration_error"], round(x.get("calibration_slope", np.nan), 2)))
        wins = [m for m, x in out[y]["all_levels"]["models"]["all"].items() if x["brier_minus_table"][2] < 0]; out[y]["beats_table"] = wins; print("  beats the table:", wins or "nothing")
    fit = d[d.period == "fit"]; f = MODELS["boosted"]().fit(fit, "evidence"); C.MODELS.mkdir(parents=True, exist_ok=True); joblib.dump(dict(features=FEATS, trees=f.m, calibration=f.cal, prior=PRIOR, target="evidence", fitted_on="all inverters, before 2021-06-01"), C.MODELS / "vis_model_d.joblib"); C.save(C.OUT / "visibility/model_d.json", out)


if __name__ == "__main__": main()
