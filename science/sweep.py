"""Sensitivity of the one tuned setting, how close the sun must be to a position where the loss was seen. Development sites only."""
import json, pathlib
import benchmark as B, policy as P
R = {}
for deg in (2.0, 3.0, 4.0, 5.0, 7.0):
    P.SUN_NEAR = B.MATCH_NEAR = deg
    c, m, z = B.summarize(B.ca(), "unit"), B.summarize(B.shade("model"), "week"), B.summarize(B.shade("measured"), "week")
    R[deg] = {k: {"ca_false": c["persistent"]["methods"][k]["count"], "ca_recognized": c["restored"]["methods"][k]["count"],
                  "shade_false_model_beam": m["persistent"]["methods"][k]["count"], "shade_false_measured_beam": z["persistent"]["methods"][k]["count"]} for k in ("simple matching", "CloudProbe combined")}
    print(deg, R[deg], flush=True)
(pathlib.Path(__file__).resolve().parents[1] / "results/sweep_sun_near.json").write_text(json.dumps(R, indent=1))
