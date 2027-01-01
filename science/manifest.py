"""Write results/split_manifest.json: every site, its files and checksums, dates, counts, exclusions and split."""
import json, pathlib, warnings
import numpy as np, pandas as pd
from data import load, split_days
from sites import SITES
warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = json.loads((ROOT / "data/raw_manifest.json").read_text())
FILES = {"md_ground": "nist/Ground", "md_canopy": "nist/Canopy", "ca_2107": "2107/", "ga_9069": "9069/", "re_reunion": "reunion/"}
ROLE = {"md_ground": "Model B train/tune/calibrate/test. Model A: 2015-2016 train, 2017 calibrate, 2018 test. HeatTrace.",
        "md_canopy": "Never trains Model B. Retest policy: 2017-2018 development, 2015-2016 one confirmation run. Model A second-array test 2018.",
        "ca_2107": "Model B train/tune/calibrate/test. Retest policy development.", "ga_9069": "Held out. One frozen score. No fitting, tuning or calibration.",
        "re_reunion": "Model A train/tune/calibrate/test. Controlled shading trials kept out of all fitting."}
out = {"frozen_protocol": "docs/PROTOCOL.md", "freeze_ledger": "docs/freeze_log.json", "gap_between_blocks_days": 7, "sites": {}}
for key in ("md_ground", "md_canopy", "ca_2107", "ga_9069"):
    P, env, s, day, d = load(key); D = np.asarray(day); ok = (env["el"] > 5) & (P.notna().sum(axis=1).to_numpy() >= 4)
    days = np.unique(D[ok]); e = dict(name=s["name"], state=s["state"], circuits=P.shape[1], cadence="1 minute, averaged to 5" if key.startswith("md") else "5 minutes", first=str(days[0]), last=str(days[-1]), days=len(days),
        daytime_circuit_readings=int(P[ok].notna().sum().sum()), missing_share=float(P[ok].isna().mean().mean()), role=ROLE[key], capacity_kw=[round(c, 2) for c in s["capacity_kw"]])
    if key in ("md_ground", "ca_2107"): e["split"] = {k: {"first": str(v[0]), "last": str(v[-1]), "days": len(v)} for k, v in split_days(days).items()}
    out["sites"][key] = e; print(key, e["days"], e.get("split"))
a = json.loads((ROOT / "results/model_a.json").read_text())["coarse"]
out["sites"]["re_reunion"] = dict(name="University of La Reunion", state="outside the United States", circuits=2, cadence="1 second, averaged to 1 and 5 minutes", role=ROLE["re_reunion"], split={k: {"first": v[0], "last": v[1], "days": v[2]} for k, v in a["split_days"].items()}, exclusions=a["exclusions"], intervention_days_removed=a["intervention_days_removed"])
for key, pre in FILES.items(): out["sites"][key]["files"] = {k: {x: v[x] for x in ("url", "sha256", "bytes", "license", "retrieved") if x in v} for k, v in RAW.items() if k.startswith(pre)}
(ROOT / "results/split_manifest.json").write_text(json.dumps(out, indent=1))
