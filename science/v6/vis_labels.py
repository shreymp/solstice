"""Rows for V(f,x,s) = P(a frozen detector fires | a persistent loss of type f and severity s is independently known to exist, conditions x).

One row = one interval inside a period when a loss is known to exist. Quiet and missed intervals are rows too. Sources are never pooled:
  string_loss       California. Known from daily DC CURRENT. The detector sees AC POWER.
  shading           Maryland canopy circuit 1 (measured beam adjudicates, on OTHER weeks) and La Reunion (experimenters' timetable). Environmental.
  string_ground     NIST ground. Label and detector read the same power: circular, description only.
  short_circuit, series_resistance, open_circuit   UTFPR trials, strong sun only.
Four things kept apart by name (WORDS): a threshold being active, a latched notification, what a retest could show, and a repair.
Columns `conventional`, `evidence`, `stop`: on at a row only after its third low reading in a row, worked out on the whole device stream before any row is dropped.
Columns `*_retro`: the first v6 labels, which also marked the first two readings of a run once the third was known. Kept for comparison, used for nothing else.
Writes data/work/v6_1/vis/{loss,healthy}.parquet and one grid per device. Rules and exclusions: science/v6/vis_plan.py. Periods: results/v6_1/data (agent 1).
"""
import json, subprocess, sys, warnings
import joblib, numpy as np, pandas as pd
import common as C
import benchmark as B
warnings.filterwarnings("ignore")
WORK = C.WORK / "vis"; CUT = pd.Timestamp("2021-06-01", tz="UTC"); EDGE = pd.Timedelta("1D")
COLS = ["source", "type", "level", "unit", "episode", "outage", "day", "period", "missing", "y", "ref", "light", "el", "spread", "sd30", "rng30", "lo", "hi", "conventional", "evidence", "seen", "seen_b", "loss", "conventional_retro", "evidence_retro", "stop_retro"]
REG = json.loads((C.OUT / "data/episodes.json").read_text())["episodes"]
WORDS = dict(threshold_active="The rule's condition is met at this reading, from this reading and earlier ones. Columns conventional, evidence, model_c. This is what the map and Model D count.",
             latched_notification="One message to a person, then silence for 24 hours. results/v6_1/detect/alarms_ca_2107.parquet. The 19 of 19 losses found belong here, not to the map.",
             retest_visibility="Whether a chosen half hour after the clearing could show a loss that is still there. Decided by canTest in the retest planner. The map is not that test.",
             repair="Whether somebody fixed the string. No file here measures it.")
ts = lambda x: pd.Timestamp(x) if x else pd.Timestamp("2100-01-01", tz="UTC")


def register(source, kind=None): return [e for e in REG if e["source"] == source and (kind is None or e["type"] == kind)]


def trailing(k, n=3):
    """True from the n-th reading in a row on. A missing reading is not low, so it starts the count again."""
    return pd.Series(np.asarray(k, float)).rolling(n).sum().eq(n).to_numpy()


def rules(f):
    """The two frozen rules at interval level, on one whole device stream. f needs y, ref, lo (NaN lo = no learned band here)."""
    r = f.y / f.ref; low = (f.ref >= .2) & (r <= .90)
    for name, k in dict(conventional=low, evidence=low & (f.y < f.lo), stop=(f.y < .02) & (f.ref >= .30)).items(): f[name], f[f"{name}_retro"] = trailing(k), B.in_runs(k.to_numpy(bool))
    f["loss"] = 1 - r; return f


def seen(f, day, fired="conventional", back=7):
    """Severity known at the decision: median loss while the rule fired on the previous `back` local days. Today is never used, nor any label."""
    d = pd.factorize(np.asarray(day))[0]; k = f[fired].to_numpy() & ~f.stop.to_numpy(); s = pd.Series(f.loss.to_numpy()[k]).groupby(d[k]).apply(np.asarray).to_dict(); out = np.full(d.max() + 1, np.nan)
    for j in range(len(out)):
        w = [s[q] for q in range(max(0, j - back), j) if q in s]; out[j] = np.median(np.concatenate(w)) if w else np.nan
    return out[d]


def grid(key, unit):
    """One device with its learned band, both rules and the severity seen so far. seen: by the ordinary alarm, no trained model. seen_b: by the v5 rule, which needs Model B. Flags are worked out on the whole stream, then the daylight rows are saved. Runs in its own process."""
    b = joblib.load(C.ROOT / "models/model_b_pooled.joblib"); P, env, s, day, d = C.site(key); g = B.band(P, env, s, unit, b); B._BAND.clear()
    f = pd.DataFrame(dict(y=g.y, ref=g.m, lo=g.lo_, hi=g.hi_, el=g.el, az=g.az, spread=g.iqr, sd30=g.sd30, rng30=g.rng30, n=g.n_peers, light=C.stream(key, unit).light), index=P.index); f["day"] = np.asarray(day)
    f = rules(f); f["seen"], f["seen_b"] = seen(f, day), seen(f, day, "evidence"); f["unit"] = unit; f["missing"] = ~np.isfinite(f.y); f["ok"] = (f.el > 5) & (f.n >= 3) & f.ref.notna(); f[f.el > 5].to_parquet(WORK / f"grid_{key}_{unit:02d}.parquet")


def saved(key, unit): return pd.read_parquet(WORK / f"grid_{key}_{unit:02d}.parquet")


def california():
    S = pd.read_parquet(C.OUT / "data/ca_day_status.parquet"); loss, well, note = [], [], dict(episodes=0, days_not_at_level=0, stop_intervals=0, stop_intervals_retro=0, purged=[], no_rows=[])
    for u in range(24):
        f = saved("ca_2107", u); q = S[S.device == u].set_index("day").reindex(f.day)
        for e in register("ca_2107", "string_loss"):
            if e["unit"] != u: continue
            core = (f.index >= ts(e["start"]) + EDGE) & (f.index < ts(e["end"]) - EDGE); at = (q.status == "loss").to_numpy() & (q.level == e["level"]).to_numpy(); g = f[core & at & f.ok]; note["episodes"] += 1
            note["days_not_at_level"] += int(f.day[core & ~at].nunique()); note["stop_intervals"] += int(g.stop.sum()); note["stop_intervals_retro"] += int(g.stop_retro.sum())
            if e["split"] == "purged": note["purged"].append(e["id"])
            if not len(g): note["no_rows"].append(e["id"])
            loss.append(g[~g.stop].assign(source="ca_2107", type="string_loss", level=e["level"], episode=e["id"], outage=e["outage"], period=e["split"]))
        h = f[(q.status == "healthy").to_numpy() & f.ok & ~f.stop & ~f.missing]; well.append(h.assign(period=np.where(h.index < CUT, "fit", np.where(h.index >= C.CA_T0, "score", "purged")))[["unit", "day", "period", "y", "ref", "light", "seen", "conventional", "evidence", "lo", "hi"]])
    return pd.concat(loss), pd.concat(well), note


def canopy():
    """The building shadow. A sun position is in the shadow when, on OTHER weeks and under MEASURED beam, the loss was there most of the time.
    Then every interval with the sun there counts, cloudy ones too. 2017-18 only: the recovery alerts are 2015-16."""
    P, env, s, day, d = C.site("md_canopy"); f = saved("md_canopy", 0); f["light"], f["meas"] = (pd.Series(B.canopy_beam(d, day, k)[0], P.index).reindex(f.index) for k in ("model", "measured")); at = f.index.tz_convert("Etc/GMT+5")
    f["week"] = at.tz_localize(None).to_period("W").astype(str); f = f[(at.year >= 2017) & f.ok.to_numpy()].copy(); f["cell"] = (f.el // 3).astype(int) * 1000 + (f.az // 3).astype(int)
    k = (f.meas >= .6) & ~f.missing & (f.ref >= .2); f["n"], f["low"] = k.astype(int), (k & (f.loss >= .10)).astype(int); g, w = f.groupby("cell")[["n", "low"]].transform("sum"), f.groupby(["cell", "week"])[["n", "low"]].transform("sum"); o = g - w
    return f[((o.n >= 6) & (o.low / o.n.clip(lower=1) >= .5) & ~f.stop).to_numpy()].assign(source="md_canopy", type="shading", level="", episode=lambda x: x.week, outage=lambda x: x.week, period="case")


def cases(f, source, kind, a, z, outage="block", unit=None):
    """Conventional rule only: no learned band where there are fewer than three neighbours."""
    f = f.assign(lo=np.nan, hi=np.nan, seen=np.nan, missing=~np.isfinite(f.y)) if "loss" not in f else f; out = []
    for e in register(source):
        if e.get("exclude") or (unit is not None and e["unit"] != unit) or "winter" in e["type"]: continue
        g = f[(f.index >= a(e)) & (f.index < z(e))]; out.append(g[g.ref.notna() & ~g.stop].assign(source=source, type=kind or e["type"], level="", unit=e["unit"], episode=e["id"], outage=e[outage], period="case"))
    return pd.concat(out)


def reunion():
    """One shaded inverter and its twin, five-minute means. Healthy ratio by output from days with no trial. Beam share from the diffuse and global sensors."""
    raw = pd.read_parquet(C.ROOT / "data/work/re_reunion_1min.parquet").asfreq("1min"); d = raw.resample("5min").mean().where(raw.p2.resample("5min").count() >= 4); top = d.p2.quantile(.995); day = pd.Index(d.index.tz_convert("Etc/GMT-4").date)
    bad = set(raw[raw.fault > 0].index.tz_convert("Etc/GMT-4").date); f = pd.DataFrame(dict(ref=d.p2 / top, light=(1 - d.dti / d.gti).clip(0, 1), day=np.asarray(day)), index=d.index); q = pd.cut(f.ref, [-1, .05, .1, .2, .35, .5, .65, .8, 2]); h = ~day.isin(bad)
    f["y"] = d.p1 / top / q.map((d.p1 / d.p2)[h].groupby(q[h], observed=False).median()).astype(float); f["lo"] = np.nan; f = rules(f).assign(missing=~np.isfinite(f.y), seen=np.nan, el=np.nan)
    return cases(f, "re_reunion", "shading", lambda e: ts(e["start"]) + pd.Timedelta("5min"), lambda e: ts(e["end"]) - pd.Timedelta("10min"))


def ground():
    out = []
    for u in range(7):
        f = C.stream("md_ground", u); f["lo"] = np.nan; f = rules(f).assign(missing=~np.isfinite(f.y), light=f.light / 1000, seen=np.nan); f = f[f.el > 5]
        if any(e["unit"] == u for e in register("md_ground")): out.append(cases(f, "md_ground", "string_ground", lambda e: ts(e["start"]) + EDGE, lambda e: ts(e["end"]) - EDGE, unit=u))
    return pd.concat(out)


def utfpr():
    """28 trials on string 2. The rule keeps its 10% and three in a row, but each reading is 10 seconds: a 15 minute rule cannot finish in a 10 minute trial."""
    f = C.stream("utfpr", 1); f["lo"] = np.nan; f = rules(f).assign(stop=False, stop_retro=False, missing=~np.isfinite(f.y), light=f.light / 1000, seen=np.nan)
    edge = np.sort([t for e in C.utfpr_episodes() for t in (e["start_s"], e["end_s"])]); j = np.clip(np.searchsorted(edge, f.index), 1, len(edge) - 1); far = np.minimum(abs(f.index - edge[j]), abs(f.index - edge[j - 1])) >= 60
    return cases(f[far], "utfpr", None, lambda e: e["start"], lambda e: e["end"], unit=1)


def steps(L):
    """What the correction changed in California, one step at a time: first the labels on the same rows, then the rows, because the stop mask is a label too."""
    d = L[(L.source == "ca_2107") & ~L.missing]; old = d[~d.stop_retro]; R = {}
    for per in ("fit", "score"):
        for name, a, z in (("all levels", old, d), ("5/6", old[old.level == "5/6"], d[d.level == "5/6"])):
            a, z = a[a.period == per], z[z.period == per]; R[f"{per}|{name}"] = {"rows": {"first_v6": len(a), "1_labels_only": len(a), "2_labels_and_stop_mask": len(z)}, **{r: {"first_v6": int(a[f"{r}_retro"].sum()), "1_labels_only": int(a[r].sum()), "2_labels_and_stop_mask": int(z[r].sum())} for r in ("conventional", "evidence")}}
    return R


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    jobs = [subprocess.Popen([sys.executable, __file__, "grid", *(f"ca_2107:{u}" for u in range(k, 24, 8)), *(["md_canopy:0"] if k == 0 else [])]) for k in range(8)]      # Model B's bands take most of the time
    if any([j.wait() for j in jobs]): raise SystemExit("a grid failed")
    loss, well, note = california()
    out = pd.concat([p.reindex(columns=COLS).rename_axis("t").reset_index().astype({"t": str}) for p in (loss, canopy(), reunion(), ground(), utfpr())], ignore_index=True); out["day"] = out.day.astype(str)
    out.to_parquet(WORK / "loss.parquet"); well.assign(day=well.day.astype(str)).to_parquet(WORK / "healthy.parquet"); note["utfpr_trials_on_the_reference_string"] = sum(e["unit"] == 0 for e in register("utfpr"))
    note["rows"] = {"|".join(k): dict(rows=len(g), missing=int(g.missing.sum()), days=int(g.day.nunique()), devices=int(g.unit.nunique()), outages=int(g.outage.nunique()), episodes=int(g.episode.nunique())) for k, g in out.groupby(["source", "type", "level", "period"])}; note["healthy_rows"] = len(well); note["online_correction"] = steps(out); note["words"] = WORDS
    C.save(C.OUT / "visibility/labels.json", note); print(pd.DataFrame(note["rows"]).T, {k: v for k, v in note.items() if k != "rows"})


def model_c():
    """The v6 alarm, added when agent 2 finished it: running median shortfall at or over its limit at this interval. It was causal from the start.
    v6_rule0 to v6_rule3: the rule each fold chose without its own inverters, on EVERY inverter, so a fold can be trained and tested on one rule. model_c: each inverter under the rule that never saw it, so it mixes four rules.
    v6_shipped: the app's exact window and limit, chosen on all 24 inverters before June 2021. v6_judged: the alarm accepts this reading at all."""
    from detect_features import ca, neighbour
    r = json.loads((C.OUT / "detect/rules_ca_fit.json").read_text())["rule"]["fa0.01"]; ship = json.loads((C.ROOT / "app/data/v6_1/detector.json").read_text())["neighbour"]["points"]["fa0.01"]; L = pd.read_parquet(WORK / "loss.parquet"); q = L.source == "ca_2107"
    rule = {**{f"v6_rule{k}": (r["window"][str(k)], r["thresholds"][str(k)]) for k in range(4)}, "v6_shipped": (ship["window"], ship["threshold"])}
    for c in (*rule, "model_c", "v6_judged"): L[c] = False
    for u in L.unit[q].unique():
        x = neighbour(ca(u)); m = q & (L.unit == u); t = pd.to_datetime(L.t[m], format="ISO8601", utc=True); L.loc[m, "v6_judged"] = t.isin(x.index).to_numpy()
        for c, (w, limit) in rule.items(): L.loc[m, c] = t.isin(x.index[x[f"med{w}"] >= limit]).to_numpy()
        L.loc[m, "model_c"] = L.loc[m, f"v6_rule{u % 4}"]
    L.to_parquet(WORK / "loss.parquet")


if __name__ == "__main__":
    if "grid" in sys.argv: [grid(k, int(u)) for k, u in (x.split(":") for x in sys.argv[2:])]
    else: (model_c if "model_c" in sys.argv else main)()
