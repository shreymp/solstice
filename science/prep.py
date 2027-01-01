"""Turn immutable raw files into compact, attributable parquet tables in data/work.

Every table is indexed by UTC timestamp at the START of its interval. Gaps stay NaN; nothing is interpolated.
"""
import pathlib, sys, zipfile
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, WORK = ROOT / "data/raw", ROOT / "data/work"
YEARS = (2015, 2016, 2017, 2018)


def _nist_year(a):
    loc, year, cols = a
    z = zipfile.ZipFile(RAW / f"nist/{loc}_1min_{year}.zip")
    out = [pd.read_csv(z.open(n), usecols=lambda c: c == "TIMESTAMP" or c in cols) for n in sorted(z.namelist()) if n.endswith(".csv")]
    d = pd.concat(out, ignore_index=True)
    d.index = pd.to_datetime(d.pop("TIMESTAMP"), utc=True)
    return d


def nist():
    jobs = {
        "Ground": {**{f"ShuntPDC_kW_Avg_{i}": f"p{i}" for i in range(1, 8)}, "Pyra2_Wm2_Avg": "poa", "Pyra1_Wm2_Avg": "ghi",
                   "RefCell1_Wm2_Avg": "poa_cell", "AmbTemp_C_Avg": "t_amb", "WindSpeedAve_ms": "wind", "InvPAC_kW_Avg": "inv_ac",
                   "InvOpStatus_Avg": "inv_status", **{f"RTD_C_Avg_{i}": f"tmod{i}" for i in range(1, 10)}},
        "Canopy": {**{f"ShuntPDC_kW_Avg_{i}": f"p{i}" for i in range(1, 8)}, "Pyra1_Wm2_Avg": "poa_west", "Pyra3_Wm2_Avg": "poa_east",
                   "Pyra2_Wm2_Avg": "ghi", "AmbTemp_C_Avg": "t_amb", "WindSpeedAve_ms": "wind", "InvPAC_kW_Avg": "inv_ac",
                   **{f"RTD_C_Avg_{i}": f"tmod{i}" for i in range(1, 10)}},
        "WS_1": {"Pyrh1_Wm2_Avg": "dni1", "Pyrad1_Wm2_Avg": "dhi1", "Pyra1_Wm2_Avg": "ghi1", "SolarZenith_deg_Avg": "zen",
                 "SolarAzFromSouth_deg_Avg": "azs"},
        "WS_2": {"Pyrh2_Wm2_Avg": "dni2", "Pyrad2_Wm2_Avg": "dhi2", "Pyra2_Wm2_Avg": "ghi2", "TrackerState_Min": "trk", "SnowDepth_cm_Avg": "snow"},
    }
    for loc, m in jobs.items():
        d = pd.concat(_nist_year((loc, y, set(m))) for y in YEARS).rename(columns=m).sort_index()
        dup = int(d.index.duplicated().sum())
        d = d[~d.index.duplicated()].astype("float32")
        d.to_parquet(WORK / f"nist_{loc.lower()}_1min.parquet")
        print(loc, len(d), "dups", dup, d.index.min(), d.index.max(), d.isna().mean().round(3).to_dict(), flush=True)


def ca2107():
    R = RAW / "2107"
    v = pd.read_csv(R / "2107_electrical_data.csv", index_col=0, parse_dates=True)
    ren = {}
    for c in v:
        n = int(c[4:6])
        for k, s in (("ac_power", "p"), ("dc_current", "idc"), ("dc_voltage", "vdc")):
            if k in c:
                ren[c] = f"{s}{n}"
    v = v[list(ren)].rename(columns=ren)
    # 103.7 kW and 105.3 kW samples on 27.6 kW inverters are impossible: set to missing and count.
    bad = v.filter(regex=r"^p\d") > 33
    print("impossible power samples", int(bad.sum().sum()))
    v[bad.columns] = v[bad.columns].mask(bad)
    # Local wall clock with DST. The repeated autumn hour cannot be resolved, so it is dropped.
    ix = v.index.tz_localize("America/Los_Angeles", ambiguous="NaT", nonexistent="NaT")
    v = v[~ix.isna()]
    v.index = ix[~ix.isna()].tz_convert("UTC")
    e = pd.read_csv(R / "2107_environment_data.csv", index_col=0, parse_dates=True)
    e.columns = ["t_amb_f", "wind_mph", "wdir"]
    ix = e.index.tz_localize("America/Los_Angeles", ambiguous="NaT", nonexistent="NaT")
    e = e[~ix.isna()]; e.index = ix[~ix.isna()].tz_convert("UTC")
    v["t_amb"] = ((e.t_amb_f - 32) / 1.8)[~e.index.duplicated()].reindex(v.index, method="ffill", tolerance=pd.Timedelta("15min"))
    v["wind"] = (e.wind_mph * 0.44704)[~e.index.duplicated()].reindex(v.index, method="ffill", tolerance=pd.Timedelta("15min"))
    p = pd.read_csv(R / "2107_irradiance_data.csv", index_col=0, parse_dates=True).iloc[:, 0]
    ix = p.index.tz_localize("America/Los_Angeles", ambiguous="NaT", nonexistent="NaT")
    p = p[~ix.isna()]; p.index = ix[~ix.isna()].tz_convert("UTC")
    v["poa"] = p[~p.index.duplicated()].reindex(v.index)
    v = v[~v.index.duplicated()].sort_index().astype("float32")
    v.to_parquet(WORK / "ca_2107_5min.parquet")
    print("ca", v.shape, v.index.min(), v.index.max(), flush=True)


def reunion():
    R = RAW / "reunion"
    def rd(f, **k):
        d = pd.read_csv(R / f, **k)
        d.index = pd.to_datetime(d.pop("time").str.slice(0, 19)).dt.tz_localize("UTC") - pd.Timedelta("4h")
        return d
    a = rd("dt2_electrical_production_inverter_1_with_faults.csv", usecols=["time", "Fault", "Ia", "Pg", "Va"])
    b = rd("dt3_electrical_production_inverter_2.csv", usecols=["time", "Ia", "Pg", "Va"])
    r = lambda s, f="mean": getattr(s.resample("1min"), f)()
    d = pd.DataFrame({"p1": r(a.Pg), "p2": r(b.Pg), "i1": r(a.Ia), "i2": r(b.Ia), "v1": r(a.Va), "v2": r(b.Va), "fault": r(a.Fault, "max"),
                      "p2_sd": r(b.Pg, "std"), "p2_min": r(b.Pg, "min"), "p2_max": r(b.Pg, "max"), "n_e": r(b.Pg, "count")})
    parts = []
    for c in pd.read_csv(R / "dt1_solar_and_meteorological_measurement.csv", chunksize=6_000_000):
        c.index = pd.to_datetime(c.pop("time").str.slice(0, 19)).dt.tz_localize("UTC") - pd.Timedelta("4h")
        g = c.resample("1min")
        parts.append(pd.concat([g[["DTI", "GTI", "TA", "TPV"]].sum(min_count=1), g.GTI.count().rename("n_s")], axis=1))
    s = pd.concat(parts); s = s.groupby(level=0).sum(min_count=1)
    for k, n in (("DTI", "dti"), ("GTI", "gti"), ("TA", "t_amb"), ("TPV", "tmod")):
        d[n] = s[k].div(s.n_s.where(s.n_s > 0)).reindex(d.index)
    d["n_s"] = s.n_s.reindex(d.index)
    d = d[d[["p2", "gti"]].notna().any(axis=1)].astype("float32")
    d.to_parquet(WORK / "re_reunion_1min.parquet")
    print("reunion", d.shape, d.index.min(), d.index.max(), d.isna().mean().round(3).to_dict(), flush=True)


def _ga_clock(ix, dst):
    if dst:   # PROTOCOL Part 2b: only if the fixed-offset check shows a seasonal one-hour step
        return ix.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("UTC")
    return ix.tz_localize("Etc/GMT+5").tz_convert("UTC")


def ga9069_dst():
    ga9069(dst=True)


def ga9069(dst=False):
    """Georgia. Fixed UTC-5 from the metadata offset. Prints only what PROTOCOL Part 1 rule 1 allows."""
    import re
    f = RAW / "9069/9069_electrical_ac.csv"
    head = list(pd.read_csv(f, nrows=0).columns)
    col = {c: f"p{int(re.match(r'inverter_(\d+)_', c).group(1))}" for c in head if re.match(r"inverter_\d+_ac_power_\(kw\)", c)}
    print("inverter power columns", len(col), "| time column", head[0])
    v = pd.concat(c.set_index(head[0]) for c in pd.read_csv(f, usecols=[head[0], *col], chunksize=200_000)).rename(columns=col)
    v.index = _ga_clock(pd.to_datetime(v.index), dst)
    v = v[v.index.notna()]
    v = v[~v.index.duplicated()].sort_index()[[f"p{i}" for i in range(1, 41)]].astype("float32")
    imp = (v > 1.2 * 825) | (v < -20)
    v = v.mask(imp)
    e = pd.read_csv(RAW / "9069/9069_environment_data.csv", index_col=0, parse_dates=True)
    print("environment columns", list(e.columns)[:12])
    e.index = _ga_clock(e.index, dst)
    e = e[e.index.notna()]
    e = e[~e.index.duplicated()].sort_index()
    pick = lambda w: next((c for c in e if w in c.lower()), None)
    for name, w in (("t_amb", "ambient"), ("wind", "wind_speed")):
        c = pick(w)
        v[name] = pd.to_numeric(e[c], errors="coerce").reindex(v.index, method="ffill", tolerance=pd.Timedelta("15min")).astype("float32") if c else np.nan
    v.to_parquet(WORK / "ga_9069_5min.parquet")
    P = v[[f"p{i}" for i in range(1, 41)]]
    step = v.index.to_series().diff().value_counts().head(3).to_dict()
    n20 = (P.notna().sum(axis=1) >= 20)
    good = n20.groupby(v.index.tz_convert("Etc/GMT+5").date).sum()
    tot = P.sum(axis=1, min_count=20); t = v.index
    from solar import position
    day = t.tz_convert("Etc/GMT+5").date
    h = (t.tz_convert("Etc/GMT+5").hour + t.tz_convert("Etc/GMT+5").minute / 60).to_numpy()
    el, _ = position(t.as_unit("s").astype("int64").to_numpy(), 33.6762, -83.676)
    c = pd.DataFrame({"w": tot.clip(lower=0).to_numpy(), "h": h, "s": np.clip(np.sin(np.radians(el)), 0, None)})
    g = c.dropna().groupby(np.asarray(day)[c.w.notna()])
    off = g.apply(lambda x: (x.w * x.h).sum() / max(x.w.sum(), 1e-9) - (x.s * x.h).sum() / max(x.s.sum(), 1e-9))
    off = off[(g.size() > 200) & (g.w.sum() > 0)]
    print("rows", len(v), "range", v.index.min(), v.index.max(), "steps", step)
    print("missing share", round(float(P.isna().mean().mean()), 4), "impossible values", int(imp.sum().sum()))
    print("days with 20+ inverters for 200+ intervals", int((good >= 200).sum()), "of", len(good))
    print("clock: center of energy minus solar noon, minutes, median and 5-95%", (60 * off.quantile([.5, .05, .95])).round(1).tolist())
    mo = pd.to_datetime(pd.Series(off.index)).dt.month.to_numpy()
    print("same, median by month", (60 * off.groupby(mo).median()).round(0).to_dict())


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    for f in sys.argv[1:] or ("nist", "ca2107", "reunion"):
        globals()[f]()
