"""Pre-registered confirmation of the retest policy on Maryland Canopy 2015-2016, years never used to build it.
usage: confirm.py [--dev]   --dev runs the same code on the 2017-2018 development years."""
import json, pathlib, sys
import numpy as np, pandas as pd
import benchmark as B

DEV = "--dev" in sys.argv
YEARS, LIGHT = ((2017, 2018), "model") if DEV else ((2015, 2016), "model, Maryland 2017-18")
B.MATCH_NEAR = 2.0        # simple matching at its own best development tolerance
MARGIN = 0.05
C, M = "CloudProbe combined", "simple matching"


def paired(a, ca, b, cb):
    """Difference in false-closure rate, a minus b, for the same alerts, resampled by week."""
    x = a[a.kind == "persistent"].set_index("episode"); y = b.set_index("episode").loc[x.index]
    d = x[ca].notna().astype(float) - y[cb].notna().astype(float)
    g = d.groupby(x.week).agg(["sum", "size"]).to_numpy()
    i = np.random.default_rng(20261222).integers(0, len(g), (2000, len(g)))
    s = g[i].sum(1)
    return [float(d.mean()), *[float(v) for v in np.quantile(s[:, 0] / s[:, 1], [.025, .975])]]


T, R = {}, {}
for name, src, days, exp in (("one day", LIGHT, 1, "pooled"), ("two days", LIGHT, 2, "pooled"), ("one day, light model that never saw Maryland", "model, no Maryland", 1, "pooled"),
                             ("one day, measured beam", "measured", 1, "pooled"), ("one day, brightness only", "brightness", 1, "pooled"),
                             ("one day, expected output trained on California only", LIGHT, 1, "only_ca_2107")):
    t = T[name] = B.shade(src, days, years=YEARS, expected=exp)
    R[name] = {"kinds": t.kind.value_counts().to_dict(), **B.summarize(t, "week")}
    r = R[name]["persistent"]; print("\n==", name, R[name]["kinds"], "weeks", r["clusters"])
    for m, v in r["methods"].items():
        print(f"  {m:30s} {v['count']}/{v['n']}", [round(x, 3) for x in v["ci"]], "usable days", v.get("usable_days_of_7") and round(v["usable_days_of_7"], 2))
p = paired(T["one day"], C, T["two days"], M)
R["primary"] = {"claim": "one planned retest is no less safe than two matched days", "difference": p, "margin": MARGIN, "met": p[2] < MARGIN}
R["one planned day minus one matched day"] = paired(T["one day"], C, T["one day"], M)
R["one planned day minus one expected-output day"] = paired(T["one day"], C, T["one day"], "expected-output model alone")
print("\nPRIMARY", R["primary"], "\nvs one matched day", R["one planned day minus one matched day"], "\nvs expected output alone", R["one planned day minus one expected-output day"])
if not DEV:
    (pathlib.Path(__file__).resolve().parents[1] / "results/confirm_canopy_2015_16.json").write_text(json.dumps(R, indent=1))
