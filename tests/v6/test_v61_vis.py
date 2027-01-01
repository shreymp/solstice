"""v6.1 visibility: a label may use earlier readings only, severity uses only the past, and a map says zero, too few and out of scope apart."""
import json, pathlib, sys, unittest
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / "science/v6"), str(ROOT / "science")]
import vis_labels as V, vis_model as M, vis_plan as Plan, vis_table as T   # noqa: E402

read = lambda p: json.loads((ROOT / p).read_text())
BEFORE = {"score|all levels": (57878, (40106, 38234), (37359, 35067)), "score|5/6": (53089, (37165, 35449), (34562, 32436))}      # rows, ordinary, v5 rule: first v6, then labels only. Found again by the lead with other code

FLAGS = ["conventional", "evidence", "stop"]


def stream(y, ref=.6, lo=.55): return pd.DataFrame(dict(y=np.asarray(y, float), ref=ref, lo=lo))


class Online(unittest.TestCase):
    def test_a_run_never_reaches_back(self):
        low, ok = .4, .6
        for n in (1, 2, 3, 5):
            f = V.rules(stream([ok] + [low] * n)); want = [False] * min(3, n + 1) + [True] * max(0, n - 2)
            for c in ("conventional", "evidence"): self.assertEqual(f[c].tolist(), want, (c, n))

    def test_a_stop_is_known_only_at_its_third_reading(self):
        self.assertEqual(V.rules(stream([.6, 0, 0, 0, 0])).stop.tolist(), [False, False, False, True, True])

    def test_a_missing_reading_breaks_the_run(self):
        self.assertEqual(V.rules(stream([.4, .4, np.nan, .4, .4, .4])).conventional.tolist(), [False] * 5 + [True])
        f = stream([.4] * 6); f.loc[2, "ref"] = np.nan; self.assertEqual(V.rules(f).conventional.tolist(), [False] * 5 + [True])

    def test_no_later_reading_moves_a_label_or_a_severity(self):
        r = np.random.default_rng(0); n = 6 * 288; day = np.repeat(np.arange(6), 288); y = np.where(r.random(n) < .5, .45, .6); y[r.random(n) < .05] = np.nan; y[700:720] = 0
        go = lambda y: (lambda f: f.assign(seen=V.seen(f, day)))(V.rules(stream(y))); a = go(y); low = np.isfinite(y) & (y < .5); first = np.flatnonzero(low[1:] & ~low[:-1])[::40] + 2      # cut right after the first reading of a run
        for cut in first:
            for later in (.45, .6, 0, np.nan): z = y.copy(); z[cut:] = later; pd.testing.assert_frame_equal(a.loc[: cut - 1, FLAGS + ["seen"]], go(z).loc[: cut - 1, FLAGS + ["seen"]])


class Rebuilt(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.L = pd.read_parquet(ROOT / "data/work/v6_1/vis/loss.parquet")

    def test_the_first_labels_are_still_there_under_their_own_names(self):
        a, b = pd.read_parquet(ROOT / "data/work/v6/vis/loss.parquet"), self.L[~self.L.stop_retro].reset_index(drop=True); names = {"conventional": "conventional_retro", "evidence": "evidence_retro"}
        for c in a.columns.drop("seen"): pd.testing.assert_series_equal(a[c], b[names.get(c, c)], check_names=False, check_exact=True)

    def test_the_two_steps_are_counted_apart(self):
        S = read("results/v6_1/visibility/labels.json")["online_correction"]; self.assertEqual(V.steps(self.L), S)
        for k, (n, o, e) in BEFORE.items():
            self.assertEqual((S[k]["rows"]["first_v6"], S[k]["rows"]["1_labels_only"]), (n, n))
            for r, want in (("conventional", o), ("evidence", e)): self.assertEqual((S[k][r]["first_v6"], S[k][r]["1_labels_only"]), want, (k, r))
            self.assertGreater(S[k]["rows"]["2_labels_and_stop_mask"], n)

    def test_online_flags_are_part_of_the_old_ones(self):
        for c in ("conventional", "evidence"): self.assertFalse((self.L[c] & ~self.L[f"{c}_retro"]).any())


class Folds(unittest.TestCase):
    def test_a_fold_file_holds_only_counts_made_without_its_inverters(self):
        m, f = read("app/data/v6_1/visibility.json"), read("results/v6_1/visibility/folds.json"); L = T.load()[0]; L = L[(L.source == "ca_2107") & (L.period == "fit") & (L.level == "5/6")]; lists = 0
        for k in "0123":
            d = L[L.unit % 4 != int(k)]; want = dict(rows=T.table(d), model_c=T.table(d, f"v6_rule{k}"), by_severity_seen=T.table(d, by=("light_bin", "output_bin", "seen_bin")))
            for key, v in f[k].items():
                if isinstance(v, list): lists += 1; self.assertNotEqual(v, m[key], f"fold {k} repeats the full map's {key}"); self.assertEqual([(r["n_intervals"], r["fired"], r["n_devices"]) for r in v], [(r["n_intervals"], r["fired"], r["n_devices"]) for r in want[key]], (k, key))
        self.assertEqual(lists, 12)


class Scope(unittest.TestCase):
    def setUp(self): self.m = read("app/data/v6_1/visibility.json")

    def test_every_cell_says_what_it_is(self):
        edge = self.m["bins"]["output"]
        for key, rule in (("conventional", "conventional"), ("model_c", "model_c"), ("shipped", "model_c")):
            lo, hi = self.m["limits"][rule]
            for r in self.m[key]:
                a, b = edge[r["output_bin"]], edge[r["output_bin"] + 1]; self.assertTrue(b <= lo or a >= lo, "a limit falls inside a cell"); self.assertTrue(not hi or b <= hi or a >= hi, "a limit falls inside a cell"); off = b <= lo or bool(hi and a >= hi)
                self.assertEqual(r["status"], "out_of_scope" if off else "too_few" if not r["supported"] else "zero" if r["share"] == 0 else "counted")
                if off: self.assertEqual(r["fired"], 0, "an alarm fired where it is switched off")
            c = self.m["coverage"][key]; self.assertEqual(sum(c["cells"].values()), (len(edge) - 1) * (len(self.m["bins"]["light"]) - 1)); v = [r["share"] for r in self.m[key] if r["status"] in ("counted", "zero")]; self.assertEqual((c["lowest_in_scope"], c["highest_in_scope"]), (min(v), max(v)))

    def test_a_zero_in_scope_is_a_zero_and_sets_the_low_end(self):
        n = np.arange(2400); d = pd.DataFrame(dict(unit=n % 6, day=(n // 100 % 12).astype(str), outage="a", ref=np.repeat([.6, .4], 1200), light=.9, seen=np.nan, missing=False, conventional=np.repeat([True, False], 1200))); t = T.table(T.add_bins(d))
        self.assertEqual([r["status"] for r in t], ["zero", "counted"]); self.assertEqual((T.coverage(t, "conventional")["lowest_in_scope"], T.coverage(t, "conventional")["highest_in_scope"]), (0, 1))

    def test_new_cells_add_up_to_the_old_ones(self):
        new, old = self.m["bins"]["output"], Plan.PLAN["bins"]["output"]; L = T.load()[0]; L = L[(L.source == "ca_2107") & (L.period == "fit") & (L.level == "5/6") & ~L.stop_retro]; was = {(r["light_bin"], r["output_bin"]): r["n_intervals"] for r in read("app/data/v6/visibility.json")["rows"] if r["type"] == "string_loss"}
        L = L[~L.missing & (L.light_bin >= 0)]; now = L.groupby([L.light_bin, T.bin_of(np.maximum(L.ref, 0), old)]).size(); self.assertEqual({(int(a), int(b)): int(n) for (a, b), n in now.items()}, was); self.assertTrue(set(old) <= set(new))

    def test_the_shipped_map_uses_the_apps_own_limit(self):
        s = read("app/data/v6_1/detector.json")["neighbour"]["points"]["fa0.01"]; self.assertEqual((s["window"], s["threshold"]), (72, .097905)); from detect_features import ca, neighbour
        L = T.load()[0]; q = L[(L.source == "ca_2107") & (L.unit == 9)]; x = neighbour(ca(9)); on = x.index[x.med72 >= s["threshold"]]; self.assertTrue((pd.to_datetime(q.t, format="ISO8601", utc=True).isin(on) == q.v6_shipped).all()); self.assertFalse((q.v6_shipped & ~q.v6_judged).any())

    def test_the_amendment_is_dated_and_says_it_came_after(self):
        import hashlib; a = read("results/v6_1/visibility/plan_amendment_v6_1.json"); self.assertEqual(a["sha256"], hashlib.sha256(json.dumps(Plan.V61, sort_keys=True).encode()).hexdigest()); self.assertIn("had been seen", a["amendment"]["after"]); self.assertGreater(a["written"], read("results/v6/visibility/plan_amendments.json")["written"])


class Clean(unittest.TestCase):
    def test_model_b_reaches_no_clean_input(self):
        n = 400; r = np.random.default_rng(2); d = T.add_bins(pd.DataFrame(dict(ref=r.random(n), light=r.random(n), spread=.01, sd30=.01, rng30=.02, seen=np.where(r.random(n) < .5, .17, np.nan), seen_b=.2, lo=.5, hi=.6)))
        for y in M.CLEAN: a, b = (M.features(x, y)[[*M.FEATS, *M.CELL, "shows"]] for x in (d, d.assign(lo=r.random(n), hi=r.random(n), seen_b=r.random(n)))); pd.testing.assert_frame_equal(a, b)
        self.assertFalse({"half", "margin", "lo", "hi", "seen_b"} & set(M.FEATS)); R = read("results/v6_1/visibility/model_d.json"); self.assertEqual({y: v["exploratory"] for y, v in R.items()}, dict(conventional=False, model_c=False, evidence=True))

    def test_the_saved_model_names_its_targets(self):
        import joblib; m = joblib.load(ROOT / "models/v6_1/vis_model_d.joblib"); self.assertEqual(set(m["targets"]), {"conventional", "v6_shipped"}); self.assertEqual(m["features"], M.FEATS)


class Decide(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.R = read("results/v6_1/visibility/map_decisions.json")

    def test_no_share_reads_the_target_after_the_clearing(self):
        import map_decide as D; fit = D.fitted(); r = np.random.default_rng(3)
        for e in [x for x in D.cases() if x["set"] == "alerts"][::7]:
            f = V.saved("ca_2107", e["unit"]); g = f.copy(); late = g.index >= D.time(e["clear"]); n = int(late.sum())
            for c in ("y", "loss", "seen", "seen_b"): g.loc[late, c] = r.random(n)
            for c in ("conventional", "stop", "evidence", "missing"): g.loc[late, c] = r.random(n) < .5
            self.assertEqual(D.shares(f, e, fit), D.shares(g, e, fit), e["id"])

    def test_every_arm_sees_the_same_alerts_and_the_later_set_is_later(self):
        X = pd.DataFrame(self.R["cases"]); self.assertEqual(set(X.groupby("id").arm.nunique()), {5}); a = X[X.set == "alerts"]; self.assertEqual(a.id.nunique(), 30); self.assertTrue((X.fold == X.unit % 4).all())
        import map_decide as D; self.assertTrue(all(D.time(e["first_stop"]) >= V.CUT for e in D.cases() if e["later"])); self.assertTrue((X[X.arm == "no map"].vetoed == 0).all()); self.assertIn("decision benefit not shown", self.R["answer"])

    def test_the_counts_come_from_the_cases(self):
        X = pd.DataFrame(self.R["cases"]); X = X[(X.set == "alerts") & X.later].pivot(index="id", columns="arm", values="action")
        for a, t in self.R["sets"]["alerts after June 2021 began"]["against_no_map"].items(): self.assertEqual(t["all"]["decisions_changed"], int((X[a] != X["no map"]).sum()))

    def test_it_says_when_no_window_could_have_mattered(self):
        X = pd.DataFrame(self.R["cases"]); X = X[X.arm == "no map"]; early = [not w or i < w[0] + 1 for w, i in zip(X.windows, X["index"])]
        for name, q in (("alerts after June 2021 began", (X.set == "alerts") & X.later), ("register losses after June 2021 began", (X.set == "register losses") & X.later)): r = self.R["sets"][name]["reach"]; self.assertEqual(r["decided_before_the_first_window_ended"], int(np.array(early)[q].sum())); self.assertEqual(r["decided_before_the_first_window_ended"] + r["could_have_used_a_window"], int(q.sum()))


class Compared(unittest.TestCase):
    def test_the_guard_is_compared_at_one_window_length(self):
        g = read("results/v6_1/visibility/guard.json"); self.assertTrue(all(a.split(", ")[1] == b.split(", ")[1] for a, b in (k.split(" minus ") for k in g["score_period_post_hoc"]["paired"])))
        old = read("results/v6_1/detect/rules_ca_fit.json"); same = lambda k, m: self.assertEqual({q: g["fit_period"][k][q] for q in ("false_alarms", "median_delay_h", "mean_capped_h")}, {q: old[m]["fa0.01"][q] for q in ("false_alarms", "median_delay_h", "mean_capped_h")})
        same("spread_guard, 36 readings", "median36"); same("no_guard, 36 readings", "median36_no_spread_guard"); same("spread_guard, 72 readings", "median72")

    def test_every_number_in_the_table_is_still_where_it_says(self):
        import map_comparisons as K; self.assertEqual(json.loads(json.dumps(K.rows())), read("results/v6_1/visibility/comparisons.json")["rows"]); names = " ".join(r["comparison"] for r in K.rows())
        for w in ("Accept at the clearing", "Bright light", "Same sun", "Historical matching", "Fixed band", "v5", "W1", "W2", "W3", "W5", "W7", "Capped change detector", "Part removed", "HeatTrace", "PVPRO", "FAILED"): self.assertIn(w, names)


if __name__ == "__main__": unittest.main()
