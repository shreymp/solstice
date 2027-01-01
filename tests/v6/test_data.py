"""v6 data checks: labels join the right device and day, labels cannot reach stream(), checksums hold, splits do not overlap.  .venv/bin/python -m unittest tests/v6/test_data.py"""
import hashlib, json, pathlib, sys, unittest
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / "science/v6"), str(ROOT / "science")]
import common as C
from data_register import ended_by, outage

REG = json.loads((ROOT / "results/v6_1/data/episodes.json").read_text()); E = pd.DataFrame(REG["episodes"]); LA = "America/Los_Angeles"


class Labels(unittest.TestCase):
    def test_required_fields_and_unique_ids(self):
        for e in REG["episodes"]: self.assertLessEqual({"id", "source", "unit", "type", "evidence", "onset_known", "start", "end", "group", "block", "split"}, set(e))
        self.assertTrue(E.id.is_unique); self.assertLessEqual(set(E.evidence), {"documented_defect", "controlled_intervention", "inferred_electrical", "environmental_shading", "confirmed_restoration", "unknown", "simulation"})
        self.assertEqual(int((E.source == "md_canopy").sum()), 348); self.assertEqual(int((E.source == "utfpr").sum()), 32)

    def test_unit_is_zero_based(self):
        for src, tag in (("ca_2107", "inv"), ("md_ground", ":c")):
            for e in E[E.source == src].itertuples(): self.assertEqual(int(e.id.split(tag)[1].split(":")[0]) - 1, e.unit)

    def test_california_loss_joins_the_right_inverter_and_days(self):
        """AC power, which made no label, must also be about a sixth low on that inverter and not on the next one."""
        P = C.site("ca_2107")[0]; X = P.to_numpy(float); m = np.nanmedian(X, 1); drop, near = [], []
        for e in E[(E.source == "ca_2107") & (E.level == "5/6") & (E.type == "string_loss")].itertuples():
            k = (P.index >= e.start) & (P.index < e.end) & (m > .2); drop.append(np.nanmedian(X[k, e.unit] / m[k])); near.append(np.nanmedian(X[k, (e.unit + 1) % 24] / m[k]))
        self.assertLess(max(drop), .90); self.assertGreater(np.median(near), .95)

    def test_day_status_agrees_with_episodes(self):
        s = pd.read_parquet(ROOT / "results/v6_1/data/ca_day_status.parquet"); self.assertEqual(set(s.device), set(range(24))); self.assertTrue(s[s.status == "healthy"].ratio.between(.96, 1.04).all())
        for e in E[(E.source == "ca_2107") & (E.type == "string_loss")].itertuples():
            a, b = (pd.Timestamp(t).tz_convert(LA) for t in (e.start, e.end)); self.assertEqual((a.hour, b.hour), (0, 0)); w = s[(s.device == e.unit) & (s.day >= a.date()) & (s.day < b.date())]; self.assertNotIn("healthy", set(w.status))

    def test_utfpr_trial_is_on_the_string_named(self):
        for e in E[(E.source == "utfpr") & (E.type == "open_circuit")].itertuples():
            f = C.stream("utfpr", int(e.unit)).loc[int(e.start) + 30:int(e.end) - 30]; self.assertLess(f.i.median(), .2); self.assertGreater(f.i_ref.median(), 5)

    def test_controls_touch_no_label(self):
        a, b = REG["cases"]; lab = C.utfpr_raw().f_nv.to_numpy(); c = a["control"]; self.assertEqual(c["end"] - c["start"], a["end"] - a["start"]); self.assertEqual(lab[c["start"] - 600:c["end"] + 600].max(), 0)
        for e in E[(E.source == "ca_2107") & (E.unit == b["unit"]) & (E.type == "string_loss")].itertuples(): self.assertFalse(pd.Timestamp(e.start) < pd.Timestamp(b["control"]["end"]) and pd.Timestamp(b["control"]["start"]) < pd.Timestamp(e.end))

    def test_outage_and_ending_on_a_small_series(self):
        s = pd.Series([1, 1, 1, .84, .84, .92, 1, 1, 1, .84], pd.date_range("2020-01-01", periods=10).date); self.assertIn("after 1 unsettled day", ended_by(s, 4)); self.assertEqual(outage(s, s.index[4]), "2020-01-03"); self.assertEqual(outage(s, s.index[9]), "2020-01-09")


class Leaks(unittest.TestCase):
    def test_stream_ignores_label_channels(self):
        rng = np.random.default_rng(1); d = C.site("ca_2107")[4]; a = C.stream("ca_2107", 3); keep = {c: d[c].copy() for c in d if c.startswith("idc")}
        try:
            for c in keep: d[c] = rng.random(len(d))
            pd.testing.assert_frame_equal(a, C.stream("ca_2107", 3))
        finally:
            for c, v in keep.items(): d[c] = v
        a = C.stream("utfpr", 1); r = C._C["utfpr_raw"]; keep = r.f_nv.copy()
        try: r["f_nv"] = rng.integers(0, 5, len(r)); pd.testing.assert_frame_equal(a, C.stream("utfpr", 1))
        finally: r["f_nv"] = keep


class Provenance(unittest.TestCase):
    def test_new_files_match_their_checksums(self):
        m = json.loads((C.RAW / "manifest.json").read_text()); on_disk = {str(p.relative_to(C.RAW)) for p in C.RAW.rglob("*") if p.is_file() and p.name not in ("manifest.json", ".DS_Store")}; self.assertEqual(set(m), on_disk)
        for k, v in m.items(): self.assertEqual(hashlib.sha256((C.RAW / k).read_bytes()).hexdigest(), v["sha256"], k)

    def test_every_source_has_files_and_a_licence(self):
        for k, v in json.loads((ROOT / "results/v6/data/provenance.json").read_text())["sources"].items(): self.assertTrue(v["files"], k); self.assertTrue(all(f["license"] and len(f["sha256"]) == 64 for f in v["files"].values()), k)


class Splits(unittest.TestCase):
    def test_california_fit_and_score_do_not_overlap(self):
        c = E[E.source == "ca_2107"]; self.assertLessEqual(pd.to_datetime(c[c.split == "fit"].end).max(), pd.Timestamp("2021-06-01", tz=LA)); self.assertGreaterEqual(pd.to_datetime(c[c.split == "score"].start).min(), C.CA_T0); self.assertTrue((c.fold == c.unit % 4).all())
        g = c[c.type == "string_loss"].groupby("outage").split.nunique(); self.assertEqual(int(g.max()), 1, "one outage may not sit on both sides of the cut")

    def test_utfpr_trials_stay_inside_one_day(self):
        f = C.stream("utfpr", 1)
        for e in E[E.source == "utfpr"].itertuples(): self.assertEqual({f"day{int(d)}" for d in f.day.loc[int(e.start):int(e.end)].unique()}, {e.split})


if __name__ == "__main__": unittest.main()
