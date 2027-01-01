"""Python checks for the v4 episode and follow-up definitions. Run: .venv/bin/python -m unittest tests/test_v4_episodes.py"""
import pathlib, sys, unittest
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "science"))
from v4_episodes import assert_regular, episodes, follow_up, peer_median, stop_runs


def series(spec, n=400, pad=0.6):
    """spec: list of (length, level) pieces of target power; peers fixed at 0.6."""
    y = np.concatenate([np.full(a, b) for a, b in spec]); y = np.r_[y, np.full(max(0, n - len(y)), pad)]
    return y, np.full(len(y), 0.6)


class Episodes(unittest.TestCase):
    def test_one_stop_one_restart(self):
        y, m = series([(10, 0.6), (12, 0.0)])
        self.assertEqual(episodes(y, m), [dict(first_stop=10, alert=12, restart=22, clear=28, doc_restart=22, doc_end=28)])

    def test_a_short_return_does_not_split_the_episode(self):
        y, m = series([(10, 0.0), (4, 0.6), (10, 0.0), (20, 0.6)])   # 4 intervals back is under 30 minutes
        e = episodes(y, m); self.assertEqual(len(e), 1); self.assertEqual(e[0]["restart"], 24)

    def test_a_second_episode_needs_a_documented_restart(self):
        y, m = series([(10, 0.0), (6, 0.6), (10, 0.0), (20, 0.6)])
        e = episodes(y, m); self.assertEqual([x["first_stop"] for x in e], [0, 16]); self.assertGreaterEqual(e[1]["first_stop"], e[0]["doc_end"])

    def test_a_missing_reading_breaks_a_stop_run_and_a_restart_run(self):
        y2, m2 = series([(3, 0.6), (2, 0.0), (1, np.nan), (2, 0.0), (10, 0.6)]); self.assertEqual(episodes(y2, m2), [])

    def test_a_return_under_cloud_clears_the_alert_but_does_not_end_the_episode(self):
        y, m = series([(10, 0.0)], n=0); m = np.full(80, 0.6); y = np.r_[np.zeros(10), np.full(10, 0.15), np.zeros(10), np.full(50, 0.6)]
        m[10:20] = 0.15                                  # the whole neighbourhood is dim: the inverter "matches" its neighbours
        e = episodes(y, m); self.assertEqual(len(e), 1)
        self.assertEqual((e[0]["restart"], e[0]["clear"], e[0]["doc_restart"]), (10, 16, 30))   # decision at 16, but the stop was not over until 30

    def test_stop_runs_are_listed_once_each(self):
        y, m = series([(5, 0.0), (3, 0.6), (4, 0.0)], pad=0.6); self.assertEqual(stop_runs(y, m), [2, 10])

    def test_no_restart_means_no_returned_episode(self):
        y, m = series([(300, 0.0)], pad=0.0); e = episodes(y, m); self.assertEqual(e[0]["restart"], None)

    def test_stops_need_neighbours_producing(self):
        y, m = series([(20, 0.0)]); m[:] = 0.1
        self.assertEqual(episodes(y, m), [])

    def test_follow_up_unknown_when_target_unread_or_too_short(self):
        n = 3000; y = np.full(n, 0.5); m = np.full(n, 0.6); sun = np.ones(n, bool)
        self.assertTrue(follow_up(y, m, 0, sun)[0])
        y2 = y.copy(); y2[:2016] = np.nan; self.assertFalse(follow_up(y2, m, 0, sun)[0])
        self.assertFalse(follow_up(y, m, n - 100, sun)[0])                  # runs off the end of the record
        self.assertFalse(follow_up(y, np.full(n, 0.1), 0, sun)[0])           # no strong sun in the week, nothing could have been seen

    def test_duplicate_or_skipped_stamps_are_refused(self):
        s = 300 * 10**9; assert_regular([0, s, 2 * s])
        with self.assertRaises(ValueError): assert_regular([0, s, s, 2 * s])
        with self.assertRaises(ValueError): assert_regular([0, s, 3 * s])

    def test_peer_median_leaves_the_target_out(self):
        A = np.tile(np.arange(10, dtype=float), (5, 1)); m, peers = peer_median(A, 4)
        self.assertNotIn(4, peers); self.assertEqual(len(peers), 8); self.assertTrue(np.isfinite(m).all())
        A2 = A.copy(); A2[:, 4] = 99; self.assertTrue((peer_median(A2, 4)[0] == m).all())


if __name__ == "__main__":
    unittest.main()
