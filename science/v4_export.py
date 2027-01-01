"""v4 step 4: copy the v4 results into app/data/v4/summary.json (what the study page reads). Adds nothing, rounds nothing."""
import hashlib, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; R = ROOT / "results/v4"
parts = {"dev": "dev_summary.json", "test": "summary_ca.json", "ga": "summary_ga_exploratory.json", "points": "operating_points.json"}
out = {k: json.loads((R / f).read_text()) for k, f in parts.items() if (R / f).exists()}
out["provenance"] = {f: hashlib.sha256((R / f).read_bytes()).hexdigest() for f in parts.values() if (R / f).exists()}
(ROOT / "app/data/v4").mkdir(parents=True, exist_ok=True)
(ROOT / "app/data/v4/summary.json").write_text(json.dumps(out, indent=1)); print("wrote app/data/v4/summary.json", list(out))
