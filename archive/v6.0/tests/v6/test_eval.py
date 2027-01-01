"""Scoring rules on made-up cases with known answers. The blind runner, the causal brightness and the protocol lock are checked further down."""
import hashlib, json, pathlib, sys, tempfile, unittest
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "science/v6"))
import eval_metrics as M                                      # noqa: E402

TZ = "America/Los_Angeles"; D = lambda s: pd.Timestamp(s); T = lambda s: pd.Timestamp(s, tz=TZ)


def world():
    days = pd.date_range("2022-01-01", "2022-01-31"); R = pd.DataFrame(1., index=days.date, columns=[0, 1, 2])
    ep = [dict(id="a", unit=0, start=D("2022-01-11"), end=D("2022-01-25")), dict(id="b", unit=1, start=D("2022-01-15"), end=D("2022-01-24"))]
    for e in ep: R.loc[(days >= e["start"]) & (days <= e["end"]), e["unit"]] = .83
    R.iloc[2, 2] = np.nan; R.iloc[3, 2] = .5
    return ep, M.day_kind(R, ep, D("2022-01-01"), D("2022-01-31"))


class Metrics(unittest.TestCase):
    def test_latch(self):
        self.assertEqual(M.latch([0, 5, 9, 10, 19, 21], 10), [0, 10, 21])

    def test_day_kinds(self):
        _, K = world(); n = K.stack().value_counts()
        self.assertEqual((n["loss"], n["unknown"], n["healthy"]), (25, 2, 93 - 27))

    def test_california_by_hand(self):
        ep, K = world(); al = {0: [T("2022-01-02 12:00"), T("2022-01-02 15:00"), T("2022-01-13 00:00")], 2: [T("2022-01-03 09:00"), T("2022-01-10 23:59")]}
        E, F = M.score_ca(al, ep, K); s = M.summary(E, F)
        self.assertEqual(s["false_alarms"], 2); self.assertEqual(s["alarms_on_unknown_days"], 1); self.assertEqual(s["healthy_days"], 66)
        self.assertEqual(s["alarms_in_loss"], 1); self.assertEqual(E.set_index("id").delay["a"], 2.0); self.assertTrue(np.isinf(E.set_index("id").delay["b"]))
        self.assertEqual(s["detected"], {"1d": 0, "3d": 1, "7d": 1, "14d": 1}); self.assertAlmostEqual(s["precision_known_days"], 1 / 3); self.assertAlmostEqual(s["precision_if_unknown_all_false"], 1 / 4); self.assertEqual(s["recall_7d"], .5)

    def test_alarm_before_onset_is_false_and_does_not_hide_the_real_one(self):
        ep, K = world(); E, F = M.score_ca({0: [T("2022-01-10 20:00"), T("2022-01-11 08:00")]}, ep, K)
        self.assertAlmostEqual(E.delay[0], 1 / 3); self.assertEqual((F["false"][0], F.false_day_before_onset[0]), (1, 1)); self.assertFalse(E.fired_before[0])

    def test_midnight_belongs_to_the_day_just_read(self):
        ep, K = world(); E, F = M.score_ca({0: [T("2022-01-11 00:00")]}, ep, K); self.assertEqual(F["false"][0], 1); self.assertTrue(np.isinf(E.delay[0]))

    def test_exact_interval_never_has_zero_width(self):
        a, b = M.exact(0, 348); self.assertEqual(a, 0); self.assertAlmostEqual(b, 1 - .025 ** (1 / 348), 9); self.assertAlmostEqual(M.exact(7, 7)[0], .025 ** (1 / 7), 9)

    def test_bootstrap_moves_whole_groups(self):
        f = pd.DataFrame(dict(g=np.repeat(range(4), 50), v=np.repeat([0, 0, 1, 1], 50))); lo, hi = M.boot(f, "g", lambda x: x.v.mean())["ci95"]
        self.assertEqual((lo, hi), (0.0, 1.0))                # 200 rows but 4 groups: the range stays wide
        self.assertTrue(set(np.round([M.boot(f, "g", lambda x: x.v.mean(), draws=1, seed=s)["value"] for s in range(3)], 6)) == {.5})
        self.assertIsNone(M.boot(f[f.g == 0], "g", lambda x: 1)["ci95"])

    def test_fast_mean_matches_the_general_resampler(self):
        r = np.random.default_rng(1); f = pd.DataFrame(dict(g=r.integers(0, 9, 80), v=r.normal(size=80))); a, b = M.boot(f, "g", lambda x: x.v.mean(), draws=200), M.boot_mean(f.v, f.g, draws=200)
        np.testing.assert_allclose(a["ci95"], b["ci95"]); self.assertEqual(a["groups"], b["groups"])

    def test_bootstrap_covers_a_known_mean(self):
        r = np.random.default_rng(0); hit = 0
        for s in range(60):
            g = np.repeat(np.arange(30), 5); f = pd.DataFrame(dict(g=g, v=r.normal(0, 1, 30)[g] + r.normal(0, .3, 150))); a, b = M.boot(f, "g", lambda x: x.v.mean(), draws=300, seed=s)["ci95"]; hit += a <= 0 <= b
        self.assertGreater(hit / 60, .83)

    def test_compare_known_answers(self):
        ids = [f"e{i}" for i in range(12)]; E = lambda d: pd.DataFrame(dict(id=ids, unit=range(12), delay=d)); F = lambda f: pd.DataFrame(dict(unit=range(12), false=f, healthy_days=100))
        good, bad = E([1.] * 12), E([1.] * 6 + [np.inf] * 6); r = M.compare((good, F(1)), (bad, F(1)))
        self.assertEqual(r["verdict"], "advantage"); self.assertEqual(len(r["only_a"]), 6); self.assertEqual(r["lead_days_where_both_alarmed"], dict(n=6, b_never=6, median=0.0))
        self.assertIsNone(M.compare((good, F(1)), (bad, F(1)), {"day": dict.fromkeys(ids, 0)})["detected_7d_difference_other_groups"]["day"]["ci95"])
        self.assertEqual(M.compare((good, F(1)), (good, F(1)))["verdict"], "no advantage shown"); self.assertEqual(M.compare((good, F(2)), (bad, F(1)))["verdict"], "not matched, curve only")
        self.assertEqual(M.compare((bad, F(1)), (good, F(1)))["verdict"], "no advantage shown")

    def test_curves(self):
        c = [(.01, .2), (.03, .6)]; self.assertAlmostEqual(M.at_rate(c, .02), .4); self.assertIsNone(M.at_rate(c, .1)); self.assertAlmostEqual(M.curve_gap(c, [(.01, .1), (.03, .5)])["gap"], .1); self.assertIsNone(M.curve_gap(c, [(1, .1), (2, .5)])["gap"])

    def test_trials(self):
        ok = pd.Series(True, index=np.arange(0, 7200, 10)); ok[(ok.index >= 3000) & (ok.index < 3700)] = False
        E, f = M.score_trials([100, 400, 900, 3010, 3650], [dict(type="x", start_s=3000, end_s=3600, day=1), dict(type="y", start_s=5000, end_s=5600, day=2)], ok)
        self.assertEqual(E.delay_s.tolist(), [10.0, np.inf]); self.assertEqual(f["false_alarms"], 2); self.assertAlmostEqual(f["healthy_hours"], 6500 / 3600)   # 400 is inside the latch, 3650 is masked

    def test_recovery(self):
        X = pd.DataFrame([dict(id=i, kind="persistent", cluster=i // 2, method=m, act=a, days=1.) for m, acts in dict(a=["hold"] * 10, b=["hold"] * 4 + ["close"] * 2 + ["open"] * 4).items() for i, a in enumerate(acts)])
        s = M.score_recovery(X, "b")["persistent"]; self.assertEqual((s["closed"], s["held"], s["undecided"], s["to_a_person"]), (2, 4, 4, 8))
        c = M.compare_recovery(X, "a", "b", "persistent"); self.assertAlmostEqual(c["held_difference"]["value"], .6); self.assertGreater(c["held_difference"]["ci95"][0], 0); self.assertEqual(c["only_a_held"], 6); self.assertEqual(c["only_b_closed"], [4, 5])


class Causal(unittest.TestCase):
    def test_brightness_ignores_the_future_and_the_target(self):
        from common import causal_brightness
        r = np.random.default_rng(0); n, cut = 40 * 288, 30 * 288; day = np.repeat(np.arange(40), 288); el = np.tile(np.clip(70 * np.sin((np.arange(288) - 72) / 144 * np.pi), -20, None), 40); clear = np.clip(el, 0, None) * 14.; ref = clear / 1000 * r.uniform(.3, 1, n)
        a = causal_brightness(ref, clear, el, day); later = ref.copy(); later[cut:] = r.permutation(later[cut:]) * 3; b = causal_brightness(later, clear, el, day)
        self.assertGreater(np.isfinite(a[:cut]).sum(), 1000); np.testing.assert_array_equal(a[:cut], b[:cut]); self.assertFalse(np.array_equal(a[cut:], b[cut:], equal_nan=True))
        from features import peers_of
        self.assertNotIn(5, peers_of(5, 24))                  # ref is built from these, so the target cannot reach its own brightness

    def test_shipped_score_ignores_the_future(self):
        from detect_rules import rule_scores
        r = np.random.default_rng(1); n, cut = 12 * 288, 8 * 288; t = pd.date_range("2022-05-01", periods=n, freq="5min", tz="UTC"); ref = np.clip(np.sin((np.arange(n) % 288 - 72) / 144 * np.pi), 0, None) * .7
        f = pd.DataFrame(dict(y=ref * r.normal(1, .02, n), ref=ref, spread=.01, light=np.nan, t_mod=np.nan, el=30., az=180., v=np.nan, day=np.repeat(np.arange(12), 288).astype(str)), index=t); g = f.copy(); g.iloc[cut:, 0] = r.uniform(0, .7, n - cut); A, B = rule_scores(f), rule_scores(g); lim = t[cut].timestamp()
        for m in ("median72", "cusum", "fixed"): (ta, a), (tb, b) = A[m], B[m]; self.assertTrue(np.isfinite(a[ta < lim]).any()); np.testing.assert_array_equal(a[ta < lim], b[tb < lim])


class Lock(unittest.TestCase):
    def test_protocol_and_scoring_unchanged_since_the_last_lock(self):
        L = json.loads((ROOT / "results/v6/eval/protocol_lock.json").read_text())["locks"]; self.assertGreaterEqual(len(L), 5)
        for f, h in L[-1]["sha256"].items(): self.assertEqual(hashlib.sha256((ROOT / f).read_bytes()).hexdigest(), h, f"{f} changed after the last lock: add a dated lock with a reason")
        self.assertEqual([x["locked_utc"] for x in L], sorted(x["locked_utc"] for x in L))


@unittest.skipUnless((ROOT / "data/work/ca_2107_5min.parquet").is_file(), "needs the prepared California table")
class TheTie(unittest.TestCase):
    """The headline rests on a rival the review built. This rescores it with the runner's code and the locked rules."""
    def test_capped_change_detector_ties_in_california(self):
        sys.path.insert(0, str(ROOT / "tools")); import v6_blind_runner as B, eval_score as E; from detect_features import ca
        ep, _, K, _ = E.ca_world(); F = {u: ca(u) for u in range(24)}; saved = lambda f: json.loads((ROOT / "results/v6/challenge" / f).read_text()); fold = saved("rivals.json")["A_fit_tuned"]["cusum cap=h, wide gate"]["0.01"]["setting"]; one = saved("rival_setting.json")
        for pick, want in ((lambda u: fold[str(u % 4)], (30, 19, 10.58)), (lambda u: (one["slack"], one["limit"]), (20, 19, 10.67))):
            al = {}
            for u in F: s, h = pick(u); t, v = B.capped_cusum(F[u], s, h); al[u] = pd.to_datetime(t[v >= h] + 300, unit="s", utc=True)
            x = M.summary(*M.score_ca(al, ep, K, tz=TZ)); self.assertEqual((x["false_alarms"], x["detected_7d"], round(x["median_delay_days_missed_as_14"] * 24, 2)), want)


class BenchCompare(unittest.TestCase):
    def test_sees_real_changes_and_ignores_order_blanks_and_hashes(self):
        sys.path.insert(0, str(ROOT / "tools")); import v6_bench as V; n = float("nan"); d = V.differ
        self.assertEqual(d(dict(a=[1, n, "x"], sha256="q", sources=dict(rows=[["f", "1"]])), dict(a=[1.0, n, "x"], sha256="z", sources=dict(rows=[["f", "2"]]))), [])
        for a, b in ((dict(a=1.0), dict(a=1.001)), (dict(a=n), dict(a=0.0)), (dict(a=19), dict(a=18)), (dict(a=1), dict()), (dict(a=[1]), dict(a=[1, 2])), (dict(a="tie"), dict(a="win"))): self.assertEqual(len(d(a, b)), 1, (a, b))
        with tempfile.TemporaryDirectory() as t:
            t = pathlib.Path(t); x = pd.DataFrame(dict(m=["a", "b"], v=[1.0, 2.0])); x.to_parquet(t / "a.parquet"); x[::-1].to_parquet(t / "b.parquet"); x.assign(v=[1.0, 2.1]).to_parquet(t / "c.parquet")
            self.assertEqual(V.compare(t / "a.parquet", t / "b.parquet"), []); self.assertTrue(V.compare(t / "a.parquet", t / "c.parquet")); self.assertEqual(V.compare(t / "a.parquet", t / "gone.parquet"), ["not rebuilt"])


class BlindRunner(unittest.TestCase):
    """Everything happens in a throwaway folder. The approval name below is a test string, not a person."""
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "tools")); import v6_blind_runner as B; cls.B = B; cls.tmp = tempfile.TemporaryDirectory(prefix="v6_"); cls.home = pathlib.Path(cls.tmp.name); cls.facts = dict(lat=40., lon=-75., tilt=10, azimuth=180, tz="Etc/GMT+5", capacity_kw=[8.] * 6, strings_per_inverter=6)

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def frozen(self, name): return self.B.freeze(name, self.facts, home=self.home / name)

    def approval(self, d, **change):
        a = dict(approved_by="Unittest Fixturestring", role="", date=f"{self.B.now():%Y-%m-%d}", site=d.parent.name, bundle_sha256=(d / "bundle.sha256").read_text().strip()); a.update(change); p = d.parent / "approval.json"; p.write_text(json.dumps(a)); return p

    def files(self, data, step, days=400, cols=6, offset="-05:00", bad="1"):
        t = pd.date_range("2030-01-01", periods=int(pd.Timedelta(days=days) / pd.Timedelta(step)), freq=step).strftime("%Y-%m-%d %H:%M:%S")
        for n in ("power", "dc_current"): (data / f"{n}.csv").write_text("\n".join(["time" + ",i" * cols, *(f"{x}{offset}" + f",{bad}" * cols for x in t)]))

    def refused(self, why, *a, **k):
        with self.assertRaises(self.B.Refused) as e: self.B.score(*a, **k)
        self.assertIn(why, str(e.exception))

    def test_refuses_without_a_bundle_or_with_a_changed_one(self):
        self.refused("no frozen bundle", self.home / "nothing", self.home); d = self.frozen("changed"); p = d / "bundle.json"; p.write_text(p.read_text().replace('"threshold": 0.1', '"threshold": 0.2')); self.refused("changed after it was frozen", d, self.home)
        d = self.frozen("code"); b = json.loads((d / "bundle.json").read_text()); b["code"]["science/labels.py"] = "0" * 64; (d / "bundle.json").write_text(json.dumps(b)); (d / "bundle.sha256").write_text(self.B.sha(d / "bundle.json")); self.refused("science/labels.py", d, self.home)

    def test_refuses_bad_approvals(self):
        d = self.frozen("approvals"); day = lambda n: f"{self.B.now() + pd.Timedelta(days=n):%Y-%m-%d}"; self.refused("no approval file", d, self.home); self.refused("REFUSED", d, self.home, d / "approval_blank.json")
        for bad in (dict(approved_by=""), dict(approved_by="Claude Code"), dict(approved_by="Team Lead"), dict(approved_by="Single"), dict(approved_by="John Doe"), dict(date=""), dict(date="soon"), dict(date=day(-3)), dict(date=day(3)), dict(site="other"), dict(bundle_sha256="0" * 64)): self.refused("REFUSED", d, self.home, self.approval(d, **bad))
        self.refused("Nothing was opened", d, self.home, self.approval(d)); self.assertTrue((d / "UNSCORED").is_file())      # refusals never use up the attempt

    def test_a_wrong_file_does_not_use_up_the_attempt(self):
        d = self.frozen("layout"); data = d.parent / "data"; data.mkdir()
        for why, k in (("5 minute readings", dict(step="15min")), ("inverter columns", dict(step="5min", cols=5)), ("UTC offset", dict(step="5min", offset="")), ("days of history", dict(step="5min", days=100))): self.files(data, **k); self.refused(why, d, data, self.approval(d)); self.assertTrue((d / "UNSCORED").is_file())

    def test_a_crash_uses_up_the_attempt_and_is_kept(self):
        d = self.frozen("crash"); data = d.parent / "data"; data.mkdir()
        self.files(data, "5min", bad="oops")               # right layout, unreadable reading: found only after the marker is spent
        r = self.B.score(d, data, self.approval(d)); self.assertIn("FAILED", r["status"]); self.assertIn("Traceback", json.loads((d / "result.json").read_text())["traceback"]); self.assertIn("EXPLORATORY", r["label"]); self.refused("already used", d, data, self.approval(d))
        again = self.B.freeze("crash", self.facts, home=self.home / "x"); again = pathlib.Path(again).rename(d.parent / "second"); self.refused("already scored", again, data, self.approval(again))

    def test_freeze_needs_facts_and_never_overwrites(self):
        with self.assertRaises(self.B.Refused): self.B.freeze("x", {**self.facts, "strings_per_inverter": None}, home=self.home / "y")
        d = self.frozen("twice"); b = json.loads((d / "bundle.json").read_text()); self.assertIsNone(b["margins"]["given_by"]); self.assertIsNone(b["witness"]["name"]); self.assertRaises(self.B.Refused, self.frozen, "twice"); self.assertEqual(b["sample"]["inverters_that_must_differ_one_way"], 3); self.assertEqual(self.B.least_inverters(14), 4)

    def test_rehearsal_runs_end_to_end_and_says_so(self):
        run, log, r = self.B.dry_run(self.home / "rehearsal"); self.assertEqual(r["status"], "finished"); self.assertIn("NOT A RESULT", r["label"]); self.assertEqual(r["result"]["losses"], 1); self.assertEqual(r["result"]["methods"]["shipped"]["detected_7d"], 1); self.assertEqual(r["result"]["methods"]["capped_cusum"]["detected_7d"], 1); self.assertEqual([("REFUSED" in x["outcome"]) for x in log], [True, True, False, True, True])
        self.refused("cannot be rehearsed", self.frozen("real"), self.home, rehearsal=True)


if __name__ == "__main__": unittest.main()
