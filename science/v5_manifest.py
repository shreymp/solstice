"""v5 last step: fingerprints and versions, and proof that nothing from before v5 moved. Writes docs/v5_manifest.json. Exits 1 if a frozen file changed."""
import hashlib, json, pathlib, platform, subprocess, sys
import numpy, pandas, scipy, sklearn
ROOT = pathlib.Path(__file__).resolve().parents[1]; sha = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
MAY = {"PROGRESS.md", "README.md", "package.json", "docs/AUTHORSHIP.md", "app/files/AUTHORSHIP.md", "app/index.html", "app/src/main.js"}; SKIP = (".venv/", "graphify-out/", "data/work/v5/")
before = {l[66:].removeprefix("./"): l[:64] for l in (ROOT / "results/v5/integrity_before.sha256").read_text().splitlines()}
now = sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and p.name != ".DS_Store" and "__pycache__" not in p.parts and not str(p.relative_to(ROOT)).startswith(SKIP) and str(p.relative_to(ROOT)) != "docs/v5_manifest.json")
gone = [p for p in before if not (ROOT / p).exists()]; changed = [p for p in before if p not in gone and sha(p) != before[p]]; frozen = [p for p in changed if p not in MAY]
M = dict(version="v5-1", created="2026-12-23", engine="v5-watch-1", note="Every file that existed before v5 was fingerprinted first (results/v5/integrity_before.sha256) and compared here. data/work/v5 can be rebuilt and is left out. This file is not listed in itself.",
         files_checked=len(before), frozen_files_changed=frozen, removed=gone, edited_existing={p: dict(before=before[p], after=sha(p)) for p in changed if p in MAY}, new_files={p: sha(p) for p in now if p not in before},
         software=dict(python=platform.python_version(), numpy=numpy.__version__, pandas=pandas.__version__, scipy=scipy.__version__, scikit_learn=sklearn.__version__, node=subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip()),
         inputs={p: before[p] for p in ("results/v4/episodes_ca_2107.json", "results/v4/episodes_labeled_ca.csv", "results/v4/episodes_ga_9069.json", "app/data/model_b.json", "app/src/lib/policy.js", "app/src/lib/decide.js", "app/src/v4/study.js")}, seeds="20261223 in every v5 script", protocol=json.loads((ROOT / "results/v5/protocol_lock.json").read_text()))
(ROOT / "docs/v5_manifest.json").write_text(json.dumps(M, indent=1)); print("checked", len(before), "| frozen changed", frozen, "| removed", gone, "| edited", sorted(M["edited_existing"]), "| new", len(M["new_files"])); sys.exit(bool(frozen or gone))
