"""Detection checks that need Python: no look-ahead in any feature or rule, no banned channel, thresholds from training only, and a refit that lands on the saved weights."""
import inspect, json, pathlib, sys, unittest, warnings
import joblib, numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / "science/v6"), str(ROOT / "science")]; warnings.filterwarnings("ignore")
import detect_decide as DD, detect_features as F, detect_model as M, detect_rules as R      # noqa: E402
from common import MODELS                                                                       # noqa: E402
RNG = np.random.default_rng(1)


def scramble(f, n, cols):
    g = f.copy(); g.iloc[n:, [g.columns.get_loc(c) for c in cols]] = RNG.random((len(g) - n, len(cols))); return g


class Causal(unittest.TestCase):
    def test_future_values_change_nothing_before_them(self):
        f = F.ca(18).iloc[:120_000]; n = 90_000; g = scramble(f, n, ["y", "ref", "spread", "light", "v"]); T = f.index[n]
        for kw in ({}, dict(bias=True), dict(stops=True)): a, b = F.neighbour(f, **kw), F.neighbour(g, **kw); pd.testing.assert_frame_equal(a[a.index < T], b[b.index < T], atol=1e-9)
        A, B = R.rule_scores(f), R.rule_scores(g); s = T.timestamp()
        for m in A: np.testing.assert_allclose(A[m][1][A[m][0] < s], B[m][1][B[m][0] < s], atol=1e-9, err_msg=m)

    def test_electrical_future(self):
        f = R.utfpr(1); n = 100_000; g = scramble(f, n, ["v", "i", "v_ref", "i_ref", "light"]); pd.testing.assert_frame_equal(F.electrical(f).iloc[:n], F.electrical(g).iloc[:n], atol=1e-9)

    def test_a_long_loss_never_teaches_the_bias(self):
        t = np.arange(0, 60 * 86400, 300.); r = np.where(t < 20 * 86400, 1.01, .83); b, _, _ = F.past_bias(t, r, np.ones(len(t), bool)); self.assertAlmostEqual(b[-1], 1.01)

    def test_latch_and_rearm(self):
        t = np.arange(10.) * 3600 * 6; self.assertEqual(list(R.latch(t, np.ones(10, bool))), [0, 4, 8]); hot = np.array([1, 1, 0, 0, 1, 0, 0, 0, 0, 1], bool); self.assertEqual(list(R.rearm(np.arange(10) * 60., hot, np.ones(10, bool), step=60)), [0, 9])      # one-minute readings, so say so


class NoLeak(unittest.TestCase):
    def test_inputs(self):
        self.assertFalse(set(F.CLASSIFIER + F.MODEL_B + M.UF) & {"el", "az", "t", "unit", "day", "device", "episode", "label", "bias", "t_mod"})
        src = inspect.getsource(F) + inspect.getsource(DD.detect) + inspect.getsource(DD._neighbour) + inspect.getsource(DD._electrical)
        for bad in ("idc", "f_nv", "ca_day_status", "episodes.json"): self.assertNotIn(bad, src)

    def test_shifting_the_calendar_changes_nothing(self):      # date and position in the file carry no signal
        f = F.ca(9).iloc[100_000:130_000]; g = f.copy(); g.index = g.index + pd.Timedelta("100D"); a, b = F.neighbour(f)[F.CLASSIFIER], F.neighbour(g)[F.CLASSIFIER]; np.testing.assert_allclose(a, b, atol=1e-9)

    def test_common_outage_and_missing(self):
        f = F.ca(3).iloc[100_000:103_000].copy(); f["y"] = f["ref"] = 0.; self.assertEqual(len(F.neighbour(f)), 0); f["y"] = np.nan; self.assertEqual(len(F.neighbour(f)), 0)

    def test_reference_fault_is_not_blamed_on_string_2(self):
        d = pd.read_parquet(R.D / "alarms_utfpr.parquet"); d = d[(d.method == "power") & (d.unit == 1)]
        for s in (989370, 1157236, 1243508, 1246513): self.assertFalse(((d.t >= s) & (d.t < s + 600)).any())


class Frozen(unittest.TestCase):
    def test_thresholds_use_training_only(self):               # rewriting everything after the cut, and the held-out fold, moves no threshold
        h, ep = R.labels(); K = "median36"; S = {u: R.rule_scores(F.ca(u))[K] for u in (1, 5, 9, 13)}; tr = [1, 5, 9]; a = R.threshold(S, tr, h, ep, .02); X = {u: (t, np.where(t >= R.CUT, 9., s)) for u, (t, s) in S.items()}; X[13] = (S[13][0], np.full(len(S[13][0]), 9.)); self.assertEqual(a, R.threshold(X, tr, h, ep, .02))

    def test_refit_reproduces_the_saved_spec_and_weights(self):
        saved = json.loads(DD.SPEC.read_text()); self.assertEqual(json.loads(json.dumps(DD.fit_spec(), default=lambda x: x.item())), saved)
        d = M.training_rows({u: F.neighbour(F.ca(u)) for u in range(24)}); m = joblib.load(MODELS / "detect_ca.joblib"); self.assertLess(d.t.max(), R.CUT); np.testing.assert_allclose(M.fit("logistic", d, F.CLASSIFIER)[-1].coef_, m["models"]["logistic"][-1].coef_, atol=1e-8)

    def test_app_function_raises_the_evaluators_alarms(self):
        sp = json.loads(DD.SPEC.read_text()); d = pd.read_parquet(R.D / "alarms_ca_2107.parquet"); d = d[(d.method == "shipped") & (d.operating_point == "fa0.01") & (d.unit == 9)]; got = [a["t"] for a in DD.detect(DD.as_series(F.ca(9), 300, digits=12), sp)["alarms"]]; self.assertEqual(got, d.t.tolist())
        u = pd.read_parquet(R.D / "alarms_utfpr.parquet"); u = u[(u.method == "power") & (u.operating_point == "native") & (u.unit == 1)]; self.assertEqual([a["t"] for a in DD.detect(DD.as_series(R.utfpr(1), 10, digits=12), sp)["alarms"]], u.t.tolist())


if __name__ == "__main__": unittest.main()
