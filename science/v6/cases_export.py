"""Write the measured recordings the v6 pages open: app/data/v6_1/cases/*.json. Run: .venv/bin/python science/v6/cases_export.py

THE RULES, written 2026-12-26 before any v6 detector or score existed:
  a  UTFPR, first series-resistance trial on the last day that has all three trial types (docs/V6_CONTRACT.md).
  d  its control: same day, same length, label normal and 10 minutes from every label change, median sunlight closest to the trial's.
  c  California, first `ca_episodes` loss from 2021-06-15 on, 14 days or longer, with a restoration date; order: start, then inverter.
  b  its control: same inverter, whole excerpt 30 days earlier if DC ratio healthy, else 30 days after restoration.
  e  A MISS. California losses from 2021-06-15 on, in order of start then inverter: the first that the shipped v6 detector did not flag
     within 7 days. If it flagged all of them: the first healthy inverter-day in that period (day, then inverter) with a v6 alarm.
  f  INCONCLUSIVE. Same order, not used above: the first loss with no confirmed restoration date, so nobody can say when it ended.
Letters are neutral on purpose. The page must not tell the viewer which recording is the control.
Everything that gives the answer away sits in `label`. The page reads it only after the viewer commits.
"""
import json, sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
import common as c
from features import peers_of
from detect_decide import past_shares
from detect_features import DAY, ca, electrical, neighbour
from detect_rules import latch, rearm
from labels import ca_daily, ca_episodes

SPEC = json.loads((c.ROOT / "app/data/v6_1/detector.json").read_text()); TRUE = {}      # TRUE: alarm times from the whole stream, for the parity test
EP = json.loads((c.OUT / "data/episodes.json").read_text()); PICKS = {x["case"]: x for x in EP["cases"]}
APP = c.ROOT / "app/data/v6_1/cases"; COLS = ["y", "ref", "spread", "light", "v", "i", "v_ref", "i_ref", "el"]; TZ = "America/Los_Angeles"
LEAD, AFTER, TAIL = 3, 4, 9                    # California days shown before the first day, after it, and kept after the end (the retest watch lasts 7)
WARM_DAYS, WARM_S, c_step = 21, 3 * 3600, 300               # rows the engine reads before the visible part. tests/v6_view.test.js checks they are enough
CA = dict(site="Farm Solar Array, Arbuckle, California", noun="inverter", tz=TZ, step=300, source="PVDAQ system 2107", licence="CC BY 4.0",
          url="https://oedi-data-lake.s3.amazonaws.com/pvdaq/2023-solar-data-prize/2107_OEDI/", resolution="5 minutes, AC power", light_kind="Brightness estimate, 0 to 1",
          method="This inverter's AC power against the median of its nearest neighbors, up to eight, target left out. Brightness is estimated from the neighbors, scaled by the 60 days before.")
BR = dict(site="UTFPR university plant, Brazil", noun="string", tz=None, step=10, source="UTFPR photovoltaic fault dataset (Lazzaretti and others, 2020)", licence="Apache 2.0",
          url="https://www.mdpi.com/1424-8220/20/17/4688", resolution="1 second, shown as 10-second medians, DC current and voltage", light_kind="Measured sunlight, W/m²",
          method="This string of 8 modules against the plant's one other string of 8. The file has no clock, so times count from the start of the recording.")


def column(x):
    return [None if not np.isfinite(v) else float(f"{v:.5g}") for v in np.asarray(x, float)]


def write(key, unit, f, t, scan, label, P=None, **about):
    """f: rows of common.stream(). t: seconds. scan: (first, one past last) visible second. None in a column means no reading."""
    assert (np.diff(t) == about["step"]).all(), key
    cols = {k: (column(f[k]) if f[k].notna().any() else None) for k in COLS}
    rec = dict(key=key, unit=unit + 1, t0=int(t[0]), n=len(t), scan=[int(np.searchsorted(t, s)) for s in scan], **about, **cols, P=None, P_from=None, label=label)
    if P is not None: rec["P_from"] = rec["scan"][0]; rec["P"] = [column(P[j].to_numpy()[rec["P_from"]:]) for j in P]     # each neighbour, for the retest's learned range
    (APP / f"{key}.json").write_text(json.dumps(rec, separators=(",", ":"), allow_nan=False)); print(key, about["site"], "unit", unit + 1, "rows", len(t), "scan", rec["scan"], {k: v for k, v in label.items() if k != "note"})


def both_clocks(r):
    """Did the ordinary alarm (15 minutes in a row 10% under neighbours at 20% or more) fire in the visible part, after a labelled start?"""
    y, ref = (pd.Series(r[k], dtype=float) for k in ("y", "ref")); need = round(900 / r["step"]); k = np.flatnonzero(((ref >= .2) & (y <= .9 * ref)).rolling(need).sum() == need)
    return bool(r["label"]["start"] is not None and any(r["scan"][0] <= j < r["scan"][1] and r["t0"] + j * r["step"] >= r["label"]["start"] for j in k))


def whole_california(u):
    """Alarm times (reading starts) of the shipped v6 detector over inverter u's whole stream."""
    p = SPEC["neighbour"]["points"][SPEC["neighbour"]["default"]]; x = neighbour(ca(u)); t = x.t.to_numpy(); return t[latch(t, (x.e.rolling(p["window"]).median() >= p["threshold"]).to_numpy())]


def brazil():
    f, p = c.utfpr(1), PICKS["electrical_defect"]; a, ctl, n = p["start"] // 10 * 10, p["control"]["start"], -(-(p["end"] - p["start"]) // 10) * 10; dawn = f.index[f.day == f.day.loc[a]][0]
    x = electrical(f); q = x.dp.to_numpy(); TRUE["a"] = TRUE["d"] = f.index.to_numpy(float)[rearm(f.index.to_numpy(float), q >= SPEC["electrical"]["threshold"], np.isfinite(q))]
    for key, s, label in (("a", a, dict(type="series_resistance", evidence="controlled_intervention", start=p["start"], end=p["end"], onset="Known to the second", title="The experimenters added a resistance to this string",
                                       note="A resistor bank was switched in between two modules for just under ten minutes. The resistance value is not in the file. An alarm that needs 15 minutes could not have fired, however good or bad it is.")),
                          ("d", ctl, dict(type=None, evidence="unknown", start=None, end=None, onset="None", title="Nothing was done to this string here", control_of="a",
                                          note="Control. Same string, same day, same length, with the closest sunlight. The experimenters' label says normal operation and no label changes within ten minutes."))):
        lo = max(dawn, s - 600 - WARM_S); g = f.loc[lo:s + n + 230]
        write(key, 1, g, g.index.to_numpy(), (s - 600, s + n + 240), {**label, "source_seconds": [int(s), int(s + n)], "median_sunlight": round(float(f.light.loc[s:s + n - 10].median()), 1),
              "uncertainty": "One plant, one string, a scripted trial in strong sun. It says nothing about weak light or other plants.", "wait": "Not tested. The trial ended by script, so there is nothing to retest."}, pair="a", where=None, cal=past_shares(1, int(g.index[0])), **BR,
              exclusions=["Switching flickers of 1 to 3 seconds next to the trials are not counted as events.", "The file counts rows at about one a second. It has no date and no clock."])


def california():
    d = c.site("ca_2107")[4]; daily = ca_daily(d); ep = ca_episodes(daily).sort_values(["start", "circuit"]); ep = ep[pd.to_datetime(ep.start) >= pd.Timestamp("2021-06-15")]
    one = lambda x: dict(unit=int(x.circuit) - 1, start=pd.Timestamp(x.start), end=pd.Timestamp(x.end), restored=pd.Timestamp(x.restored) if x.restored else None, level=x.level)
    pick = one(next(x for x in ep.itertuples() if x.days >= 14 and x.restored)); q = PICKS["commit_reveal_recover"]; assert (pick["unit"], pick["start"].tz_localize(TZ)) == (q["unit"], pd.Timestamp(q["start"]))
    healthy = lambda u, a, b: daily[u + 1].loc[a.date():b.date()].dropna().between(.96, 1.04).all()
    def blank(u, s):
        """The visible days on which DC current could not be judged. They are unknown, not healthy."""
        x = daily[u + 1].reindex([q.date() for q in pd.date_range(s - pd.Timedelta(days=LEAD), periods=LEAD + AFTER)]); g = [f"{q:%b} {q.day}" for q in x.index[x.isna()]]; assert x.dropna().between(.96, 1.04).all()
        return f" {' and '.join(g)} could not be judged, so nobody knows about {'that day' if len(g) == 1 else 'those days'}." if g else ""
    def excerpt(key, e, shift, label, pair):
        u, s = e["unit"], e["start"] + pd.Timedelta(days=shift); stop = (e["restored"] or e["end"]) + pd.Timedelta(days=shift + TAIL); at = lambda q: q.tz_localize(TZ)
        g = c.stream("ca_2107", u).loc[at(s - pd.Timedelta(days=LEAD + WARM_DAYS)):at(stop)].iloc[:-1]; t = g.index.as_unit("s").asi8
        write(key, u, g, t, [at(s + pd.Timedelta(days=k)).timestamp() for k in (-LEAD, AFTER)], label, P=c.site("ca_2107")[0].iloc[:, peers_of(u, 24)].reindex(g.index), pair=pair, where=dict(lat=38.996306, lon=-122.134111), **CA, exclusions=["Neighbors with no reading are left out of the median. Fewer than three means no comparison.", "DC current defines the label, so no page or method reads it."])
    lab = lambda e, title, note: dict(type="string_loss", evidence="inferred_electrical", start=int(e["start"].tz_localize(TZ).timestamp()), end=int((e["end"] + pd.Timedelta(days=1)).tz_localize(TZ).timestamp()), restored=None if e["restored"] is None else int(e["restored"].tz_localize(TZ).timestamp()),
                                      onset="Known to the day, not the hour", uncertainty=unc, wait="Restoration is dated by three healthy days of DC current in a row." if e["restored"] is not None else "No return is confirmed.", level=round(e["level"], 3), title=title, note=note)
    why = "The inverter's DC current, a separate channel, dropped to about five sixths of the others. That fits one string of six going missing. No work order confirms it."
    unc = "The label is inferred. Its start is good to one day, so a lead of a few hours means nothing."
    excerpt("c", pick, 0, lab(pick, "One string's worth of current went missing", why), "c")
    shift = -30 if healthy(pick["unit"], pick["start"] - pd.Timedelta(days=30 + LEAD), pick["restored"] - pd.Timedelta(days=30 - TAIL)) else (pick["restored"] - pick["start"]).days + 30
    excerpt("b", pick, shift, dict(type=None, evidence="unknown", start=None, end=None, restored=None, onset="None", title="DC current was normal on every day that could be judged", control_of="c", note=f"Control. The same inverter {abs(shift)} days {'earlier' if shift < 0 else 'after restoration'}. Its DC current stayed within 4% of the others on every day that could be judged.{blank(pick['unit'], pick['start'] + pd.Timedelta(days=shift))}", uncertainty="Healthy here means DC current looked normal. Nobody inspected the inverter.", wait="Not needed. Nothing was lost."), "c")
    TRUE["b"] = TRUE["c"] = whole_california(pick["unit"]); score = [one(x) for x in ep.itertuples()]; W = {u: whole_california(u) for u in range(24)}; sec = lambda q: q.tz_localize(TZ).timestamp()
    # e: a miss by the shipped detector, or, if it flagged every loss, its first false alarm. An alarm is dated by the END of its reading.
    miss = [e for e in score if not any(sec(e["start"]) < t + c_step <= sec(e["start"]) + 7 * DAY for t in W[e["unit"]])]
    if miss: excerpt("e", miss[0], 0, lab(miss[0], "One string's worth of current went missing", why + " This recording is here because v6 did not flag it within seven days."), "e"); TRUE["e"] = W[miss[0]["unit"]]
    else:
        lost = {(int(x.circuit) - 1, q.date()) for x in ca_episodes(daily).itertuples() for q in pd.date_range(x.start, x.end)}; day = lambda t: pd.Timestamp(t + c_step - 1, unit="s", tz="UTC").tz_convert(TZ).date()
        d0, u = min((day(t), u) for u in W for t in W[u] if day(t) >= pd.Timestamp("2021-06-15").date() and .96 <= daily[u + 1].get(day(t), np.nan) <= 1.04 and (u, day(t)) not in lost); s = pd.Timestamp(d0); TRUE["e"] = W[u]
        excerpt("e", dict(unit=u, start=s, end=s, restored=None), 0, dict(type=None, evidence="unknown", start=None, end=None, restored=None, onset="None", title="DC current was normal on every day that could be judged", uncertainty="Healthy here means DC current looked normal. Nobody inspected the inverter.", wait="Not needed. Nothing was lost.",
                note=f"This recording is here because v6 was wrong. It flagged all {len(score)} labelled losses in this period, so the rule takes its first false alarm instead. The inverter had just come back from a loss. v6 judges the last {SPEC['neighbour']['points'][SPEC['neighbour']['default']]['window']} usable readings, and after days without a fair comparison most of those were still from before the return.{blank(u, s)}"), "e")
    f = next(e for e in score if e["restored"] is None and e not in miss[:1]); r = next(x for x in EP["episodes"] if x["source"] == "ca_2107" and x["unit"] == f["unit"] and pd.Timestamp(x["start"]) == f["start"].tz_localize(TZ)); TRUE["f"] = W[f["unit"]]
    excerpt("f", f, 0, {**lab(f, "One string's worth of current went missing", why + " This recording is here because its end is unclear."), "wait": f"Not settled. The record says: {r['ended_by']}. So the current did come back, but the day it did is not confirmed. After the last labelled day nobody can say who was right."}, "f")


def samples():
    """Two CSV files for the "Your file" page: nine inverters, 17 days from 15 June 2022, one with a labelled loss from 27 June. The second is broken on purpose."""
    P = c.site("ca_2107")[0]; at = lambda q: pd.Timestamp(q).tz_localize(TZ); g = (P.iloc[:, 7:16] * 37.2).loc[at("2022-06-15"):at("2022-07-02")].iloc[:-1].round(2); g.columns = [f"Inverter {x} kW" for x in "ABCDEFGHI"]
    g.index = g.index.tz_convert(TZ).strftime("%Y-%m-%d %H:%M"); g.index.name = "timestamp"; out = c.ROOT / "app/data/v6_1/samples"; g.to_csv(out / "sample.csv")
    b = g.iloc[:288 * 5].astype(object); b["Inverter C kW"] = b["Inverter C kW"] * 1000; b.iloc[100:140, 6] = "offline"; b = b.reset_index(); b.loc[200:204, "timestamp"] = "not a time"; b = pd.concat([b.iloc[:300], b.iloc[290:]]); b.to_csv(out / "flawed.csv", index=False)


if __name__ == "__main__":
    APP.mkdir(parents=True, exist_ok=True); brazil(); california(); samples()
    fix = {}
    for p in sorted(APP.glob("?.json")): r = json.loads(p.read_text()); lo, hi = (r["t0"] + k * r["step"] for k in r["scan"]); fix[r["key"]] = [int(t) for t in TRUE[r["key"]] if lo <= t < hi]
    (c.ROOT / "tests/fixtures_v6/case_alarms.json").write_text(json.dumps(fix)); print("whole-stream alarms", fix)
    # What the menu may say before anyone commits: place, length and the opening line. `clocks`: the pair has both an ordinary alarm and a labelled start,
    # decided for the pair, because a different opening line would give the control away.
    R = {p.stem: json.loads(p.read_text()) for p in sorted(APP.glob("?.json"))}; span = lambda r: (r["scan"][1] - r["scan"][0]) * r["step"]
    (APP / "index.json").write_text(json.dumps([dict(key=k, pair=r["pair"], name=f"Recording {k.upper()}", clocks=both_clocks(R[r["pair"]]), about=f"{r['site'].split(', ')[-1]}, " + (f"{span(r) // 86400} days" if r["tz"] else f"{round(span(r) / 60)} minutes")) for k, r in R.items()], indent=1))
