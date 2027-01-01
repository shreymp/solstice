"""Audit items 10 and 11: the blind runner's refusals and its clean, crashed and unscorable runs, the calendar rule for losses, and the benchmark's own checks.
Made-up data in throwaway folders. The names below are test strings, not people, and no approval here is for a real site."""
import contextlib, io, json, os, pathlib, subprocess, sys, tempfile, unittest
from unittest import mock
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "science/v6")]
import eval_gaps as G, eval_metrics as M, v6_bench as V, v6_blind_runner as B      # noqa: E402

MARGINS = dict(most_false_alarms_per_inverter_year=5, fewest_days_sooner_that_matter=.5, given_by="Unittest Fixturestring", given_role="site operator", given_on="2026-12-01")


class Runner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="v6_"); cls.home = pathlib.Path(cls.tmp.name); cls.data = cls.home / "plant"; cls.facts = B.made_up(cls.data); cls.n = 0
        cls.patch = mock.patch.object(B, "LOCKS", cls.home / "site_locks"); cls.patch.start()      # the real folder of used sites is never touched

    @classmethod
    def tearDownClass(cls): cls.patch.stop(); cls.tmp.cleanup()

    def fresh(self): type(self).n += 1; d = self.home / f"case{self.n}"; d.mkdir(); return d

    def rehearsal(self, edit=None, facts=None, **kw):
        """One rehearsal on a copy of the made-up plant. edit(folder) changes its files."""
        d = self.fresh(); data = d / "data"; data.mkdir(); [(data / p.name).write_bytes(p.read_bytes()) for p in self.data.iterdir()]
        if edit: edit(data)
        b = B.freeze("REHEARSAL plant", {**self.facts, **(facts or {})}, home=d, **{**B.SHORT, **kw}); return b, data, lambda: B.score(b, data, rehearsal=True)

    def final(self, site=None, facts=None, margins=MARGINS, **kw):
        d = self.fresh(); F = {**self.facts, "canonical_id": f"madeup:{d.name}", "lat": -60 + .3 * self.n, **(facts or {})}; return B.freeze(site or f"Made-up site {d.name}", F, home=d, margins=margins, **{"history_days": 60, "least_scored_days": 60, **kw})

    def paper(self, d, what, **change):
        a = {dict(approval="approved_by", custody="held_by")[what]: "Unittest Fixturestring" if what == "approval" else "Otherunit Fixturestring", "role": "site owner" if what == "approval" else "teacher", "date": f"{B.now():%Y-%m-%d}", "site": json.loads((d / "bundle.json").read_text())["site"], "bundle_sha256": (d / "bundle.sha256").read_text().strip(), **change}; p = d.parent / f"{what}.json"; p.write_text(json.dumps(a)); return p

    def papers(self, d): return self.paper(d, "approval"), self.paper(d, "custody")

    def refused(self, why, fn, *a, **k):
        with self.assertRaises(B.Refused) as e: fn(*a, **k)
        self.assertIn(why, str(e.exception))

    # ---- before the freeze
    def test_freeze_refuses_bad_site_facts(self):
        ids = self.facts["inverter_ids"]
        for why, x in (("missing: strings_per_inverter", dict(strings_per_inverter=None)), ("unique", dict(inverter_ids=[*ids[:5], "INV-1"])), ("one rating per", dict(capacity_kw=[8.] * 5)), ("above zero", dict(capacity_kw=[8.] * 5 + [0])), ("ratings differ", dict(capacity_kw=[8.] * 5 + [10.])), ("2 to 9 strings", dict(strings_per_inverter=12)),
                       ("5 minute", dict(step_s=900)), ("power_unit", dict(power_unit="W")), ("current_unit", dict(current_unit="mA")), ("documents", dict(documents=dict(step_s="site report", strings_per_inverter="unknown"))), ("out of range", dict(tilt=120)), ("unknown time zone", dict(tz="Mars/Base")), ("does not fit longitude", dict(tz="Asia/Tokyo")),
                       ("each exclusion", dict(exclusions=[{"inverter": "inv99", "from": "2030-03-01", "to": "2030-03-02", "reason": "x"}])), ("fewer than 4", dict(inverter_ids=ids[:3], capacity_kw=[8.] * 3)), ("canonical_id", dict(canonical_id="my plant"))):
            with self.subTest(why): self.refused(why, self.final, facts=x)

    def test_freeze_needs_the_operators_own_dated_margins(self):
        for x in (None, {}, {**MARGINS, "most_false_alarms_per_inverter_year": None}, {**MARGINS, "fewest_days_sooner_that_matter": 0}, {**MARGINS, "given_by": "Claude Code"}, {**MARGINS, "given_role": "student"}, {**MARGINS, "given_on": ""}, {**MARGINS, "given_on": "2999-01-01"}):
            with self.subTest(x): self.refused("margins", self.final, margins=x)

    def test_pvdaq_1203_and_used_sites_are_rejected_and_1202_waits_for_documents(self):
        for why, name, cid in (("rejected", "PVDAQ 1203", "pvdaq:1203"), ("rejected", "EJ DeSeta", "owner:wilmington"), ("already used", "Roof", "pvdaq:2107"), ("already used", "NIST canopy", "owner:roof")): self.refused(why, self.final, name, dict(canonical_id=cid))
        self.refused("PVDAQ 1202 both are still open questions", self.final, "6 Executive Campus", dict(canonical_id="pvdaq:1202", documents=dict(step_s="tbd"))); self.refused("5 minute", self.final, "PVDAQ 1202", dict(canonical_id="pvdaq:1202", step_s=900))
        self.assertEqual({B.canonical(a, dict(canonical_id=b)) for a, b in (("PVDAQ 1202", "pvdaq:1202"), ("6 Executive Campus", "owner:cherry hill"), ("roof", "PVDAQ: 1202"), ("System 1202", "owner:nj"))}, {"pvdaq1202"}); self.assertTrue(B.canonical("Administration Building", dict(canonical_id="owner:admin")))

    def test_the_bundle_freezes_code_versions_rules_and_scope(self):
        d = self.final(); b = json.loads((d / "bundle.json").read_text()); self.assertEqual(set(b["code"]), set(B.CODE)); self.assertEqual(set(b["versions"]), {"python", "numpy", "pandas", "scipy"}); self.assertEqual(b["data_rules"]["missing_days_that_break_a_run"], G.GAP); self.assertIn("cannot validate recovery", b["scope"]); self.assertEqual(b["decision"], B.DECISION); self.assertEqual(b["sample"]["inverters_that_must_differ_one_way"], 3); self.assertEqual(B.least_inverters(14), 4)
        code = f"import sys, pathlib; sys.path.insert(0, {str(ROOT / 'tools')!r}); import v6_blind_runner as B; print(*(str(pathlib.Path(m.__file__).relative_to(B.ROOT)) for m in list(sys.modules.values()) if (getattr(m, '__file__', None) or '').startswith(str(B.ROOT)) and '.venv' not in m.__file__), sep='\\n')"
        q = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True); got = set(q.stdout.split("\n")) - {""}; self.assertIn("science/data.py", got); self.assertLessEqual(got, set(B.CODE), "a loaded project file is not frozen")

    # ---- before any reading is opened. No refusal uses up the attempt
    def test_refuses_a_changed_bundle_code_or_software(self):
        self.refused("no frozen bundle", B.score, self.home / "nothing", self.data); d = self.final(); p = d / "bundle.json"; keep = p.read_text()
        def rewrite(f): b = json.loads(keep); f(b); p.write_text(json.dumps(b)); (d / "bundle.sha256").write_text(B.sha(p))
        p.write_text(keep + " "); self.refused("changed after it was frozen", B.score, d, self.data)
        rewrite(lambda b: b["code"].update({"science/labels.py": "0" * 64})); self.refused("science/labels.py", B.score, d, self.data); rewrite(lambda b: b["code"].pop("science/solar.py")); self.refused("science/solar.py", B.score, d, self.data)
        rewrite(lambda b: b["versions"].update(numpy="1.0")); self.refused("software changed", B.score, d, self.data); rewrite(lambda b: b.update(site_key="another")); self.refused("site key", B.score, d, self.data)

    def test_refuses_bad_approvals_and_custody(self):
        d = self.final(); day = lambda n: f"{B.now() + pd.Timedelta(days=n):%Y-%m-%d}"; go = lambda a=None, c=None: B.score(d, self.data, a, c); self.refused("no approval file", go); self.refused("no custody file", go, self.paper(d, "approval")); self.refused("full name", go, d / "approval_blank.json"); (d.parent / "bad.json").write_text("{"); self.refused("not readable", go, d.parent / "bad.json")
        for x in (dict(role=""), dict(role="lead"), dict(date=""), dict(date="soon"), dict(date=day(-3)), dict(date=day(3)), dict(site="other"), dict(bundle_sha256="0" * 64)):
            with self.subTest(x): self.refused("approval", go, self.paper(d, "approval", **x), self.paper(d, "custody")); self.refused("custody", go, self.paper(d, "approval"), self.paper(d, "custody", **x))
        for who in ("", "Claude Code", "Team Lead", "Single", "John Doe"): self.refused("full name", go, self.paper(d, "approval", approved_by=who), self.paper(d, "custody")); self.refused("full name", go, self.paper(d, "approval"), self.paper(d, "custody", held_by=who))
        self.refused("another person", go, self.paper(d, "approval"), self.paper(d, "custody", held_by="unittest fixturestring")); self.refused("Nothing was opened", B.score, d, self.home, *self.papers(d)); self.assertTrue((d / "UNSCORED").is_file()); self.assertFalse((B.LOCKS / f"madeup{d.parent.name}.json").exists())

    def test_refuses_files_that_do_not_fit_the_declared_site(self):
        def head(name, f):
            def go(d): h, x = (d / name).read_text().split("\n", 1); (d / name).write_text(f(h) + "\n" + x)
            return go
        def table(f, *names): return lambda d: [f(pd.read_csv(d / n)).to_csv(d / n, index=False) for n in names or ("dc_current.csv",)]
        for why, edit in (("declared order", head("dc_current.csv", lambda h: h.replace("inv2,inv3", "inv3,inv2"))), ("declared order", head("power.csv", lambda h: h.replace("inv1", "inv9"))), ("two columns have one name", head("dc_current.csv", lambda h: h.replace("inv2", "inv1"))), ("inverter columns", table(lambda x: x.iloc[:, :-1])), ("UTC offset", table(lambda x: x.assign(time=x.time.str[:19]))),
                          ("do not fit the declared time zone", table(lambda x: x.assign(time=x.time.str.replace("-05:00", "+02:00")))), ("5 minute readings", table(lambda x: x.iloc[::3])), ("off the 5 minute grid", table(lambda x: x.assign(time=x.time.str.replace(":00-", ":30-")))), ("unreadable times", table(lambda x: x.assign(time=x.time.str.replace("2030-03-01", "2030-13-01")))), ("repeat or run backwards", table(lambda x: pd.concat([x, x.tail(1)]))), ("share only", table(lambda x: x.iloc[len(x) // 4:])), ("nothing could be judged", table(lambda x: x.iloc[:100 * 288], "power.csv", "dc_current.csv"))):
            with self.subTest(why): b, _, go = self.rehearsal(edit); self.refused(why, go); self.assertTrue((b / "UNSCORED").is_file()); self.assertFalse((b.parent / "locks").exists())

    # ---- one attempt per site
    def test_one_site_once_across_bundles_folders_and_spellings(self):
        facts = dict(canonical_id="madeup:Plant One", lat=10.); a = self.final("Plant One", facts); b = self.final("PLANT-ONE again", dict(canonical_id="madeup:plant-one", lat=11.)); c = self.final("Another name", dict(canonical_id="madeup:elsewhere", lat=10.02)); go = lambda d: B.score(d, self.data, *self.papers(d))
        with mock.patch.object(B, "evaluate", return_value=dict(judged=True)): self.assertEqual(go(a)["status"], "finished")
        for d in (b, c): self.refused("already scored", go, d); self.assertTrue((d / "UNSCORED").is_file())
        self.refused("already used", go, a); self.refused("already scored", self.final, "plant one", facts)

    def test_four_runs_at_once_share_one_attempt(self):
        ds = [self.final(f"race {k}", dict(canonical_id="madeup:race", lat=20.)) for k in range(4)]; code = f"import sys, json, pathlib; sys.path.insert(0, {str(ROOT / 'tools')!r}); import v6_blind_runner as B; d = pathlib.Path(sys.argv[1]); B.take_site(json.loads((d / 'bundle.json').read_text()), d, pathlib.Path(sys.argv[2]))"
        ps = [subprocess.Popen([sys.executable, "-c", code, str(d), str(self.home / "race_locks")], stderr=subprocess.DEVNULL) for d in ds]; self.assertEqual(sorted(p.wait() for p in ps), [0, 1, 1, 1])

    def test_rehearsals_and_final_bundles_do_not_mix_and_none_is_replaced(self):
        d = self.final("twice"); self.refused("cannot be rehearsed", B.score, d, self.data, rehearsal=True); b, data, _ = self.rehearsal(); self.refused("a rehearsal bundle cannot score", B.score, b, data)
        with mock.patch.object(B, "never_used"): self.refused("never replaced", B.freeze, "twice", {**self.facts, "canonical_id": "madeup:twice"}, home=d.parent, margins=MARGINS)

    # ---- after the readings are opened
    def test_clean_rehearsal(self):
        run, log, r = B.dry_run(self.fresh()); x = r["result"]; self.assertEqual((r["status"], x["losses"], x["methods"]["shipped"]["detected_7d"], x["methods"]["capped_cusum"]["detected_7d"], x["healthy_inverter_days"], x["loss_inverter_days"]), ("finished", 1, 1, 1, 500, 40)); self.assertIn("NOT A RESULT", r["label"]); self.assertIn("cannot validate recovery", r["scope"]); self.assertEqual([("REFUSED" in s["outcome"]) for s in log], [True, True, True, False, True, True]); self.assertEqual(B.exit_code(r), 0); self.assertIn("by_notices_only", x)

    def test_a_crash_keeps_the_record_uses_the_attempt_and_exits_nonzero(self):
        d = self.final(); data = d.parent / "data"; data.mkdir(); [(data / p.name).write_text(p.read_text().replace(",0.0,", ",oops,", 1)) for p in self.data.iterdir()]; a, c = self.papers(d)
        code = f"import sys, pathlib; sys.path.insert(0, {str(ROOT / 'tools')!r}); import v6_blind_runner as B; B.LOCKS = pathlib.Path({str(B.LOCKS)!r}); sys.exit(B.exit_code(B.score(*sys.argv[1:])))"; q = subprocess.run([sys.executable, "-c", code, str(d), str(data), str(a), str(c)], capture_output=True, text=True); r = json.loads((d / "result.json").read_text())
        self.assertEqual(q.returncode, 1, q.stderr[-500:]); self.assertIn("FAILED", r["status"]); self.assertIn("Traceback", r["traceback"]); self.assertIsNone(r["result"]); self.refused("already used", B.score, d, data, a, c); self.assertTrue((B.LOCKS / f"madeup{d.parent.name}.json").is_file())

    def test_the_command_line_exits_nonzero(self):
        cli = lambda *a: subprocess.run([sys.executable, str(ROOT / "tools/v6_blind_runner.py"), *a], capture_output=True, text=True).returncode; self.assertEqual(cli("score", str(self.home / "nothing"), "--data", str(self.data)), 1); self.assertEqual(cli(), 2)
        self.assertEqual([B.exit_code(dict(status=s)) for s in ("finished", "FAILED. The attempt", "started", "UNSCORABLE. The attempt")], [0, 1, 1, 3])

    def test_wrong_units_or_clock_fail_and_are_kept(self):
        def table(f, *names): return lambda d: [pd.concat([(x := pd.read_csv(d / n)).time, f(x.iloc[:, 1:])], axis=1).to_csv(d / n, index=False) for n in names]
        for why, edit in (("ratings, are wrong", table(lambda x: x * 1000, "power.csv")), ("not in A", table(lambda x: x * 1000, "dc_current.csv")), ("make power at night", table(lambda x: x.shift(100), "power.csv", "dc_current.csv"))):
            with self.subTest(why): r = self.rehearsal(edit)[2](); self.assertIn(why, r["error"]); self.assertEqual(B.exit_code(r), 1)

    def unscorable(self, r, **want): x = r["result"]; self.assertEqual(B.exit_code(r), 3); self.assertIn("unscorable", x["verdict"]); self.assertIsNone(x["primary"]); self.assertEqual({k: x[k] for k in want}, want); return x

    def test_no_dc_evidence_is_unscorable_not_zero(self):
        def blank(d): x = pd.read_csv(d / "dc_current.csv"); x.iloc[:, 1:] = np.nan; x.to_csv(d / "dc_current.csv", index=False)
        x = self.unscorable(self.rehearsal(blank)[2](), healthy_inverter_days=0, false_alarms_per_inverter_year=None, operator_limit_met=None, left_out_for_too_little_history=self.facts["inverter_ids"]); self.assertEqual(x["methods"], {})

    def test_no_healthy_days_is_unscorable_not_zero(self):
        def odd(d): x = pd.read_csv(d / "dc_current.csv"); x.iloc[60 * 288:, 1:4] *= .9; x.iloc[60 * 288:, 4:] *= 1.1; x.to_csv(d / "dc_current.csv", index=False)      # every ratio 0.90 or 1.10 from day 60 on
        x = self.unscorable(self.rehearsal(odd)[2](), healthy_inverter_days=0, false_alarms_per_inverter_year=None, operator_limit_met=None); self.assertIsNone(x["methods"]["shipped"]["false_per_healthy_day"]); self.assertIsNone(x["methods"]["shipped"]["false_alarms"])

    def test_blank_or_zero_power_is_never_a_quiet_day(self):
        """Fresh review 2: DC current was fine, the detector saw nothing, and the runner called it 540 healthy days without a false alarm."""
        for value in (np.nan, 0.):
            def off(d): B.made_up(d, loss=None); x = pd.read_csv(d / "power.csv"); x.iloc[60 * 288:, 1:] = value; x.to_csv(d / "power.csv", index=False)
            with self.subTest(value): self.unscorable(self.rehearsal(off)[2](), healthy_inverter_days=0, healthy_days_the_detector_could_not_judge=540, false_alarms_per_inverter_year=None, operator_limit_met=None)
        def one(d): B.made_up(d, loss=None); x = pd.read_csv(d / "power.csv"); x.iloc[60 * 288:, 1] = np.nan; x.to_csv(d / "power.csv", index=False)
        self.assertEqual(self.rehearsal(one)[2]()["result"]["healthy_inverter_days"], 450)

    def test_the_two_files_must_share_one_clock(self):
        for h in (1, 3, -2):
            def late(d): x = pd.read_csv(d / "dc_current.csv"); x.iloc[:, 1:] = np.roll(x.iloc[:, 1:].to_numpy(), 12 * h, axis=0); x.to_csv(d / "dc_current.csv", index=False)
            with self.subTest(h): r = self.rehearsal(late)[2](); self.assertIn("two clocks", r["error"] or ""); self.assertEqual(B.exit_code(r), 1)

    def test_one_person_under_two_spellings_is_one_person(self):
        for a, b in (("Jane Smith", "Smith, Jane"), ("Jane Smith", "Jane A. Smith"), ("José Díaz", "Jose Diaz"), ("Jane Smith", "Jane Smith Jr"), ("Jane Smith", "Dr Jane Smith"), ("J. Smith", "Jane Smith")): self.assertTrue(B.same_person(a, b), (a, b))
        for a, b in (("Jane Smith", "John Smith"), ("Jane Smith", "Jane Diaz"), ("J. Smith", "Maria Smith")): self.assertFalse(B.same_person(a, b), (a, b))

    def test_no_losses_gives_a_false_alarm_rate_and_no_detection(self):
        x = self.unscorable(self.rehearsal(lambda d: B.made_up(d, loss=None))[2](), losses=0, healthy_inverter_days=540); self.assertIsNotNone(x["false_alarms_per_inverter_year"]); self.assertIn("detection cannot be judged", x["verdict"]); self.assertNotIn("detected_7d", x["methods"]["shipped"])

    def test_declared_exclusions_and_short_history_are_left_out(self):
        cut = lambda i, a, b: {"inverter": i, "from": a, "to": b, "reason": "made up"}; x = self.rehearsal(facts=dict(exclusions=[cut("inv3", "2030-05-25", "2030-07-28"), cut("inv5", "2030-03-01", "2030-04-20")]))[2]()["result"]; self.assertEqual((x["losses"], x["left_out_for_too_little_history"], x["judged"]), (0, ["inv5"], False)); self.assertGreater(x["unknown_inverter_days"], 50)

    def test_the_verdict_applies_the_operators_limit_and_margin(self):
        T = lambda k, days: pd.DataFrame(dict(unit=range(6), false=[k] * 6, healthy_days=days)); fa = B.false_rate; self.assertIsNone(fa(T(0, 0))); self.assertGreater(fa(T(0, 10))["ci95"][1], 20)      # 60 quiet days do not show a low rate
        c = lambda lo, hi, more=0., ok=True: dict(matched=ok, median_delay_difference_days=dict(ci95=[lo, hi]), detected_7d_difference=dict(value=more, ci95=[more, more])); good = fa(T(1, 1000)); m = dict(most_false_alarms_per_inverter_year=3, fewest_days_sooner_that_matter=.5)
        for word, f, x in (("fails", fa(T(30, 1000)), c(-2, -1)), ("no verdict", fa(T(0, 10)), c(-2, -1)), ("an advantage", good, c(-2, -.6)), ("an advantage", good, c(-1, 1, .3)), ("No gain in delay", good, c(-.2, .1)), ("not settled", good, c(-2, -.1)), ("too far apart", good, c(-2, -1, ok=False)), ("no labelled loss", good, None), ("no healthy", None, c(-2, -1))):
            with self.subTest(word): self.assertIn(word, B.judge(f, x, m)[0])


class Label(unittest.TestCase):
    def test_the_runner_reads_its_label_in_the_registers_own_light(self):
        self.assertAlmostEqual(B.BAND[0] * 48.426, 8); self.assertAlmostEqual(B.BAND[1] * 48.426, 45); x = json.loads((ROOT / "results/v6_1/eval/parity.json").read_text()); k = x["label"]["runner"]; self.assertEqual((k["losses"], k["same_start_and_end"], x["label"]["losses_register"]), (19, 19, 19))

    def test_the_runner_finds_the_saved_alarm_times(self):
        for m, n in (("shipped", 5134), ("capped_cusum", 5576)): self.assertEqual(json.loads((ROOT / "results/v6_1/eval/parity.json").read_text())["runs"]["as shipped"]["notices, one per 24 hours"][m]["against_the_saved_alarm_file"], dict(same=n, runner=n, saved=n))


class Gaps(unittest.TestCase):
    def daily(self, *parts): v = np.concatenate([np.full(n, x) for x, n in parts]); return pd.DataFrame({0: v}, index=pd.date_range("2022-01-01", periods=len(v)).date)

    def test_two_short_runs_across_45_missing_days_are_not_one_loss(self):
        r = self.daily((1., 20), (.83, 4), (np.nan, 45), (.83, 4), (1., 20)); old = G.ca_episodes(r); self.assertEqual((len(old), old.days[0]), (1, 8)); self.assertEqual(len(G.gap_episodes(r)), 0)

    def test_two_missing_days_do_not_break_a_run_and_three_do(self):
        for gap, want in ((2, [(12, 2)]), (3, [])): e = G.gap_episodes(self.daily((1., 10), (.83, 6), (np.nan, gap), (.83, 6), (1., 10))); self.assertEqual(list(zip(e.days, e.missing)), want)
        self.assertEqual(len(G.gap_episodes(self.daily((1., 10), (.83, 6), (np.nan, 9), (.83, 6), (1., 10)), None)), 1)

    def test_a_piece_that_starts_low_has_no_dated_start_and_ends_are_marked(self):
        e = G.gap_episodes(self.daily((1., 10), (.83, 10), (np.nan, 5), (.83, 20), (1., 5), (np.nan, 1), (.83, 9))); self.assertEqual(e.ended.tolist(), ["unknown: missing days follow", "unknown: the record ends"]); self.assertEqual(e.start_uncertain_days.tolist(), [0, 1]); self.assertEqual(G.gap_episodes(self.daily((1., 5), (.83, 9), (1., 5))).ended.tolist(), ["seen"])

    def test_the_frozen_label_is_unchanged_without_gaps(self):
        r = self.daily((1., 9), (.83, 12), (1., 9)); a, b = G.ca_episodes(r).iloc[0], G.gap_episodes(r).iloc[0]; self.assertEqual((a.days, pd.Timestamp(a.start), pd.Timestamp(a.end), a.level), (b.days, b.start, b.end, b.level)); self.assertEqual(G.blind_tail(r, pd.Timestamp("2022-01-01"), pd.Timestamp("2022-12-31")), 7)

    def test_a_missing_day_is_unknown_even_inside_a_loss(self):
        r = self.daily((1., 5), (.83, 5), (np.nan, 2), (.83, 5), (1., 5)); e = [dict(e, unit=e["circuit"]) for e in G.gap_episodes(r).to_dict("records")]; a, b = pd.Timestamp("2022-01-01"), pd.Timestamp("2022-01-31"); n = lambda K: K[0].value_counts().to_dict(); self.assertEqual(n(M.day_kind(r, e, a, b)), dict(loss=12, healthy=10)); self.assertEqual(n(G.gap_days(r, e, a, b)), dict(loss=10, healthy=10, unknown=2))

    def test_the_saved_sensitivity_fits_its_rule_and_healthy_days_did_not_move(self):
        r, g = (json.loads((ROOT / "results/v6_1/eval" / f).read_text()) for f in ("gap_rule.json", "gaps.json")); self.assertEqual((r["missing_days_that_break_a_run"], g["rule"]), (G.GAP, r))
        for x in (g["gap_aware"], *g["other_limits"].values()): self.assertEqual((x["days"]["healthy"], sum(x["days"].values())), (17093, 21024)); self.assertEqual(x["methods"]["rule"]["false_alarms"], 22)
        self.assertEqual(g["why_441_became_497"]["five_sixths_only"], 441); self.assertEqual(sum(g["why_441_became_497"]["parts"].values()), 497)


class Bench(unittest.TestCase):
    def setUp(self): t = tempfile.TemporaryDirectory(prefix="v6_"); self.addCleanup(t.cleanup); self.t = pathlib.Path(t.name)

    def test_every_word_is_compared_except_the_declared_places(self):
        d = V.differ
        for k in ("share", "shade", "shading", "share_clear", "cleared_utc", "seconds_to_alarm", "fingerprint_note", "sha256"): self.assertEqual(len(d({k: .1}, {k: .9})), 1, k)
        a, b = (dict(sources=dict(rows=[["f", h]], head=["File"])) for h in "12"); skip = V.PROVENANCE[V.A + "summary.json"]; self.assertEqual(d(a, b, skip=skip), []); self.assertEqual(len(d(a, b)), 1); b["sources"]["rows"][0][0] = "g"; self.assertEqual(len(d(a, b, skip=skip)), 1); self.assertFalse(V.fits("/sources/rows/x/1", skip))

    def test_sees_real_changes_and_ignores_blanks_and_order(self):
        n = float("nan"); self.assertEqual(V.differ(dict(a=[1, n, "x"]), dict(a=[1.0, n, "x"])), [])
        for a, b in ((dict(a=1.0), dict(a=1.001)), (dict(a=n), dict(a=0.0)), (dict(a=19), dict(a=18)), (dict(a=1), dict()), (dict(a=[1]), dict(a=[1, 2])), (dict(a="tie"), dict(a="win")), (dict(a=True), dict(a=1.0))): self.assertEqual(len(V.differ(a, b)), 1, (a, b))
        t = self.t; x = pd.DataFrame(dict(m=["a", "b"], v=[1.0, 2.0])); x.to_parquet(t / "a.parquet"); x[::-1].to_parquet(t / "b.parquet"); x.assign(v=[1.0, 2.1]).to_parquet(t / "c.parquet"); x[["m"]].to_parquet(t / "d.parquet"); c = lambda a, b: V.compare(t / a, t / b)
        self.assertEqual(c("a.parquet", "b.parquet"), []); self.assertTrue(c("a.parquet", "c.parquet")); self.assertTrue(c("a.parquet", "d.parquet")); self.assertEqual(c("a.parquet", "gone.parquet"), ["not rebuilt"]); (t / "a.csv").write_text("1"); (t / "b.csv").write_text("2"); self.assertEqual(c("a.csv", "b.csv"), ["bytes differ"])

    def test_a_moved_time_is_seen(self):
        """Fresh review 4: one part in a million of a unix time is 25 minutes."""
        t = self.t; x = pd.DataFrame(dict(t=[1.6e9, 1.61e9], n=[1600000000, 1610000000])); x.to_parquet(t / "a.parquet")
        for c in ("t", "n"): x.assign(**{c: x[c] + 300}).to_parquet(t / "b.parquet"); self.assertTrue(V.compare(t / "a.parquet", t / "b.parquet"), c)
        self.assertEqual(len(V.differ(dict(t=1.6e9), dict(t=1.6e9 + 300))), 1); self.assertEqual(V.differ(dict(v=1e4), dict(v=1e4 + 1e-3)), []); inf = float("inf"); self.assertEqual(V.differ(dict(v=inf), dict(v=inf)), []); self.assertEqual(len(V.differ(dict(v=inf), dict(v=5.))), 1)

    def test_models_are_compared_by_what_they_predict(self):
        import joblib; from sklearn.linear_model import LogisticRegression; X = np.random.default_rng(0).normal(size=(200, 3)); y = X[:, 0] > 0
        for k, c in enumerate((1, 1, .01)): joblib.dump(dict(models=dict(a=LogisticRegression(C=c).fit(X, y)), rows=200), self.t / f"{k}.joblib")
        self.assertEqual(V.compare(self.t / "0.joblib", self.t / "1.joblib"), []); self.assertTrue(V.compare(self.t / "0.joblib", self.t / "2.joblib"))

    def test_missing_extra_and_dated_files(self):
        (self.t / "out").mkdir(); steps = [V.step("a", makes="out/a.json out/b.json")]; put = lambda *f: [(self.t / "out" / x).write_text("{}") for x in f]; inv = lambda: V.inventory(self.t, steps, {"out/dated.json": "by hand"}, ("out",)); put("a.json", "stray.json"); x = inv(); self.assertEqual([w.split()[:2] for w in x], [["MISSING", "out/b.json"], ["MISSING", "out/dated.json"], ["EXTRA", "out/stray.json:"]]); self.assertIn("by hand", x[1])
        (self.t / "out/stray.json").unlink(); put("b.json", "dated.json"); self.assertEqual(inv(), [])

    def test_the_declared_list_is_the_saved_list(self):
        self.assertEqual([x for x in V.inventory(ROOT) if "amendment_lock" not in x], []); names = {s["name"] for s in V.STEPS}; self.assertEqual([s["name"] for s in V.STEPS if set(s["needs"]) - names], [])

    def test_a_stale_summary_is_named(self):
        p = self.t / V.A / "summary.json"; p.parent.mkdir(parents=True); (self.t / "x.json").write_text("1"); row = lambda f, h: p.write_text(json.dumps(dict(sources=dict(rows=[[f, h]])))); go = lambda: " ".join(V.provenance(self.t)); row("x.json", V.hashlib.sha256(b"1").hexdigest()[:12]); self.assertEqual(go(), ""); row("x.json", "0" * 12); self.assertIn("STALE", go()); row("y.json", "0"); self.assertIn("GONE", go()); row("x.json", ""); self.assertIn("STALE", go())

    def test_steps_wait_for_what_they_need_and_failures_stop_everything(self):
        s = V.step; go = lambda steps: V.run(steps, self.t, self.t, cores=4, command=lambda x: ["sh", "-c", x])
        with contextlib.redirect_stdout(io.StringIO()):
            go([s("cat one > two", "one", "two", name="two"), s("sleep .3; echo 1 > one", "", "one", name="one")]); self.assertEqual((self.t / "two").read_text(), "1\n"); os.utime(self.t / "one", (1, 1))
            for why, steps in (("did not write one", [s("true", makes="one")]), ("did not write never", [s("true", makes="never")]), ("failed", [s("echo bad; exit 3")]), ("circle", [s("a", "b"), s("b", "a")]), ("needs nobody", [s("a", "nobody")]), ("one name", [s("a"), s("a")])):
                with self.subTest(why), self.assertRaises(SystemExit) as e: go(steps)
                self.assertIn(why, str(e.exception))


if __name__ == "__main__": unittest.main()
