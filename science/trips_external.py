"""Frozen test of the retest policy on whole-inverter stops at a site never used to build it. usage: trips_external.py ga_9069"""
import json, pathlib, sys
import benchmark as B
key, R = sys.argv[1], {}
L = B.load(key)
for days in (1, 2):
    t = B.trips(key, days, P_=L); s = R[f"{days} day"] = B.summarize_trips(t)
    if days == 2: t.astype({c: str for c in t if t[c].dtype == object}).to_parquet(B.ROOT / f"results/trips_{key}.parquet")
    print(f"\n{key}, {days} day(s): {s['alerts']} alerts, {s['inverters']} inverters, {s['stopped_again_within_7_days_of_alert']} stopped again within 7 days")
    for m, v in s["methods"].items(): print(f"  {m:30s}", {k: (round(x, 3) if isinstance(x, float) else x) for k, x in v.items() if k != "ci"}, [round(x, 3) for x in v["ci"]], flush=True)
(B.ROOT / f"results/trips_{key}.json").write_text(json.dumps(R, indent=1))
