"""Rebuild the v6 development benchmark in a throwaway copy and compare it with the saved results. The project itself is never written.
Run: npm run bench:v6   (9 GB of disk unless the disk supports clones). Exits 1 if a file is missing, extra or stale, or if any saved number moved.
STEPS below is the whole list: what runs, what it waits for, and every file it makes. A file under DIRS that no step makes and DATED does not name is an error. To add a step, add one line.
Three separate answers: the file list, the numbers (model files by what they predict), and the provenance (recorded fingerprints against the files they name).
It rebuilds the reviewer's own checks too (results/v6_1/challenge). The first ones stay in results/v6/challenge. It reproduces DEVELOPMENT results. The blind test is separate: tools/v6_blind_runner.py."""
import hashlib, json, math, os, pathlib, shutil, subprocess, sys, tempfile, time
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; R, A = "results/v6_1/", "app/data/v6_1/"
DIRS = ("results/v6_1", "app/data/v6_1", "models/v6_1", "tests/fixtures_v6")
DATED = {R + "eval/gap_rule.json": "written before the gap-aware count", R + "eval/amendment_lock.json": "made by: science/v6/eval_lock.py amend", R + "visibility/plan_amendment_v6_1.json": "made once by science/v6/vis_plan.py",
         "tests/fixtures_v6/vis_parity.json": "a test case, made by hand with science/v6/vis_fixture.py"}      # dated records and fixtures: they must be there, and nothing rebuilds them
OTHER = (R + "eval/rehearsal/", R + "eval/blind/")      # rehearsals and blind bundles have their own records
LIGHT = dict(OMP_NUM_THREADS="1")      # for steps that run side by side. Never for a step that trains a model: the thread count can move a last digit


def step(run, needs="", makes="", gb=2, light=False, name=None):
    """run: a file in science/v6, or a whole node command. needs: names of steps. makes: files. gb: memory to leave for it."""
    return dict(name=name or run, run=run, needs=[x.strip() for x in needs.split(",") if x.strip()], makes=makes.split(), gb=gb, light=light)


GRIDS, FEATS = [f"challenge_rivals.py {k} {k + 12}" for k in range(12)], [f"detect_features.py {k} {k + 8} {k + 16}" for k in range(8)]
STEPS = [
    step("data_register.py", "", f"{R}data/episodes.json {R}data/ca_day_status.parquet"),
    step("physics_tests.py", "data_register.py", f"{R}data/physics.json"),
    step("heat_trace.py", "physics_tests.py", f"{R}data/heat.json"),      # physics_tests.py unpacks the TECNALIA files first
    step("vis_labels.py", "data_register.py", f"{R}visibility/labels.json", gb=4),
    *(step(s, light=True) for s in FEATS),
    step("detect_rules.py", ", ".join(["data_register.py", *FEATS]), f"{R}detect/alarms_ca_2107.parquet {R}detect/alarms_utfpr.parquet {R}detect/rules_ca_fit.json {R}detect/rules_utfpr.json {R}detect/false_alarm_days.json"),
    step("detect_model.py", "detect_rules.py", f"{R}detect/models_ca_fit.json {R}detect/models_utfpr.json {R}detect/alarms_ca_2107.parquet {R}detect/alarms_utfpr.parquet models/v6_1/detect_ca.joblib models/v6_1/detect_utfpr.joblib"),
    step("detect_decide.py", "detect_model.py", f"{A}detector.json {R}detect/alarms_ca_2107.parquet {R}detect/transfer.json {R}detect/checks.json tests/fixtures_v6/detect.json"),
    step("detect_light.py", "detect_model.py", f"{R}detect/light_transitions.json"),
    step("vis_labels.py model_c", "vis_labels.py, detect_decide.py"),
    step("vis_table.py", "vis_labels.py model_c", f"{A}visibility.json {R}visibility/visibility_full.json {R}visibility/folds.json {R}visibility/map.json"),
    step("vis_model.py", "vis_table.py", f"{R}visibility/model_d.json {R}visibility/model_d_predictions.parquet models/v6_1/vis_model_d.joblib"),
    step("map_decide.py", "vis_model.py", f"{R}visibility/map_decisions.json"),
    step("recover_run.py", "vis_model.py", f"{R}recovery/decisions.json {R}recovery/summary.json {R}recovery/selection.json"),
    step("eval_audit.py prepare", "data_register.py"),
    step("node tools/v6_repro.mjs", "eval_audit.py prepare"),
    step("eval_audit.py score", "node tools/v6_repro.mjs", f"{R}eval/audit.json"),
    step("eval_score.py california at005 tuned shipped utfpr recovery", "detect_decide.py, recover_run.py, node tools/v6_repro.mjs", f"{R}eval/scores.json", name="eval_score.py"),
    step("map_guard.py", "eval_score.py", f"{R}visibility/guard.json"),      # after eval_score.py, which saves the daily table both read
    step("cases_export.py", "detect_decide.py", " ".join([*(f"{A}cases/{k}.json" for k in ("a", "b", "c", "d", "e", "f", "index")), f"{A}samples/sample.csv", f"{A}samples/flawed.csv", "tests/fixtures_v6/case_alarms.json"])),
    # The reviewer's checks, from its own code. docs/V6_CHALLENGE.md
    step("challenge_base.py", "data_register.py", f"{R}challenge/labels.json"),
    step("challenge_rule.py", "challenge_base.py, detect_decide.py", f"{R}challenge/rule.json {R}challenge/stale.json"),
    *(step(s, "challenge_base.py", light=True) for s in GRIDS),
    step("challenge_rival_setting.py", ", ".join(GRIDS), f"{R}challenge/rival_setting.json"),
    step("challenge_compare.py", ", ".join(["challenge_rule.py", *GRIDS]), f"{R}challenge/rivals.json"),
    step("challenge_onset.py", ", ".join(["challenge_rule.py", *GRIDS]), f"{R}challenge/onset.json"),
    step("challenge_rival_alarms.py", "challenge_compare.py, challenge_rival_setting.py", f"{R}detect/alarms_capped_ca.parquet"),
    step("challenge_utfpr.py", "data_register.py", f"{R}challenge/utfpr.json"),
    step("challenge_causal.py prepare", "detect_decide.py", gb=6),
    step("node --max-old-space-size=12000 science/v6/challenge_app.mjs streams", "challenge_causal.py prepare", gb=12, name="challenge_app.mjs"),
    step("challenge_causal.py check", "challenge_app.mjs", f"{R}challenge/parity.json {R}challenge/causal.json", gb=8),
    step("node science/v6/challenge_recover.mjs", "recover_run.py, eval_audit.py prepare", f"{R}challenge/recovery.json", gb=4),
    step("challenge_causal.py saved", "detect_decide.py", light=True),
    step("node science/v6/challenge_paths.mjs", "challenge_causal.py saved, cases_export.py, vis_table.py", f"{R}challenge/paths.json"),
    # Added in v6.1
    step("eval_gaps.py", "eval_score.py, challenge_compare.py", f"{R}eval/gaps.json"),
    step("eval_parity.py", "eval_score.py, challenge_rival_alarms.py", f"{R}eval/parity.json", gb=5),
    step("map_comparisons.py", "eval_score.py, map_guard.py, map_decide.py, recover_run.py, challenge_compare.py, challenge_onset.py, challenge_rule.py, challenge_utfpr.py, node science/v6/challenge_recover.mjs", f"{R}visibility/comparisons.json"),
    step("node tools/v6_export.mjs", "eval_gaps.py, eval_parity.py, node science/v6/challenge_recover.mjs", f"{A}summary.json"),
]
# Exact places that hold a fingerprint and not a result. '*' stands for one list index. Everything else in every file is compared.
PROVENANCE = {A + "summary.json": ["/sources/rows/*/1"], A + "detector.json": ["/training_hash"]}


def made(steps=None): return sorted({f for s in (STEPS if steps is None else steps) for f in s["makes"]})


def inventory(root, steps=None, dated=DATED, dirs=DIRS):
    """Files that should be there and are not, and files nobody declared."""
    want = {*made(steps), *dated}; have = {str(p.relative_to(root)) for d in dirs for p in (pathlib.Path(root) / d).rglob("*") if p.is_file() and p.name != ".DS_Store"}; have = {f for f in have if not f.startswith(OTHER)}
    return [f"MISSING {f}" + (f" ({dated[f]})" if f in dated else "") for f in sorted(want - have)] + [f"EXTRA {f}: no step in tools/v6_bench.py makes it" for f in sorted(have - want)]


def fits(path, patterns):
    a = path.split("/"); return any(len(a) == len(b) and all(q in ("*", p) and (q != "*" or p.isdigit()) for p, q in zip(a, b)) for b in (x.split("/") for x in patterns))


def near(a, b): return a == b or math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-6) and abs(a - b) <= .01      # the cap is for unix times, where one part in a million is 25 minutes


def differ(a, b, at="", skip=()):
    """Paths where two saved results disagree by more than one part in a million, or by more than 0.01. skip: exact paths that hold a fingerprint."""
    if fits(at, skip): return []
    if isinstance(a, dict) and isinstance(b, dict): return [x for k in sorted(set(a) | set(b), key=str) for x in (differ(a[k], b[k], f"{at}/{k}", skip) if k in a and k in b else [f"{at}/{k} only on one side"])]
    if isinstance(a, list) and isinstance(b, list): return [x for i, (p, q) in enumerate(zip(a, b)) for x in differ(p, q, f"{at}/{i}", skip)] if len(a) == len(b) else [f"{at} length {len(a)} -> {len(b)}"]
    if a != a and b != b: return []                   # both "not a number"
    if isinstance(a, bool) or isinstance(b, bool): return [] if a is b else [f"{at} {a} -> {b}"]
    if isinstance(a, float) or isinstance(b, float): return [] if isinstance(a, (int, float)) and isinstance(b, (int, float)) and near(a, b) else [f"{at} {a} -> {b}"]
    return [] if a == b else [f"{at} {str(a)[:60]} -> {str(b)[:60]}"]


def predictions(x):
    """A saved model file as plain numbers: every model in it is asked about the same 2,000 made-up rows."""
    if isinstance(x, dict): return {str(k): predictions(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [predictions(v) for v in x]
    if x is None or isinstance(x, (str, int, float, bool)): return x
    if isinstance(x, (np.ndarray, np.generic)): return np.asarray(x).tolist()
    r = np.random.default_rng(0); X = r.normal(size=(2000, x.n_features_in_)) * 10. ** r.integers(-3, 4, size=(2000, 1))
    return (x.predict_proba if hasattr(x, "predict_proba") else x.predict)(X).tolist()


def compare(old, new, name=None):
    if not new.exists(): return ["not rebuilt"]
    if old.suffix == ".json": return differ(json.loads(old.read_text()), json.loads(new.read_text()), skip=PROVENANCE.get(name, ()))
    if old.suffix == ".joblib": import joblib; return differ(predictions(joblib.load(old)), predictions(joblib.load(new)))
    if old.suffix != ".parquet": return [] if old.read_bytes() == new.read_bytes() else ["bytes differ"]
    rows = lambda p: (d := pd.read_parquet(p)).sort_values(list(d.columns), kind="stable").reset_index()[list(d.columns)]      # scripts append to the alarm file, so the order of rows depends on which ran last
    try:
        x, y = rows(old), rows(new); pd.testing.assert_frame_equal(x, y, rtol=1e-6, atol=1e-6)
        return [f"{c}: moved by up to {m:g}" for c in x.select_dtypes("number") if (m := np.nanmax(np.r_[0, np.abs(x[c].to_numpy(float) - y[c].to_numpy(float))])) > .01]
    except (AssertionError, KeyError) as e: return [str(e).replace("\n", " ")[:200]]


def provenance(root):
    """The app's summary names the files it was made from, each with its fingerprint. If a file has changed since, the summary is stale."""
    p = pathlib.Path(root) / A / "summary.json"; out = []
    for f, h in json.loads(p.read_text())["sources"]["rows"] if p.exists() else []:
        q = pathlib.Path(root) / f
        if not q.is_file(): out.append(f"GONE {f}, which {A}summary.json was made from")
        elif not h or not hashlib.sha256(q.read_bytes()).hexdigest().startswith(h): out.append(f"STALE {A}summary.json was made from another version of {f}")
    return out


def run(steps, cwd, logs, cores=None, gb=36, command=None):
    """Start each step when what it needs is finished and cores and memory allow. A step that fails, or leaves an old file or none where it should make one, stops everything."""
    cores = cores or os.cpu_count() or 4; command = command or (lambda s: s.split() if s.startswith("node ") else [".venv/bin/python", "science/v6/" + s.split()[0], *s.split()[1:]])
    names = [s["name"] for s in steps]; bad = [f"{s['name']} needs {n}" for s in steps for n in s["needs"] if n not in names]
    if bad or len(set(names)) < len(names): raise SystemExit(f"the list of steps is wrong: {bad or 'two steps have one name'}")
    left, going, done, t0 = list(steps), {}, set(), time.time()
    def stop(why): [p.kill() for _, p, _, _ in going.values()]; [p.wait() for _, p, _, _ in going.values()]; raise SystemExit(why)
    try:
        while left or going:
            for s in list(left):
                if set(s["needs"]) <= done and len(going) < cores and (not going or s["gb"] + sum(g[0]["gb"] for g in going.values()) <= gb):
                    f = open(pathlib.Path(logs) / f"{names.index(s['name']):02d}.log", "w+"); going[s["name"]] = (s, subprocess.Popen(command(s["run"]), cwd=cwd, stdout=f, stderr=f, env={**os.environ, **(LIGHT if s["light"] else {})}), f, time.time()); left.remove(s)
            if not going: stop(f"the list of steps goes in a circle: {[s['name'] for s in left]}")
            for n, (s, p, f, t) in list(going.items()):
                if p.poll() is None: continue
                del going[n]; f.seek(0); log = f.read(); f.close()
                if p.returncode: stop(f"{n} failed:\n{log[-3000:]}")
                old = [x for x in s["makes"] if not (q := pathlib.Path(cwd) / x).is_file() or q.stat().st_mtime < t - 1]
                if old: stop(f"{n} ended well but did not write {', '.join(old)}")
                done.add(n); print(f"{(time.time() - t0) / 60:5.1f} min  {n}  ({time.time() - t:.0f} s)", flush=True)
            time.sleep(.2)
    except BaseException: [p.kill() for _, p, _, _ in going.values()]; raise


def main():
    wrong = inventory(ROOT) + provenance(ROOT)
    if wrong: print(*wrong, sep="\n"); print(f"{len(wrong)} problems in the saved files. Nothing was rebuilt."); return 1
    copy = pathlib.Path(tempfile.mkdtemp(prefix="cloudprobe-v6-")) / "copy"; t0 = time.time(); print("copy:", copy, flush=True); files = made()
    if subprocess.run(["cp", "-Rc", ROOT, copy], stderr=subprocess.DEVNULL).returncode: shutil.rmtree(copy, True); shutil.copytree(ROOT, copy, symlinks=True)      # -c is an instant clone on a Mac
    for f in files: (copy / f).unlink()
    shutil.rmtree(copy / "data/work/v6_1"); (copy / "data/work/v6_1").mkdir(); run(STEPS, copy, copy.parent)
    lists, moved, prints = inventory(copy), {f: d for f in files if (d := compare(ROOT / f, copy / f, f))}, provenance(copy)
    for f, d in moved.items(): print(f"MOVED {f}: {len(d)} differences, first: {d[:3]}")
    old, new = (json.loads((x / A / "detector.json").read_text())["training_hash"] for x in (ROOT, copy)); prints += [] if old == new else [f"training_hash {old[:12]} -> {new[:12]}: the detector was fitted on other rows"]
    print(*lists, *prints, sep="\n"); print(f"file list: {'as declared' if not lists else f'{len(lists)} problems'}"); print(f"numbers: {len(files) - len(moved)} of {len(files)} files reproduced in {(time.time() - t0) / 60:.0f} minutes, {sum(f.endswith('.joblib') for f in files)} of them models, by their predictions"); print(f"provenance: {'every fingerprint fits' if not prints else f'{len(prints)} problems'}")
    bad = bool(lists or moved or prints); print("kept for inspection:", copy) if bad else shutil.rmtree(copy.parent); return int(bad)


if __name__ == "__main__": sys.exit(main())
