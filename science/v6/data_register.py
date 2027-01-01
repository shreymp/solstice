"""v6 intervention register: every labelled period we may score against, one Episode record each. Labels only, never a runtime input.

usage: .venv/bin/python science/v6/data_register.py   -> results/v6_1/data/episodes.json, results/v6_1/data/ca_day_status.parquet
`unit` is ZERO-BASED everywhere, as in stream(). The inverter or circuit number people use is in the id.
"""
import json, warnings
import numpy as np, pandas as pd
import common as C
from labels import ca_daily, ca_episodes, re_episodes

warnings.filterwarnings("ignore")          # empty night rows
LA, T_FIT = "America/Los_Angeles", pd.Timestamp("2021-06-01", tz="UTC")
LEVELS = {"5/6": (.80, .87), "4/6": (.63, .72), "3/6": (.46, .54)}       # share of six strings still working
MASK_S, CLEAR_S = 60, 600                                                 # seconds round a UTFPR label edge: masked when scoring, kept out of the control
utc = lambda day, tz=LA: pd.Timestamp(day, tz=tz).tz_convert("UTC")
iso = lambda t: None if t is None or pd.isna(t) else pd.Timestamp(t).isoformat()


def episode(id, source, unit, type, evidence, onset_known, start, end, group, block, split, **more):
    return dict(id=id, source=source, unit=unit, type=type, evidence=evidence, onset_known=onset_known, start=start, end=end, group=group, block=block, split=split, **more)


# ---------------------------------------------------------------- UTFPR (Brazil), seconds are ROW COUNTS from the start of the file
def utfpr():
    r = C.utfpr_raw(); f = C.utfpr(1); eps, masks = [], []; k = dict(short_circuit=0, series_resistance=0, open_circuit=0)
    lab = r.f_nv.astype(int).to_numpy(); day = lambda s: int(f.day.loc[s // 10 * 10])
    for e in C.utfpr_episodes():
        a, b = e["start_s"], e["end_s"]
        if e["blip"]: masks.append(dict(source="utfpr", kind="breaker_switching", label=e["type"], start=a - MASK_S, end=b + MASK_S, seconds=e["seconds"])); continue
        w, k[e["type"]] = r.iloc[a:b], k[e["type"]] + 1; masks += [dict(source="utfpr", kind="label_edge", label=e["type"], start=t - MASK_S, end=t + MASK_S) for t in (a, b)]
        # the file never says which string: the one whose current (open) or voltage (short, resistance) dropped is the one worked on
        c = "idc" if e["type"] == "open_circuit" else "vdc"; base = r.iloc[a - 300:a - 60]
        rel = [float(w[f"{c}{n}"].median() / base[f"{c}{n}"].median()) for n in (1, 2)]; unit = int(np.argmin(rel))
        eps.append(episode(f"utfpr:{e['type']}:{k[e['type']]:02d}", "utfpr", unit, e["type"], "controlled_intervention", True, a, b, f"utfpr:string{unit+1}", f"utfpr:day{day(a)}", f"day{day(a)}",
                           seconds=e["seconds"], light=float(w.irr.median()), relative_drop_channel=c, string1_over_before=rel[0], string2_over_before=rel[1], restored=b, restored_evidence="confirmed_restoration"))
    i = np.flatnonzero(lab == 4); cut = np.flatnonzero(np.diff(i) > 60)
    masks += [dict(source="utfpr", kind="label4_shadow_unverified", label="shading", start=int(a), end=int(b) + 1, seconds=int(b - a + 1)) for a, b in zip(i[np.r_[0, cut + 1]], i[np.r_[cut, len(i) - 1]])]
    # a trial on one string breaks the REFERENCE of the other: neither a miss nor a healthy stretch for it
    masks += [dict(source="utfpr", kind="reference_string_under_trial", label=e["type"], unit=1 - e["unit"], start=e["start"] - MASK_S, end=e["end"] + MASK_S) for e in eps]
    return eps, masks


def utfpr_case(eps):
    """The contract's rule: last day with all three types, its first resistance trial. Control: same day, same length, nearest median light, 10 minutes clear of EVERY label change."""
    d = pd.DataFrame(eps); full = d.groupby("split").type.nunique(); days = full.index[full == 3]; last = max(days, key=lambda s: int(s[3:]))
    e = d[(d.split == last) & (d.type == "series_resistance")].iloc[0]; r = C.utfpr_raw(); f = C.utfpr(1); lab = r.f_nv.to_numpy(); n = int(e.end - e.start)
    bad = pd.Series(lab > 0).rolling(2 * CLEAR_S + 1, center=True, min_periods=1).max().to_numpy() > 0            # row is within 10 minutes of a labelled row
    ix = f.index[f.day == int(last[3:])]; starts = [s for s in range(int(ix[0]), int(ix[-1]) - n, 10) if not bad[s:s + n].any()]
    if not starts: return dict(case="electrical_defect", episode=e.id, control=None, reason="no stretch of that day is 10 minutes clear of every label change")
    L = np.array([np.median(r.irr.to_numpy()[s:s + n]) for s in starts]); j = int(np.argmin(abs(L - e.light))); s = starts[j]; g = f.loc[s:s + n]
    return dict(case="electrical_defect", rule="docs/V6_CONTRACT.md, case picks 1", episode=e.id, source="utfpr", unit=int(e.unit), start=int(e.start), end=int(e.end), light=float(e.light),
                control=dict(start=int(s), end=int(s + n), light=float(L[j]), power_ratio=float((g.y / g.ref).median()), candidates=len(starts)))


# ---------------------------------------------------------------- California, label = DAILY DC CURRENT, a different sensor from the AC power that methods see
def ended_by(s, j):
    """What the days straight after a loss look like. No restoration date does not mean the loss went on."""
    nxt = s.iloc[j + 1:j + 8]
    if not len(nxt): return "end of record"
    if (nxt.index[0] - s.index[j]).days > 3: return "missing readings"
    ok = (nxt >= .96).to_numpy(); m = next((m for m in range(len(ok) - 2) if ok[m:m + 3].all()), None); low = [v for v in nxt.iloc[:m] if v < .96]
    if m == 0: return "healthy for 3 days"
    if m is not None: return f"healthy for 3 days after {m} unsettled day{'s' * (m > 1)}, lowest {min(low, default=1):.2f}"
    v = float(nxt.median()); lv = next((k for k, (lo, hi) in LEVELS.items() if lo <= v <= hi), None); return f"moved to {lv}" if lv else "unsettled for a week"


def outage(s, d):
    """Losses with no 3 healthy days between them are one outage. The outage is the independent event, not its pieces."""
    ok = s.between(.96, 1.04).rolling(3).sum() == 3; k = s.index[ok & (s.index < d)]; return str(k[-1]) if len(k) else "before the record"


def california():
    r = ca_daily(C.site("ca_2107")[4]); assert list(r.columns) == list(range(1, 25)); r.index = pd.Index(r.index); eps, status = [], []; last = r.index[-1]
    status = pd.DataFrame({"device": np.repeat(np.arange(24), len(r)), "day": np.tile(np.asarray(r.index), 24), "ratio": r.to_numpy().T.ravel()}); status["status"] = np.where(status.ratio.between(.96, 1.04), "healthy", "unknown")
    status["level"] = "other"; status.loc[status.ratio.between(.96, 1.04), "level"] = "6/6"; status.loc[status.ratio.isna(), "level"] = "missing"
    for k, (lo, hi) in LEVELS.items(): status.loc[status.ratio.between(lo, hi), "level"] = k
    found = [(k, x) for k, (lo, hi) in LEVELS.items() for x in ca_episodes(r, lo, hi).itertuples()]; led = {(int(x.circuit), x.start) for _, x in found}; more = []
    for c in r:                                                             # second strings lost while one was already out: the frozen helper wants 3 healthy days first, so it cannot see these
        s = r[c].dropna()
        for k in ("4/6", "3/6"):
            ok = s.between(*LEVELS[k]); g = (ok != ok.shift()).cumsum()
            for _, w in s[ok].groupby(g[ok]):
                if len(w) >= 8 and (c, w.index[0]) not in led: more.append((k, c, w))
    end_of = lambda s, d: s.index.get_loc(d)
    for k, x in found:
        c = int(x.circuit); s = r[c].dropna(); a, b = utc(x.start), utc(pd.Timestamp(x.end) + pd.Timedelta("1D")); u = c - 1; tag = f"ca:inv{c:02d}:{x.start}"
        split = "fit" if b <= T_FIT else "score" if a >= C.CA_T0 else "purged"; common_ = dict(group=f"ca:inv{c:02d}", fold=u % 4, split=split, level=k)
        eps.append(episode(tag, "ca_2107", u, "string_loss", "inferred_electrical", True, iso(a), iso(b), block=f"ca:end:{x.end}", **common_, days=int(x.days), dc_ratio=float(x.level), restored=iso(utc(x.restored)) if x.restored else None,
                           restored_evidence="inferred_electrical" if x.restored else None, ended_by=ended_by(s, end_of(s, x.end)), outage=f"ca:inv{c:02d}:after:{outage(s, x.start)}", lead_in="3 healthy days"))
        if x.restored:
            j = end_of(s, x.restored); run = s.iloc[j:]; bad = np.flatnonzero((run < .96).to_numpy()); z = run.index[bad[0] - 1] if len(bad) else last
            ra, until = utc(x.restored), utc(pd.Timestamp(z) + pd.Timedelta("1D")); rb = min(until, ra + pd.Timedelta("14D"))      # two weeks of follow-up, so a restoration before the cut does not reach into the score period
            eps.append(episode(tag + ":restored", "ca_2107", u, "string_restoration", "inferred_electrical", True, iso(ra), iso(rb), block=f"ca:end:{x.end}", **{**common_, "split": "fit" if rb <= T_FIT else "score" if ra >= C.CA_T0 and split == "score" else "purged"}, of=tag, healthy_until=iso(until)))
        status.loc[(status.device == u) & (status.day >= x.start) & (status.day <= x.end) & status.ratio.notna(), "status"] = "loss"
    for k, c, w in more:
        a, b = utc(w.index[0]), utc(pd.Timestamp(w.index[-1]) + pd.Timedelta("1D")); s = r[c].dropna(); j = s.index.get_loc(w.index[0]); v = s.iloc[max(0, j - 3):j]
        lv = [next((q for q, (lo, hi) in LEVELS.items() if lo <= z <= hi), "6/6" if z >= .96 else "other") for z in v]
        eps.append(episode(f"ca:inv{c:02d}:{w.index[0]}:{k[0]}of6", "ca_2107", c - 1, "string_loss", "inferred_electrical", False, iso(a), iso(b), f"ca:inv{c:02d}", f"ca:end:{w.index[-1]}", "fit" if b <= T_FIT else "score" if a >= C.CA_T0 else "purged",
                           fold=(c - 1) % 4, level=k, days=len(w), dc_ratio=float(w.median()), restored=None, restored_evidence=None, ended_by=ended_by(s, s.index.get_loc(w.index[-1])), outage=f"ca:inv{c:02d}:after:{outage(s, w.index[0])}", lead_in=", ".join(lv) or "start of record"))
        status.loc[(status.device == c - 1) & (status.day >= w.index[0]) & (status.day <= w.index[-1]) & status.ratio.notna(), "status"] = "loss"
    return eps, status


def california_case(eps, status):
    d = pd.DataFrame([e for e in eps if e["type"] == "string_loss" and e["level"] == "5/6" and e["lead_in"] == "3 healthy days"]); T = pd.to_datetime(d.start)
    e = d[(T >= C.CA_T0) & (d.days >= 14) & d.restored.notna()].sort_values(["start", "unit"]).iloc[0]; n = pd.Timedelta(days=int(e.days)); out = None
    q = status[status.device == e.unit].set_index("day").ratio; local = lambda t: pd.Timestamp(t).tz_convert(LA).tz_localize(None).normalize()
    for name, a in (("30 days earlier", local(e.start) - pd.Timedelta("30D")), ("30 days after restoration", local(e.restored) + pd.Timedelta("30D"))):
        w = q[(q.index >= a.date()) & (q.index < (a + n).date())]; ok = w.between(.96, 1.04)
        if ok[w.notna()].all() and w.notna().mean() >= .8:
            out = dict(when=name, start=iso(utc(a.date())), end=iso(utc((a + n).date())), days_healthy=int(ok.sum()), days_missing=int(w.isna().sum()), dc_ratio=float(w.median()), overlaps_loss=bool(a + n > local(e.start) and a < local(e.restored))); break
    return dict(case="commit_reveal_recover", rule="docs/V6_CONTRACT.md, case picks 2", episode=e.id, source="ca_2107", unit=int(e.unit), start=e.start, end=e.end, restored=e.restored, control=out)


# ---------------------------------------------------------------- Maryland ground: strings lost, seen only in the SAME power channel, so description only
def md_ground():
    P, env, s, day, d = C.site("md_ground"); X = P.to_numpy(float); k = (d.poa > 400).to_numpy(); good = np.nanmean(X[:, [2, 3, 4]], 1)     # the three circuits that hold their output per unit of light all through 2018
    R = pd.DataFrame(np.where(k[:, None], X / good[:, None], np.nan)).groupby(np.asarray(day)).agg(["median", "count"]); eps = []
    for u in (0, 1, 5, 6):
        s = R[u]["median"].where(R[u]["count"] >= 6).dropna(); base = s[s.index < pd.Timestamp("2017-06-01").date()].median(); v = s.to_numpy() / base; n = 14 if u < 6 else 12
        step = np.array([np.median(v[i:i + 7]) - np.median(v[i - 7:i]) if 7 <= i <= len(v) - 7 else 0 for i in range(len(v))]); cand = []
        while abs(step).max() > .025:
            i = int(np.argmax(abs(step))); cand.append((i, float(step[i]))); step[max(0, i - 10):i + 11] = 0
        cand.sort()
        for j, (i, dv) in enumerate(cand):
            z = cand[j + 1][0] if j + 1 < len(cand) else None; lv = float(np.median(v[i:z]))
            if lv > .97: continue                                            # a step back up to normal closes the one before
            t = lambda q: iso(utc(s.index[q], "Etc/GMT+5"))
            snow = z and s.index[i].month in (12, 1, 2) and z - i < 21              # two winter weeks and back again: snow is likelier than a string
            eps.append(episode(f"md_ground:c{u+1}:{s.index[i]}", "md_ground", u, "unexplained_winter_dip" if snow else "string_loss", "unknown" if snow else "inferred_electrical", True, t(i), t(z) if z else None, f"md_ground:c{u+1}", f"md_ground:{str(s.index[i])[:7]}", "development",
                               step=dv, level_vs_2015_17=lv, strings_equivalent=round((1 - lv) * n, 2), restored=t(z) if z and np.median(v[z:z + 7]) > .97 else None, restored_evidence="inferred_electrical" if z and np.median(v[z:z + 7]) > .97 else None, circular="label comes from the same power channel a detector would read"))
    return eps


def md_canopy():
    lab = json.loads((C.ROOT / "results/v5/partial_labels.json").read_text())["md_canopy"]; ix = C.site("md_canopy")[0].index; assert str(ix[0]) == "2015-01-01 05:00:00+00:00", ix[0]
    out = [episode(k, "md_canopy", 0, "shading", "environmental_shading", True, iso(ix[v["start"]]), None, "md_canopy:building", f"week:{v['cluster']}", "development", seemed_clear_at=iso(ix[v["clear"]])) for k, v in lab.items() if v["kind"] == "persistent"]
    assert len(out) == 348; return out


SHADE = {1.0: "whole array covered evenly", 2.1: "1 whole module covered", 2.2: "2 whole modules covered", 2.3: "3 whole modules covered", 3.1: "1/3 of a module covered", 3.2: "2/3 of a module covered", 4.0: "a fixed object casts a moving shadow"}


def reunion():
    e = re_episodes(pd.read_parquet(C.ROOT / "data/work/re_reunion_1min.parquet").fault); out = []
    for x in e[e.minutes >= 30].itertuples():
        c = round(float(x.code), 1); odd = str(x.start).startswith("2022-03-25")
        out.append(episode(f"re:{x.start:%Y-%m-%d}:{c}", "re_reunion", 0, "shading", "controlled_intervention", True, iso(x.start), iso(x.end), "re:inverter1", f"re:{x.start:%Y-%m-%d}", "development", trial=c, what=SHADE[c], minutes=int(x.minutes), restored=iso(x.end), restored_evidence="confirmed_restoration",
                           exclude="loss vanished in one step at 12:45 with no change in light, so the object probably stopped shading" if odd else None))
    return out


def georgia():
    """Counterexamples, not detections: a stop that came back after a fair check, and cloud edges that look like a loss."""
    g = json.loads((C.ROOT / "results/georgia_cases.json").read_text()); mk = lambda c, name, a, b, type, ev, why: episode(f"ga:{name}", "ga_9069", c - 1, type, ev, True, iso(a), iso(b), f"ga:inv{c:02d}", f"ga:{str(a)[:10]}", "development", why=why)
    one, two = g["case_1"], g["case_2"]
    return [mk(one["circuit"], "case_1", one["start"], one["restarted"], "inverter_stop", "inferred_electrical", "restarted within 3 hours, low again at the first fair retest"),
            mk(two["circuit"], "case_2_miss", two["start"], two["closed"], "inverter_stop", "inferred_electrical", f"CloudProbe closed it; it stopped again {two['stopped_again']}")] + \
           [mk(x["circuit"], f"cloud_edge_{j+1}", x["alert"], x["recover"], "cloud_edge", "unknown", "a cloud reaches one inverter before its neighbours; looks like a loss, is most likely light") for j, x in enumerate(g["dropped_cloud_edge_candidates"])]


TEC = [("JaSolar3", "series_resistance_or_shunt_loss", "controlled_intervention", "400 mohm in series or 165 ohm in parallel, fitted at dates no file gives"), ("NingboSolar", "module_damage", "documented_defect", "yellowing, ribbon break"),
       ("TrinaSolar", "module_damage", "documented_defect", "corrosion"), ("Atersa", "module_damage", "documented_defect", "microcracks, shorted cells"), ("Photowatt", "module_damage", "documented_defect", "cell cracks, ribbon break")]


def main():
    u, masks = utfpr(); ca, status = california(); eps = u + ca + md_ground() + md_canopy() + reunion() + georgia()
    eps += [episode(f"tecnalia:{m}", "tecnalia", j, t, e, False, None, None, f"tecnalia:{m}", "tecnalia", "case study only", what=w) for j, (m, t, e, w) in enumerate(TEC)]
    assert len({e["id"] for e in eps}) == len(eps); cases = [utfpr_case(u), california_case(ca, status)]
    C.OUT.joinpath("data").mkdir(parents=True, exist_ok=True); status.to_parquet(C.OUT / "data/ca_day_status.parquet", index=False)
    d = pd.DataFrame(eps); counts = d.groupby(["source", "type", "evidence"]).size().reset_index(name="n").to_dict("records")
    meta = dict(built_by="science/v6/data_register.py", unit="zero-based", utfpr_time="start and end are row counts at a nominal 1 Hz, not a clock; rows are missing overnight", ca_time="local midnight of the first and after the last labelled day, in UTC", counts=counts,
                ca_day_status=status.status.value_counts().to_dict(), ca_day_level=status.level.value_counts().to_dict(), utfpr_string_worked_on={f"string{k+1}": int(v) for k, v in pd.DataFrame(u).unit.value_counts().items()})
    C.save(C.OUT / "data/episodes.json", dict(meta=meta, episodes=eps, masks=masks, cases=cases)); return d, meta, cases


if __name__ == "__main__":
    d, meta, cases = main(); print(json.dumps(meta, indent=1)); print(json.dumps(cases, indent=1)); print(d[d.source.isin(["utfpr"])][["id", "unit", "start", "end", "light", "string1_over_before", "string2_over_before", "split"]].to_string())
    print(d[d.source == "ca_2107"][["id", "unit", "split", "level", "days", "ended_by", "outage"]].dropna(subset="days").to_string()); print(d[d.source == "md_ground"][["id", "start", "end", "level_vs_2015_17", "strings_equivalent", "restored"]].to_string())
