"""Model D and the visibility map: what counts, what may not leak, and that a number is only given where the data support one."""
import hashlib, json, pathlib, sys, unittest
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / "science/v6"), str(ROOT / "science")]
import vis_labels as V, vis_model as M, vis_plan as Plan, vis_table as T, recover_run as R   # noqa: E402

read = lambda p: json.loads((ROOT / p).read_text())


def frame(n=600, units=6, days=12):
    r = np.random.default_rng(1); return T.add_bins(pd.DataFrame(dict(unit=np.arange(n) % units, day=(np.arange(n) // (n // days)).astype(str), outage="a", ref=.6, light=.9, seen=np.nan, missing=False, conventional=r.random(n) < .7)))


class Vis(unittest.TestCase):
    def test_plan_is_the_one_that_was_hashed_first(self):
        s = read("results/v6/visibility/plan.json"); self.assertEqual(s["sha256"], hashlib.sha256(json.dumps(Plan.PLAN, sort_keys=True).encode()).hexdigest())

    def test_quiet_intervals_stay_in_the_denominator(self):
        d = frame(); r, = T.table(d); self.assertEqual((r["n_intervals"], r["fired"]), (len(d), int(d.conventional.sum()))); self.assertAlmostEqual(r["share"], d.conventional.mean())
        quiet = d.assign(conventional=False); self.assertEqual(T.table(quiet)[0]["share"], 0); self.assertEqual(T.table(quiet)[0]["n_intervals"], len(d))

    def test_no_number_without_support(self):
        for d in (frame(units=4), frame(n=96), frame(days=6)):
            for r in T.table(d): self.assertFalse(r["supported"]); self.assertIsNone(r["share"]); self.assertIsNone(r["lo"]); self.assertGreater(r["n_intervals"], 0)

    def test_shipped_map_obeys_the_support_rule(self):
        m = read("app/data/v6_1/visibility.json"); keys = [(r["type"], r["light_bin"], r["output_bin"]) for r in m["rows"]]; self.assertEqual(len(keys), len(set(keys)))
        for r in m["rows"] + m["by_severity_seen"] + m["conventional"] + m["model_c"]:
            ok = r["n_intervals"] >= 100 and r["n_devices"] >= 5 and r["n_days"] >= 10; self.assertEqual(ok, r["supported"]); self.assertEqual(ok, r["share"] is not None)
        self.assertEqual({r["type"] for r in m["rows"] if r["supported"]}, {"string_loss"}, "one plant with one device can never support a share")
        self.assertTrue(all(r["light_bin"] >= 2 for r in m["rows"] if r["source"] == "utfpr"), "UTFPR has strong sun only"); self.assertLess((ROOT / "app/data/v6_1/visibility.json").stat().st_size, 300_000)

    def test_severity_uses_earlier_days_only(self):
        n = 5 * 288; day = np.repeat(np.arange(5), 288); f = pd.DataFrame(dict(loss=.17, conventional=np.arange(n) % 2 == 0, stop=False)); a = V.seen(f, day); self.assertTrue(np.isnan(a[:288]).all()); self.assertAlmostEqual(a[300], .17)
        g = f.copy(); g.loc[2 * 288:, "loss"] = .9; self.assertTrue(np.array_equal(V.seen(g, day)[: 3 * 288], a[: 3 * 288], equal_nan=True), "today and later days must not move today's severity")

    def test_no_label_channel_or_identity_in_the_features(self):
        self.assertFalse({"level", "ratio", "unit", "episode", "outage", "day", "t", "type", "source", "period", "y", "loss", "evidence", "conventional"} & set(M.FEATS_B))
        d = frame().assign(lo=.55, hi=.65, spread=.01, sd30=.01, rng30=.02, y=.5, level="5/6"); a = M.features(d)[M.FEATS]; b = M.features(d.assign(y=np.random.random(len(d)), level="3/6", conventional=False, evidence=False))[M.FEATS]; pd.testing.assert_frame_equal(a, b)

    def test_folds_share_no_inverter_and_test_comes_later(self):
        d = pd.DataFrame([dict(unit=u, period=p) for u in range(24) for p in ("fit", "score", "purged")]); hit = np.zeros(len(d), int)
        for k, tr, te in M.folds(d): self.assertFalse(set(d.unit[tr]) & set(d.unit[te])); self.assertEqual(set(d.period[tr]), {"fit"}); self.assertEqual(set(d.period[te]), {"score"}); hit += te
        self.assertTrue((hit[d.period == "score"] == 1).all())

    def test_fold_maps_leave_the_inverter_out(self):
        m, f = read("app/data/v6_1/visibility.json"), read("results/v6_1/visibility/folds.json"); n = lambda x: sum(r["n_intervals"] for r in x["rows"] if r["type"] == "string_loss"); self.assertEqual(sum(n(m) - n(f[k]) for k in "0123"), n(m), "each inverter is left out of exactly one map")

    def test_a_silent_explanation_is_not_ruled_out(self):
        fits = [9, "low", [0., -9., -9., -9.]]; silent = [9, "low", [0., None, -9., -9.]]; self.assertEqual(R.named([fits], 0), "right"); self.assertEqual(R.named([silent], 0), "unresolved"); self.assertEqual(R.named([[9, "missing", [0., -9., -9., -9.]]], 0), "unresolved"); self.assertEqual(R.named([fits], 1), "wrong")

    def test_decisions_reproduce_v5_and_carry_no_label(self):
        d = read("results/v6_1/recovery/decisions.json"); self.assertTrue(all(v[1] == 0 for x in d["meta"]["v5_reproduced"].values() for v in x.values())); self.assertEqual({r["action"] for r in d["decisions"]} - {"clear", "hold", "wait", "abstain", "incomplete"}, set())
        self.assertEqual(set(d["decisions"][0]), {"episode_or_stream", "method", "decided_at", "read_up_to", "action", "reason", "detail"}); n = pd.Series([r["method"] for r in d["decisions"]]).value_counts(); self.assertTrue((n == 420).all())


if __name__ == "__main__": unittest.main()
