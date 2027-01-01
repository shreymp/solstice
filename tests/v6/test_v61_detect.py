"""Audit item 4 in Python: same answers as the browser on the audit's own cases. The browser half is tests/v6_1_detect.test.js."""
import json, pathlib, subprocess, sys, unittest, warnings
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / "science/v6"), str(ROOT / "science")]; warnings.filterwarnings("ignore")
import detect_decide as DD                                                                       # noqa: E402
SP = json.loads(DD.SPEC.read_text()); E4 = ("v", "i", "v_ref", "i_ref")
JS = "import{readFileSync as r}from'fs';const{detect}=await import(process.argv[1]);const[s,c]=JSON.parse(r(0));console.log(JSON.stringify(c.map(x=>detect(x,s))))"


def plain(n=200, **o):
    s = dict(step=300, t=[1.6e9 + 300 * k for k in range(n)], y=[.38] * n, ref=[.5] * n, spread=[0.] * n, light=[1.] * n, v=None, i=None, v_ref=None, i_ref=None, el=[55.] * n); s.update(o); return s


class Parity(unittest.TestCase):
    def test_edge_cases_match_the_browser(self):
        a = json.loads((ROOT / "app/data/v6_1/cases/a.json").read_text()); a["t"] = [a["t0"] + k * a["step"] for k in range(len(a["y"]))]; n = len(a["t"]); C = {}
        C["last value only"] = dict(a, **{c: [None] * (n - 1) + [a[c][-1]] for c in E4}); C["declared, empty"] = dict(a, **{c: [None] * n for c in E4}); C["whole"] = a
        s = plain(); s["y"][199] = None; C["last row missing"] = s; s = plain(); s["y"][100:180] = [None] * 80; C["gap"] = s; C["empty"] = plain(40, y=[None] * 40); C["night"] = plain(200, ref=[.5] * 190 + [.01] * 10, el=[55.] * 190 + [-10.] * 10); C["levels"] = plain(200, ref=[.3 + .001 * k for k in range(200)], y=[.8 * (.3 + .001 * k) for k in range(200)])
        for q in (40, 200): C[f"stop {q}"] = plain(200, y=[.5] * q + [0.] * (200 - q))
        r = subprocess.run(["node", "--input-type=module", "-e", JS, str((ROOT / "app/src/v6/lib/detect.js").as_uri())], input=json.dumps([SP, list(C.values())]), capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr)
        for (k, z), js in zip(C.items(), json.loads(r.stdout)):
            py = json.loads(json.dumps(DD.detect(z, SP)))
            for f in ("alarms", "state", "stops", "stage", "evidence", "hypotheses"): self.assertEqual(py[f], js[f], f"{k}: {f}")
            self.assertEqual([p["state"] for p in py["points"]], [p["state"] for p in js["points"]], k); np.testing.assert_allclose([p["score"] if p["score"] is not None else np.nan for p in py["points"]], [p["score"] if p["score"] is not None else np.nan for p in js["points"]], atol=1e-9, err_msg=k)


class Rearm(unittest.TestCase):
    def test_missing_time_is_not_quiet_time(self):
        import detect_rules as R
        t = np.arange(100) * 10.; hot = np.zeros(100, bool); hot[[0, 60]] = True; j = np.ones(100, bool); self.assertEqual(list(R.rearm(t, hot, j)), [0, 60]); j[3:59] = False; self.assertEqual(list(R.rearm(t, hot, j)), [0])


if __name__ == "__main__": unittest.main()
