"""Python checks for v5 labels, history, settings, incidents and queue features. Run: .venv/bin/python -m unittest tests/test_v5.py"""
import json, pathlib, sys, unittest
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "science"))
import v5_queue as Q
from v5_audit import peer_mid, run_ends
from v5_incidents import groups, together
from v5_score import H, Bench, Site, earlier, folds
HAVE = (ROOT / "data/work/v4/ca_2107_grid.f32").exists() and (ROOT / "results/v5/decisions_ca_2107.json").exists()


def fake(n=9000):
    S = Site.__new__(Site); S.n, S.U = n, 1; S.at = [np.array([5000])]; z = np.arange(n + 1)[:, None].astype(float); S.cs, S.cr = z, z.copy(); return S


class Small(unittest.TestCase):
    def test_a_stop_run_is_confirmed_once_at_its_third_reading(self): self.assertEqual(np.flatnonzero(run_ends(np.array([1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1], bool), 3)).tolist(), [2, 10])
    def test_week_boundaries(self):
        S = fake(); self.assertEqual(S.label(0, 5000)[0], "repeat"); self.assertEqual(S.label(0, 5001)[0], "quiet"); self.assertEqual(S.label(0, 5000 - H + 1)[0], "repeat"); self.assertEqual(S.label(0, 5000 - H)[0], "quiet")
    def test_no_follow_up_is_unknown_never_quiet(self):
        S = fake(); self.assertEqual(S.label(0, S.n - 100)[0], "unknown"); S.cr[:] = 0; self.assertEqual(S.label(0, 5001)[0], "unknown"); S = fake(); S.cs[:] = 0; self.assertEqual(S.label(0, 5001)[0], "unknown")
    def test_the_target_is_not_its_own_yardstick(self):
        A = np.tile(np.linspace(.4, .6, 10), (6, 1)); a = peer_mid(A, 4); A[:, 4] = 9; self.assertTrue((peer_mid(A, 4) == a).all())
    def test_incidents_link_by_start_or_overlap(self):
        r = pd.DataFrame([(0, 10, 20), (1, 12, 14), (2, 18, 40), (3, 60, 70), (4, 63, 65), (5, 90, 95)], columns=["unit", "a", "b"]); self.assertEqual(groups(r).incident.tolist(), [0, 0, 0, 1, 1, 2]); n, o = together(np.array([0, 1, 2, 2]), np.array([0, 3, 7, 8])); self.assertEqual(n.tolist(), [1, 1, 0, 0])


@unittest.skipUnless(HAVE, "study data not built")
class Real(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.B = Bench("ca_2107"); cls.E, cls.F = folds(cls.B)
    def test_folds_are_in_time_order_with_a_gap_and_whole_clusters(self):
        for k, (a, b) in self.F.items():
            x, y = self.E.iloc[a], self.E.iloc[b]; self.assertGreater(y.clear.min() - x.clear.max(), 2 * H, k); self.assertFalse(set(x.cluster) & set(y.cluster), k)
        self.assertEqual(len(self.F["C"][1]), 434)
    def test_history_uses_only_finished_returns(self):
        eps = json.loads((ROOT / "results/v4/episodes_ca_2107.json").read_text())["episodes"]; e = [x for x in eps if x["unit"] == 5 and x["clear"] is not None][40]; mine = sum(1 for p in eps if p["unit"] == 5 and p["doc_end"] is not None and p["first_stop"] < e["first_stop"] and e["clear"] - 30 * 288 < p["doc_end"] <= e["clear"]); self.assertEqual(earlier("ca_2107", 30)[e["id"]], mine)
    def test_queue_features_ignore_everything_after_the_decision(self):
        a = Q.features(self.B, "W5"); r = a.iloc[50]; S = self.B.S; keep = S.A.copy(), S.M.copy(), S.low.copy(); t = int(r.t); rng = np.random.default_rng(1); S.A[t:] = rng.random(S.A[t:].shape); S.M[t:] = rng.random(S.M[t:].shape); S.low[t:] = True
        b = Q.features(self.B, "W5"); S.A, S.M, S.low = keep; np.testing.assert_allclose(b.iloc[50][Q.COLS].astype(float), r[Q.COLS].astype(float)); self.assertEqual((r.n30, r.rate), (b.iloc[50].n30, b.iloc[50].rate))
    def test_the_history_hold_is_a_pure_filter(self):
        c, h = self.B.closes("W1"), self.B.closes("W1#h3"); self.assertTrue(((h == c) | (h == 0)).all()); self.assertTrue((h[self.B.E.prior >= 3] == 0).all())
    def test_saved_scores_come_from_these_decisions(self):
        R = json.loads((ROOT / "results/v5/scores.json").read_text())["main"]
        for k in ("Plain watch", "Proposed v5", "v4 app + stop check"): s = self.B.score(R[k]["setting"], self.F["C"][1]); self.assertEqual([s[q] for q in ("closed", "quiet", "repeat", "unknown")], [R[k][q] for q in ("closed", "quiet", "repeat", "unknown")])


if __name__ == "__main__": unittest.main()
