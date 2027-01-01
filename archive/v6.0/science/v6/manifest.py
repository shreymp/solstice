"""v6 last step: prove nothing from before v6 moved, and fingerprint every v6 file. Writes docs/V6_manifest.json. Exits 1 if a frozen file changed."""
import datetime, hashlib, json, pathlib, platform, subprocess, sys
import numpy, pandas, scipy, sklearn
ROOT = pathlib.Path(__file__).resolve().parents[2]
MAY = {"PROGRESS.md", "README.md", "package.json", "docs/AUTHORSHIP.md", "app/files/AUTHORSHIP.md", "app/index.html", "app/src/main.js"}   # the same seven v5 was allowed
SKIP = (".venv/", "graphify-out/", "data/work/v6/", ".claude/", ".codex/", "docs/V6_manifest.json")


def sha(p):
    with open(ROOT / p, "rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()


before = {l[66:].removeprefix("./"): l[:64] for l in (ROOT / "results/v6/integrity_before.sha256").read_text().splitlines()}
now = sorted(p for p in (str(q.relative_to(ROOT)) for q in ROOT.rglob("*") if q.is_file() and q.name != ".DS_Store" and "__pycache__" not in q.parts) if not p.startswith(SKIP))
gone = [p for p in before if not (ROOT / p).exists()]; after = {p: sha(p) for p in before if p not in gone}; changed = [p for p in after if after[p] != before[p]]; frozen = [p for p in changed if p not in MAY]
stray = [p for p in now if p not in before and "v6" not in p.lower()]      # a new file outside the v6 paths
M = dict(version="v6", created_utc=datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"), files_checked=len(before), frozen_files_changed=frozen, removed=gone, stray_files=stray, edited_existing={p: dict(before=before[p], after=after[p]) for p in changed if p in MAY},
         new_files={p: sha(p) for p in now if p not in before}, software=dict(python=platform.python_version(), numpy=numpy.__version__, pandas=pandas.__version__, scipy=scipy.__version__, scikit_learn=sklearn.__version__, node=subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip()))
(ROOT / "docs/V6_manifest.json").write_text(json.dumps(M, indent=1)); print("checked", len(before), "| frozen changed", frozen, "| removed", gone, "| stray", stray, "| edited", sorted(M["edited_existing"]), "| new", len(M["new_files"])); sys.exit(bool(frozen or gone or stray))
