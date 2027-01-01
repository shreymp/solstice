"""v5 step 7: copy the study's results into the app unchanged. Writes app/data/v5/summary.json and the v5 documents in app/files/."""
import json, shutil
from v5_score import OUT, ROOT
J = lambda n: json.loads((OUT / f"{n}.json").read_text())
S = {k: J(k) for k in ("audit", "scores", "partial", "sensitivity", "incidents", "queue", "protocol_lock")}
(ROOT / "app/data/v5/summary.json").write_text(json.dumps(S, separators=(",", ":")))
for f in sorted((ROOT / "docs").glob("V5_*.md")) + [ROOT / "docs/AUTHORSHIP.md"]: shutil.copyfile(f, ROOT / "app/files" / f.name)
print("app/data/v5/summary.json", (ROOT / "app/data/v5/summary.json").stat().st_size, "bytes")
