"""v6 physics tests: does each suspected defect behave the way its mechanism says? Runs after data_register.py.

usage: .venv/bin/python science/v6/physics_tests.py [a b c d e f tecnalia]   -> results/v6_1/data/physics.json
Every result carries n devices, n episodes, an effect with a 95% interval (independent units resampled whole) and a plain statement of circularity.
"""
import json, subprocess, sys, warnings
import numpy as np, pandas as pd
import common as C
from benchmark import canopy_beam

warnings.filterwarnings("ignore"); REG = json.loads((C.OUT / "data/episodes.json").read_text()); EP = pd.DataFrame(REG["episodes"])
rnd = lambda x, k=4: [rnd(v, k) for v in x] if isinstance(x, (list, tuple, np.ndarray)) else None if x is None or not np.isfinite(x) else round(float(x), k)


def boot(groups, stat, n=2000):
    """groups: {independent unit: rows}. stat gets the resampled rows. Returns [estimate, low, high]."""
    rng, k = np.random.default_rng(C.SEED), list(groups); b = [stat(pd.concat([groups[k[j]] for j in rng.integers(0, len(k), len(k))])) for _ in range(n)]
    return rnd([stat(pd.concat(list(groups.values()))), *np.nanquantile(b, [.025, .975])])


by = lambda d, c: {k: g for k, g in d.groupby(c)}


# ---------------------------------------------------------------- a, b: UTFPR
def utfpr_trials():
    """Each trial against the same string's own quiet minutes just before and after (20 to 260 rows from the edge, label 0 or 4), so the fixed 3 to 4% offset between the two current sensors cancels."""
    r = C.utfpr_raw(); lab = r.f_nv.to_numpy(); out = []
    for e in EP[EP.source == "utfpr"].itertuples():
        a, b, u = int(e.start), int(e.end), int(e.unit) + 1; o = 3 - u; q = np.r_[a - 260:a - 20, b + 20:b + 260]; q = q[np.isin(lab[q], (0, 4))]; h = r.iloc[q]; w = r.iloc[max(a + 30, b - 480):b - 10]      # the first trial ramps for 10 minutes, so use the last 8
        dv0, kp = (h[f"vdc{u}"] - h[f"vdc{o}"]).median(), ((h[f"vdc{u}"] * h[f"idc{u}"]) / (h[f"vdc{o}"] * h[f"idc{o}"])).median(); v, i, vo, io = (w[f"{c}{n}"].median() for n in (u, o) for c in ("vdc", "idc"))
        rat = lambda c: float((w[f"{c}{u}"] / w[f"{c}{o}"]).median() / (h[f"{c}{u}"] / h[f"{c}{o}"]).median())
        out.append(dict(id=e.id, type=e.type, day=e.split, light=w.irr.median(), i=i, i_other=io, dv=vo + dv0 - v, dp=vo * io * kp - v * i, v_ratio=rat("vdc"), i_ratio=rat("idc"), p_ratio=float((v * i) / (vo * io * kp)), v_healthy=vo + dv0))
    return pd.DataFrame(out)


def test_a():
    t = utfpr_trials(); t = t[t.type == "series_resistance"]; t["ohm"] = t.dv / t.i; g = by(t, "day"); slope = lambda x, y: float(np.polyfit(np.log(x), np.log(y), 1)[0])

    def held_out(col, p):                                               # fit y = c * current**p without a day, predict that day
        e = []
        for d in t.day.unique():
            tr, te = t[t.day != d], t[t.day == d]; c = (tr[col] * tr.i ** p).sum() / (tr.i ** (2 * p)).sum(); e.append(te[col] - c * te.i ** p)
        return rnd(np.sqrt(np.mean(np.concatenate(e) ** 2)), 2)
    return dict(claim="power lost to added resistance grows with current squared", n_devices=1, n_episodes=len(t), n_days=int(t.day.nunique()), current_range_A=rnd([t.i.min(), t.i.max()], 2), light_range=rnd([t.light.min(), t.light.max()], 0),
                ohm_from_power=boot(g, lambda z: (z.dp / z.i ** 2).median()), ohm_note="two estimates that disagree: volts lost over amps reads low if the tracker moves its operating point, and the 2% drop in current says it did. The value is not published", implied_ohm=boot(g, lambda z: z.ohm.median()), implied_ohm_range=rnd([t.ohm.min(), t.ohm.max()], 2), power_kept=boot(g, lambda z: z.p_ratio.median()), voltage_kept=boot(g, lambda z: z.v_ratio.median()), current_kept=boot(g, lambda z: z.i_ratio.median()),
                without_first_trial=(lambda z: dict(why="its voltage and current drift for the first 10 minutes, cause not recorded, and the two strings were not level before it", current_range_A=rnd([z.i.min(), z.i.max()], 2), implied_ohm=boot(by(z, "day"), lambda q: q.ohm.median()), exponent_power=boot(by(z, "day"), lambda q: slope(q.i, q.dp)), exponent_voltage=boot(by(z, "day"), lambda q: slope(q.i, q.dv))))(t[t.day != "day9"]),
                exponent_power=boot(g, lambda z: slope(z.i, z.dp)), exponent_voltage=boot(g, lambda z: slope(z.i, z.dv)),
                held_out_day_error=dict(power_W={k: held_out("dp", p) for k, p in (("constant", 0), ("linear in current", 1), ("current squared", 2))}, voltage_V={k: held_out("dv", p) for k, p in (("constant", 0), ("linear in current", 1))}),
                circular="partly: power is voltage times current, so current is on both sides of the power fit. The voltage fit uses two different sensors.", trials=[{k: v if k == "id" else rnd(v, 3) for k, v in x.items()} for x in t[["id", "light", "i", "dv", "ohm", "dp", "p_ratio"]].to_dict("records")])


def test_b():
    t = utfpr_trials(); s, o = t[t.type == "short_circuit"].copy(), t[t.type == "open_circuit"].copy(); s["modules"] = 8 * (1 - s.v_ratio); g = by(s, "day")
    return dict(claim="a short takes away the voltage of one or two modules; an open string carries no current", short=dict(n_devices=1, n_episodes=len(s), n_days=int(s.day.nunique()), modules_lost=boot(g, lambda z: z.modules.median()), range=rnd([s.modules.min(), s.modules.max()], 2), current_kept=boot(g, lambda z: z.i_ratio.median()), power_kept=boot(g, lambda z: z.p_ratio.median()), one_module_excluded=bool(s.modules.min() > 1.5)),
                open=dict(n_devices=int(o.id.map(EP.set_index("id").unit).nunique()), n_episodes=len(o), n_days=int(o.day.nunique()), current_kept_max=rnd(o.i_ratio.max()), string_1=int((o.id.map(EP.set_index("id").unit) == 0).sum()), string_2=int((o.id.map(EP.set_index("id").unit) == 1).sum())), circular="no for shorts (label from the experimenters' protocol, voltage measured). For opens the string that was opened is read from the current itself, because the file does not name it.")


# ---------------------------------------------------------------- c: California, label = DC current, outcome = AC power
BINS = [.05, .1, .2, .3, .4, .5, .6, .7, .73, 1.2]


def test_c():
    P, env, s, day, d = C.site("ca_2107"); st = pd.read_parquet(C.OUT / "data/ca_day_status.parquet"); L = st.pivot(index="day", columns="device", values="status"); L.index = pd.Index(L.index); dd = pd.Index(np.asarray(day)); ok = (L.reindex(dd) == "healthy").to_numpy(); X = P.to_numpy(float)
    H = np.where(ok, X, np.nan); rows = []; dt = pd.to_datetime(pd.Series(np.asarray(day))).to_numpy()
    for e in EP[(EP.source == "ca_2107") & (EP.type == "string_loss") & (EP.level == "5/6")].itertuples():
        u = int(e.unit); others = np.delete(np.arange(24), u); a, b = (np.datetime64(pd.Timestamp(t).tz_convert("America/Los_Angeles").tz_localize(None)) for t in (e.start, e.end))
        lost, before = (dt >= a) & (dt < b), (dt >= a - np.timedelta64(45, "D")) & (dt < a) & ok[:, u]
        for name, k in (("lost", lost), ("before", before)):
            z = H[k][:, others]; m = np.where(np.isfinite(z).sum(1) >= 5, np.nanmedian(z, 1), np.nan); y = X[k, u]; g = np.isfinite(m) & np.isfinite(y) & (m > .05)
            rows.append(pd.DataFrame(dict(id=e.id, unit=u, state=name, bin=np.digitize(m[g], BINS) - 1, r=y[g] / m[g], m=m[g])))
    q = pd.concat(rows).groupby(["unit", "id", "bin", "state"]).r.agg(["median", "size"]).unstack(); q = q[(q["size"]["lost"] >= 12) & (q["size"]["before"] >= 12)]; q = pd.DataFrame(dict(loss=1 - q["median"]["lost"] / q["median"]["before"], n=q["size"]["lost"])).reset_index()
    out = {f"{BINS[b]:.2f} to {BINS[b+1]:.2f}": dict(loss=boot(by(z, "unit"), lambda v: v.loss.median()), n_episodes=len(z), n_devices=int(z.unit.nunique()), n_intervals=int(z.n.sum())) for b, z in q.groupby("bin")}
    mid = q[q.bin.between(1, 5)]; per = mid.groupby(["unit", "id"]).loss.agg(lambda v: v.max() - v.min()).reset_index()
    line = lambda z: float(np.polyfit(np.array(BINS)[z.bin.to_numpy()] + .05, z.loss, 1)[0])
    return dict(claim="one string of six missing costs the same share of output at every level", expected_loss=rnd(1 / 6), n_devices=int(q.unit.nunique()), n_episodes=int(q.id.nunique()), loss_by_output_of_healthy_neighbours=out, slope_loss_per_unit_output_10_to_60_percent=boot(by(mid, "unit"), line), spread_within_episode=rnd(per.loss.median()),
                circular="partly: the label (daily DC current at 80 to 87% of the others, middle light only) fixes the average size near one sixth. The outcome is a different sensor, AC power, and the label says nothing about whether the share is the same in dim and in full sun, so the flatness is a real test.", note="output is normalised to 37.2 kW of panels; the inverter tops out at 27.6 kW, 0.74 on this scale")


# ---------------------------------------------------------------- d: shadow and direct light at the same total light
def matched_beam(z, cells, unit, lo=.3, hi=.6):
    """Loss under mostly direct light minus loss under mostly scattered light, inside cells of equal total light and sun position."""
    z = z[(z.q < lo) | (z.q > hi)].assign(sun=lambda v: v.q > hi); c = z.groupby(cells + ["sun"]).loss.transform("size"); both = z.groupby(cells).sun.transform("nunique") == 2; z = z[both]
    if not len(z): return None
    def eff(v):
        a = v.groupby(cells + ["sun"]).loss.agg(["mean", "size"]).unstack().dropna()
        if not len(a) or a["size"].shape[1] < 2: return np.nan
        w = np.minimum(a["size"][True], a["size"][False]); return float(((a["mean"][True] - a["mean"][False]) * w).sum() / w.sum())
    return dict(extra_loss_in_direct_light=boot(by(z, unit), eff, 500), loss_direct=rnd(z[z.sun].loss.mean()), loss_scattered=rnd(z[~z.sun].loss.mean()), n_cells=int(z.groupby(cells).ngroups), n_intervals_direct=int(z.sun.sum()), n_intervals_scattered=int((~z.sun).sum()), n_days=int(z.day.nunique()), n_groups=int(z[unit].nunique()))


def test_d():
    P, env, s, day, d = C.site("md_canopy"); q = canopy_beam(d, day, "measured")[0]; f = C.stream("md_canopy", 0); poa = ((d.poa_east + d.poa_west) / 2).to_numpy(); out = {}; odd = pd.factorize(np.asarray(day))[0] % 2 == 1
    base = pd.DataFrame(dict(day=[str(x) for x in np.asarray(day)], q=q, poa=poa, el=f.el, az=f.az, y=f.y, ref=f.ref, odd=odd)); base["week"] = pd.to_datetime(base.day).dt.to_period("W").astype(str)
    base = base[(base.ref > .03) & (base.el > 5) & base.y.notna() & base.q.notna() & (base.poa > 50)]; base["loss"] = 1 - base.y / base.ref; base["pe"], base["pa"], base["pl"] = base.el // 3, base.az // 6, base.poa // 50
    m = base[base.odd & (base.q > .6)].groupby(["pe", "pa"]).loss.agg(["median", "size"]); shaded = m.index[(m["median"] > .15) & (m["size"] >= 30)]; clear = m.index[(m["median"].abs() < .03) & (m["size"] >= 30)]        # where the shadow falls is learned on odd days, the test uses even days
    ev = base[~base.odd].set_index(["pe", "pa"], drop=False); ev.index.names = [None, None]
    for name, ix in (("sun positions the building shades", shaded), ("control: sun positions it does not", clear)): out[name] = matched_beam(ev[ev.index.isin(ix)].reset_index(drop=True), ["pe", "pa", "pl"], "week")
    r = pd.read_parquet(C.ROOT / "data/work/re_reunion_1min.parquet"); r = r.asfreq("1min"); raw = r.fault; g = r.resample("5min").mean().where(r.p2.resample("5min").count() >= 4); g["day"] = g.index.tz_convert("Etc/GMT-4").strftime("%Y-%m-%d"); bad = set(raw[raw > 0].index.tz_convert("Etc/GMT-4").strftime("%Y-%m-%d"))
    g["ratio"], g["q"] = g.p1 / g.p2, (1 - g.dti / g.gti).clip(0, 1); g = g[(g.p2 > 60) & (g.gti > 100) & g.ratio.notna() & g.q.notna()]; edges = [60, 200, 500, 900, 1400, 5000]; mid = g[~g.day.isin(bad)].groupby(pd.cut(g[~g.day.isin(bad)].p2, edges)).ratio.median(); g["loss"] = 1 - g.ratio / pd.cut(g.p2, edges).map(mid).astype(float)
    rows = []
    for e in EP[(EP.source == "re_reunion") & EP.exclude.isna()].itertuples():
        z = g.loc[pd.Timestamp(e.start) + pd.Timedelta("5min"): pd.Timestamp(e.end) - pd.Timedelta("10min")]; rows.append(z.assign(id=e.id, trial=e.trial, pl=z.gti // 100))
    z = pd.concat(rows); z["kind"] = np.where(z.trial == 1, "whole array covered", np.where(z.trial < 3, "whole modules covered", np.where(z.trial < 4, "part of a module covered", "moving shadow from an object")))
    out["La Reunion trials"] = {k: matched_beam(v.reset_index(drop=True), ["trial", "pl"], "id") for k, v in z.groupby("kind")}; h = g[~g.day.isin(bad)].assign(pl=lambda v: v.gti // 100, one=0); out["La Reunion, control: days with nothing covered"] = matched_beam(h.reset_index(drop=True), ["one", "pl"], "day")
    return dict(claim="a shadow costs power only when light is direct, at the same total light", adjudicator="NIST: a pyrheliometer that no method reads. La Reunion: a shaded-ring diffuse sensor.", n_devices={"NIST carport": 1, "La Reunion": 1}, n_buildings=1, results=out, circular="no: direct light comes from its own instrument, loss from power against neighbours. Where the shadow falls was mapped on odd days and tested on even days.", n_shaded_cells=len(shaded), caution="La Reunion cells match total light and trial type, not sun position, so the time of day a moving shadow falls is not controlled. Trials with whole or part modules covered have no cell with both kinds of light.")


# ---------------------------------------------------------------- e and TECNALIA modules
TEC = ["JaSolar3", "NingboSolar", "TrinaSolar", "Atersa", "Photowatt"]


def tecnalia():
    out, box = {}, C.WORK / "tecnalia"
    if not (box / "data_Photowatt/data_Photowatt.csv").exists(): box.mkdir(parents=True, exist_ok=True); subprocess.run(["tar", "-xf", C.ROOT / "data/raw/tecnalia/TECNALIA.rar", "-C", box, "--strip-components", "1"], check=True)      # bsdtar, on every Mac, reads rar
    for m in TEC:
        d = pd.read_csv(C.WORK / f"tecnalia/data_{m}/data_{m}.csv", sep=";"); d.index = pd.to_datetime(d.Fecha); d = d.replace(-9999, np.nan)
        z = pd.DataFrame(dict(g=d["Front GPOA (W/m²)"], p=d["Pmpp (W)"], v=d["Vmpp(V)"], i=d["Impp(A)"], ff=d["FF"], voc=d["Voc(A)"], isc=d["Isc(A)"], tm=d["Temp. Mod (°C)"]))
        frozen = z.duplicated(["p", "v", "i"]) & (z.p > 0); z[frozen] = np.nan; z.attrs["frozen"] = int(frozen.sum()); out[m] = z      # the file repeats its last reading, often all night with light still "on"; an exact repeat of all three is not a measurement
    return out


def test_tecnalia():
    """Is there a date when 400 mohm went in, or 165 ohm? Look for a step in JaSolar3 against the median of the other four."""
    D = tecnalia(); day = lambda s: s.groupby(s.index.date).median().where(s.groupby(s.index.date).count() >= 4); R = {}
    for d in D.values(): d["perf"] = d.p / d.g
    for name, col, lo, hi in (("bright fill factor (400 mohm in series)", "ff", 600, 2000), ("dim fill factor (165 ohm across)", "ff", 60, 150), ("bright output per light (400 mohm in series)", "perf", 600, 2000), ("dim output per light (165 ohm across)", "perf", 60, 150)):
        F = pd.DataFrame({m: day(d[(d.g >= lo) & (d.g < hi) & (d[col] > 0)][col]) for m, d in D.items()}); F = 100 * F / F.median() if col == "perf" else F; rel = (F.JaSolar3 - F.drop(columns="JaSolar3").median(axis=1)).dropna(); v = rel.to_numpy()
        step = np.array([np.median(v[i:i + 7]) - np.median(v[i - 7:i]) for i in range(7, len(v) - 7)]); j = int(np.argmax(abs(step))); low = rel.nsmallest(3)
        R[name] = dict(unit="points" if col == "ff" else "percent of usual output", days=len(v), median=rnd(np.nanmedian(F.JaSolar3), 2), relative_median=rnd(np.median(v), 2), relative_1_to_99_percent=rnd(np.quantile(v, [.01, .99]), 2), biggest_week_to_week_step=rnd(step[j], 2), on=str(rel.index[j + 7]), lowest_days={str(k): rnd(x - np.median(v), 1) for k, x in low.items()})
    i, v = 9.5, 33.16; R["expected_step_points"] = {"400 mohm in series, full sun": rnd(-100 * .4 * i ** 2 / (9.98 * 40.53), 1), "165 ohm across, 100 W/m2": rnd(-100 * (v ** 2 / 165) / (.998 * 40.53 * .93), 1)}
    R["expected_output_loss_percent"] = {"400 mohm in series, full sun": rnd(-100 * .4 * i ** 2 / 315, 1), "165 ohm across, 100 W/m2": rnd(-100 * (v ** 2 / 165) / 31.5, 1)}; R["frozen_rows_dropped"] = {m: d.attrs["frozen"] for m, d in D.items()}; R["datasheet_fill_factor"] = rnd(100 * 315 / (9.98 * 40.53), 1); R["intervals"] = len(D["JaSolar3"]); R["cadence_minutes"] = D["JaSolar3"].index.to_series().diff().dt.total_seconds().div(60).value_counts().to_dict(); return R


def test_e():
    D = tecnalia(); R = {}
    for m, d in D.items():
        d = d[(d.g > 60) & (d.ff > 0)]; perf = d.p / d.g; dk = d.index.date; f = lambda lo, hi, x: x[(d.g >= lo) & (d.g < hi)]
        z = pd.DataFrame(dict(day=dk, dim=(d.g < 150), bright=(d.g > 700), perf=perf, ff=d.ff)); z = z[z.dim | z.bright]; g = by(z, "day")
        R[m] = dict(dim_over_bright_output_per_light=boot(g, lambda v: v[v.dim].perf.median() / v[v.bright].perf.median(), 300), fill_factor_dim=rnd(f(60, 150, d.ff).median(), 1), fill_factor_bright=rnd(f(700, 2000, d.ff).median(), 1), n_days=len(g))
    return dict(claim="current leaking across a module costs a larger share in dim light", n_devices=1, n_episodes=1, modules=R, circular="output per light is a runtime quantity. Fill factor comes from the curve tracer and is used only to judge it.", verdict="consistent with leakage in one damaged module (Photowatt), but nobody measured its shunt resistance, so this is a case study and not a labelled shunt fault")


# ---------------------------------------------------------------- f: how often does a loss that is still there go quiet
def mask_rows(y, ref, day, k, step_run, id_, group, extra=None):
    """Ordinary detector: 15 minutes at least 10% under the neighbours while they make 20% or more. k marks intervals inside the labelled loss."""
    on = pd.Series((ref >= .2) & (y <= .9 * ref) & np.isfinite(y)); fire = (on.rolling(step_run).sum() == step_run).to_numpy(); fire = pd.Series(fire[::-1]).rolling(step_run, min_periods=1).max().to_numpy()[::-1] > 0          # mark the whole run, not only its end
    z = pd.DataFrame(dict(id=id_, group=group, day=np.asarray(day), fire=fire, bright=ref >= .2, low=(y <= .9 * ref)))[k & (ref > .02) & np.isfinite(y)]; return z


def mask_summary(z):
    d = z.groupby(["group", "id", "day"]).fire.agg(["any", "mean"]).reset_index(); d["next"] = d.groupby("id")["any"].shift(-1); s = []
    for i, v in z.groupby("id"):
        x = v.fire[v.bright].to_numpy(); c = np.flatnonzero(np.diff(x.astype(int)) == -1) + 1; s.append(dict(id=i, group=v.group.iloc[0], fired=bool(x.any()), quiet_spells=len(c), came_back=int(sum(x[j:].any() for j in c))))
    s = pd.DataFrame(s); g = by(z, "group"); one = len(g) < 5; g = by(z.assign(b=z.id.astype(str) + z.day.astype(str)), "b") if one else g; q = lambda c: boot(g, c, 300)
    return dict(n_devices=int(z.group.nunique()), n_episodes=int(z.id.nunique()), n_intervals=len(z), n_days=len(d), resampled="days" if one else "devices", quiet_share_of_daylight_intervals=q(lambda v: 1 - v.fire.mean()), quiet_share_when_neighbours_make_20_percent=q(lambda v: 1 - v[v.bright].fire.mean()), loss_under_10_percent_when_bright=q(lambda v: 1 - v[v.bright].low.mean()),
                quiet_whole_days=rnd(1 - d["any"].mean()), alarm_day_followed_by_a_quiet_day=rnd((d[d["any"]].next == False).mean()), episodes_never_fired=int((~s.fired).sum()), bright_quiet_spells=int(s.quiet_spells.sum()), bright_quiet_spells_where_it_fired_again=int(s.came_back.sum()), median_bright_quiet_spells_per_episode=rnd(s.quiet_spells.median(), 1))


longest = lambda b: int(b.groupby((~b).cumsum()).sum().max())


def test_f():
    out, rows = {}, []; dt = lambda x: pd.Timestamp(x)
    for u, g in EP[(EP.source == "ca_2107") & (EP.type == "string_loss") & (EP.lead_in == "3 healthy days")].groupby("unit"):
        f = C.stream("ca_2107", int(u)); rows += [mask_rows(w.y.to_numpy(), w.ref.to_numpy(), w.day, np.ones(len(w), bool), 3, e.id, e.group) for e in g.itertuples() for w in [f.loc[dt(e.start): dt(e.end) - pd.Timedelta("5min")]]]
    out["California, strings (label: DC current)"] = mask_summary(pd.concat(rows))
    rows = []
    for u, g in EP[(EP.source == "md_ground") & (EP.type == "string_loss")].groupby("unit"):
        f = C.stream("md_ground", int(u)); rows += [mask_rows(w.y.to_numpy(), w.ref.to_numpy(), w.day, np.ones(len(w), bool), 3, e.id, e.group) for e in g.itertuples() for w in [f.loc[dt(e.start): dt(e.end) - pd.Timedelta("5min") if isinstance(e.end, str) else f.index[-1]]]]
    out["Maryland ground, strings (CIRCULAR label: same power channel)"] = mask_summary(pd.concat(rows))
    r = pd.read_parquet(C.ROOT / "data/work/re_reunion_1min.parquet").asfreq("1min"); g = r.resample("5min").mean().where(r.p2.resample("5min").count() >= 4); cap = float(g.p2.quantile(.999)); h = g[(g.fault.fillna(0) == 0) & (g.p2 > .2 * cap)]; k = float((h.p1 / h.p2).median()); dy = g.index.tz_convert("Etc/GMT-4").date; g["dy"] = dy
    rows = [mask_rows(w.p1.to_numpy() / k / cap, w.p2.to_numpy() / cap, w.dy, np.ones(len(w), bool), 3, e.id, "re:inverter1") for e in EP[(EP.source == "re_reunion") & EP.exclude.isna()].itertuples() for w in [g.loc[dt(e.start): dt(e.end)]]]
    out["La Reunion, shading trials (documented)"] = mask_summary(pd.concat(rows))
    P, env, s, day, d = C.site("md_canopy"); f = C.stream("md_canopy", 0); q = canopy_beam(d, day, "measured")[0]; z = pd.DataFrame(dict(pe=f.el // 3, pa=f.az // 6, loss=1 - f.y / f.ref, q=q, ref=f.ref, odd=pd.factorize(np.asarray(day))[0] % 2 == 1)); m = z[z.odd & (z.q > .6) & (z.ref > .03) & (f.el > 5)].groupby(["pe", "pa"]).loss.agg(["median", "size"]); cells = set(m.index[(m["median"] > .15) & (m["size"] >= 30)])
    k = np.array([c in cells for c in zip(z.pe, z.pa)]) & ~z.odd.to_numpy(); v = mask_rows(f.y.to_numpy(), f.ref.to_numpy(), day, k, 3, "building shadow", "md_canopy:building"); out["Maryland carport, building shadow, even days, only at sun positions it shades"] = mask_summary(v)
    f = C.stream("utfpr", 1); g0 = C.stream("utfpr", 0); rows = []
    for e in EP[EP.source == "utfpr"].itertuples():
        w = (f if e.unit == 1 else g0).loc[int(e.start) + 10: int(e.end) - 10]; rows.append(dict(type=e.type, day=e.split, under=float((w.y > .9 * w.ref).mean()), longest_10pct_run_s=10 * longest(w.y <= .9 * w.ref), ratio=float((w.y / w.ref).median())))
    t = pd.DataFrame(rows); out["UTFPR trials (documented)"] = {a: dict(n_episodes=len(b), power_ratio=boot(by(b, "day"), lambda v: v.ratio.median(), 500), share_of_readings_less_than_10_percent_low=boot(by(b, "day"), lambda v: v.under.mean(), 500), trials_with_a_15_minute_run=int((b.longest_10pct_run_s >= 900).sum()), longest_run_s=int(b.longest_10pct_run_s.max())) for a, b in t.groupby("type")}
    return dict(claim="a loss that is still there often drops below the ordinary alarm and then shows again", detector="15 minutes at least 10% under neighbours while they make 20% or more", denominator="every daylight interval inside a labelled loss with both readings present and neighbours above 2%, quiet ones included", sites=out, note="UTFPR trials last about 10 minutes, so a 15 minute alarm is censored there, not slow")


UNSUPPORTED = {"soiling": "no soiling sensor, wash record or rain-gauge label at any site; a slow fall shared by all neighbours is invisible to a neighbour comparison", "degradation": "needs years of stable irradiance and a date; the only labelled 'degradation' is a resistor (UTFPR). TECNALIA modules were damaged before the record starts",
               "bypass diode": "needs voltage of a single module or string with a dated failure; no source has one. A UTFPR short of two modules looks the same on voltage, so the two cannot be told apart", "cracked cells": "seen only by imaging. TECNALIA names cracked modules but gives no onset and no undamaged twin. Never inferred from power",
               "inverter faults": "California and Georgia stops have no work orders or fault codes, so a stop cannot be split into fault, trip, maintenance or logger", "intermittent damage": "no source documents a real intermittent fault. Repeating stops in Georgia are inferred", "shunt loss, labelled": "TECNALIA 165 ohm trial has no date and no visible step; PV-Fault-DS226 mixes shunt with series and kept no intervention times"}

TESTS = dict(a=test_a, b=test_b, c=test_c, d=test_d, e=test_e, f=test_f, tecnalia=test_tecnalia)

if __name__ == "__main__":
    out = C.OUT / "data/physics.json"; R = json.loads(out.read_text()) if out.exists() else {}
    for k in sys.argv[1:] or TESTS: R[k] = TESTS[k](); print(k, json.dumps(R[k], indent=1), flush=True)
    R["unsupported"] = UNSUPPORTED; C.save(out, R)
