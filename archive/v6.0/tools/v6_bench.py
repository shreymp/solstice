"""Rebuild the v6 development benchmark in a throwaway copy and compare it with the saved results. The project itself is never written.
Run: npm run bench:v6   (about half an hour, 9 GB of disk unless the disk supports clones). Exits 1 if any saved number moved.
The reviewer's own results (results/v6/challenge) are read, not rebuilt: docs/V6_CHALLENGE.md has their commands, and a test rescores the change detector that ties v6.
It reproduces DEVELOPMENT results. The blind test is separate: tools/v6_blind_runner.py."""
import json, math, pathlib, shutil, subprocess, sys, tempfile, time
import pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]
PY = lambda s: [".venv/bin/python", *(["science/v6/" + s.split()[0], *s.split()[1:]])]
# Each group starts when the one before it is finished. Steps in a group do not read each other's output.
GROUPS = [["data_register.py"],
          ["physics_tests.py", "vis_labels.py", *(f"detect_features.py {' '.join(map(str, range(k, 24, 4)))}" for k in range(4))],
          ["detect_rules.py", "heat_trace.py"], ["detect_model.py"], ["detect_decide.py", "detect_light.py"], ["vis_labels.py model_c"], ["vis_table.py"], ["vis_model.py"], ["recover_run.py"],
          ["eval_audit.py prepare"], ["node tools/v6_repro.mjs"], ["eval_audit.py score"], ["eval_score.py california at005 tuned shipped utfpr recovery"], ["cases_export.py"], ["node tools/v6_export.mjs"]]
KEEP = {"results/v6/visibility/plan.json", "results/v6/visibility/plan_amendments.json", "results/v6/eval/protocol_lock.json", "results/v6/eval/site_screen.json", "results/v6/data/provenance.json"}      # dated records, written once, never rebuilt
FILES = [p for d in ("results/v6", "app/data/v6") for p in sorted((ROOT / d).rglob("*")) if p.suffix in (".json", ".parquet") and "rehearsal" not in p.parts and "challenge" not in p.parts and str(p.relative_to(ROOT)) not in KEEP]


def differ(a, b, at=""):
    """Paths where two saved results disagree by more than one part in a million. Times of writing and file hashes are not results."""
    if at.startswith("/sources/"): return []          # the app's table of file hashes: same numbers saved in another order hash differently
    if any(w in at.rsplit("/", 1)[-1].lower() for w in ("utc", "sha", "fingerprint", "seconds_to")): return []
    if isinstance(a, dict) and isinstance(b, dict): return [x for k in sorted(set(a) | set(b), key=str) for x in (differ(a[k], b[k], f"{at}/{k}") if k in a and k in b else [f"{at}/{k} only on one side"])]
    if isinstance(a, list) and isinstance(b, list): return [x for i, (p, q) in enumerate(zip(a, b)) for x in differ(p, q, f"{at}/{i}")] if len(a) == len(b) else [f"{at} length {len(a)} -> {len(b)}"]
    if a != a and b != b: return []                   # both "not a number"
    if isinstance(a, float) or isinstance(b, float): return [] if isinstance(a, (int, float)) and isinstance(b, (int, float)) and math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-6) else [f"{at} {a} -> {b}"]
    return [] if a == b else [f"{at} {str(a)[:60]} -> {str(b)[:60]}"]


def compare(old, new):
    if not new.exists(): return ["not rebuilt"]
    if old.suffix == ".json": return differ(json.loads(old.read_text()), json.loads(new.read_text()))
    rows = lambda p: (d := pd.read_parquet(p)).sort_values(list(d.columns), kind="stable").reset_index()[list(d.columns)]      # scripts append to the alarm file, so the order of rows depends on which ran last
    try: pd.testing.assert_frame_equal(rows(old), rows(new), rtol=1e-6, atol=1e-6); return []
    except AssertionError as e: return [str(e).replace("\n", " ")[:200]]


def main():
    copy = pathlib.Path(tempfile.mkdtemp(prefix="cloudprobe-v6-")) / "copy"; t0 = time.time(); print("copy:", copy, flush=True)
    if subprocess.run(["cp", "-Rc", ROOT, copy], stderr=subprocess.DEVNULL).returncode: shutil.rmtree(copy, True); shutil.copytree(ROOT, copy, symlinks=True)      # -c is an instant clone on a Mac
    for p in FILES: (copy / p.relative_to(ROOT)).unlink()
    shutil.rmtree(copy / "data/work/v6"); (copy / "data/work/v6").mkdir()
    for g in GROUPS:
        run = [(s, open(copy.parent / f"{i}.log", "w+")) for i, s in enumerate(g)]; ps = [(s, f, subprocess.Popen(s.split() if s.startswith("node") else PY(s), cwd=copy, stdout=f, stderr=f)) for s, f in run]
        for s, f, p in ps:
            if p.wait(): [q.kill() for _, _, q in ps]; f.seek(0); sys.exit(f"{s} failed:\n{f.read()[-3000:]}")
        print(f"{(time.time() - t0) / 60:5.1f} min  {' | '.join(g)}", flush=True)
    bad = {str(p.relative_to(ROOT)): d for p in FILES if (d := compare(p, copy / p.relative_to(ROOT)))}
    for f, d in bad.items(): print(f"MOVED {f}: {len(d)} differences, first: {d[:3]}")
    print(f"{len(FILES) - len(bad)} of {len(FILES)} result files reproduced in {(time.time() - t0) / 60:.0f} minutes"); shutil.rmtree(copy.parent) if not bad else print("kept for inspection:", copy); return bool(bad)


if __name__ == "__main__": sys.exit(main())
