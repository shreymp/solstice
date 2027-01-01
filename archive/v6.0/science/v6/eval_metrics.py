"""v6 scoring rules. Hashed in results/v6/eval/protocol_lock.json before any v6 method was scored. Input adapters live in eval_score.py.

Times are decision times: the END of the newest interval a method had read. Alarms are {unit: sorted times}. Nothing here reads a method's settings.
"""
import numpy as np, pandas as pd
from scipy.stats import beta

SEED, DRAWS = 20261226, 4000
HEALTHY, FOLLOW, LATCH, SHARES, CAP = (.96, 1.04), 7, 24, (1, 3, 7, 14), 14   # DC ratio range, days, hours, days, days
day_td = pd.Timedelta("1D")


def exact(k, n, level=.95):
    """Clopper-Pearson. Used beside every count, because resampling 0 of n gives a range of zero width that means nothing."""
    a = (1 - level) / 2
    return [0. if k == 0 else float(beta.ppf(a, k, n - k + 1)), 1. if k == n else float(beta.ppf(1 - a, k + 1, n - k))] if n else [None, None]


def latch(t, gap):
    """Keep an alarm, then ignore everything for `gap` after it. One lasting event counts once per latch period."""
    out = []
    for x in sorted(t):
        if not out or x >= out[-1] + gap: out.append(x)
    return out


def boot(frame, group, fn, draws=DRAWS, seed=SEED):
    """95% range from resampling whole groups with replacement. fn(frame) -> number. Pairs stay together because both methods sit in the same row."""
    rng, G = np.random.default_rng(seed), list(frame.groupby(group, sort=True).indices.values())
    if len(G) < 2: return dict(value=float(fn(frame)), ci95=None, groups=len(G), note="one group: no range can be given")
    v = [fn(frame.iloc[np.concatenate([G[j] for j in rng.integers(0, len(G), len(G))])]) for _ in range(draws)]
    v = np.array(v, float); v = v[np.isfinite(v)]
    return dict(value=float(fn(frame)), ci95=[float(x) for x in np.quantile(v, [.025, .975])], groups=len(G), draws=int(len(v)))


def boot_mean(v, group, draws=DRAWS, seed=SEED):
    """boot() for a plain mean, the same draws without rebuilding a table each time."""
    t = pd.DataFrame(dict(v=np.asarray(v, float), g=np.asarray(group))).groupby("g", sort=True).v.agg(["sum", "size"]).to_numpy(float); n = len(t)
    if n < 2: return dict(value=float(np.mean(v)), ci95=None, groups=n, note="one group: no range can be given")
    rng = np.random.default_rng(seed); z = np.array([t[rng.integers(0, n, n)].sum(0) for _ in range(draws)])
    return dict(value=float(np.mean(v)), ci95=[float(x) for x in np.quantile(z[:, 0] / z[:, 1], [.025, .975])], groups=n, draws=draws)


def matched(a, b, factor=1.5):
    return bool(a > 0 and b > 0 and max(a, b) / min(a, b) <= factor)


def at_rate(curve, rate):
    """Detected share at a false-alarm rate, read along a method's own curve [(rate, share)]. None outside the measured range: no extrapolation."""
    c = sorted(curve); x = [p[0] for p in c]
    return float(np.interp(rate, x, [p[1] for p in c])) if c and x[0] <= rate <= x[-1] else None


def curve_gap(a, b, points=50):
    """Mean difference in detected share, a minus b, over the false-alarm range both curves cover. For methods whose points cannot be matched."""
    lo, hi = max(min(p[0] for p in a), min(p[0] for p in b)), min(max(p[0] for p in a), max(p[0] for p in b))
    if hi <= lo: return dict(gap=None, range=[lo, hi], note="the two curves share no false-alarm range")
    g = np.linspace(lo, hi, points); return dict(gap=float(np.mean([at_rate(a, x) - at_rate(b, x) for x in g])), range=[float(lo), float(hi)])


# ---------- Primary 1, California ----------

def day_kind(R, episodes, t0, t1):
    """Every device-day from t0 to t1 as 'healthy', 'loss' or 'unknown'. R: daily DC current ratio, index = local dates, columns = units from 0."""
    R = R[(pd.to_datetime(pd.Index(R.index)) >= t0) & (pd.to_datetime(pd.Index(R.index)) <= t1)]
    K = pd.DataFrame(np.where((R >= HEALTHY[0]) & (R <= HEALTHY[1]), "healthy", "unknown"), index=pd.to_datetime(pd.Index(R.index)), columns=R.columns)
    for e in episodes: K.loc[(K.index >= e["start"]) & (K.index <= e["end"]), e["unit"]] = "loss"
    return K


def score_ca(alarms, episodes, K, tz="America/Los_Angeles", stops=None):
    """One method. episodes: [{id, unit, start, end}] with local dates. K from day_kind. stops: optional {unit: set of dates with a full stop}, to explain false alarms."""
    rows, tally = [], []
    for u in K.columns:
        t = sorted(pd.Timestamp(x).tz_convert(tz) for x in alarms.get(u, []))
        n = dict(healthy=0, loss=0, unknown=0, by_stop=0, day_before=0); kept = latch(t, pd.Timedelta(hours=LATCH)); eve = {e["start"] - day_td for e in episodes if e["unit"] == u}
        for x in kept:
            # A decision at exactly midnight belongs to the day it finished reading.
            d = (x - pd.Timedelta("1s")).tz_localize(None).normalize()
            if d not in K.index: continue
            k = K.at[d, u]; n[k] += 1
            if k == "healthy": n["by_stop"] += bool(stops and d in stops.get(u, ())); n["day_before"] += d in eve
        tally.append(dict(unit=u, false=n["healthy"], in_loss=n["loss"], unknown=n["unknown"], false_with_full_stop=n["by_stop"], false_day_before_onset=n["day_before"],
                          healthy_days=int((K[u] == "healthy").sum()), unknown_days=int((K[u] == "unknown").sum()), loss_days=int((K[u] == "loss").sum())))
        for e in (e for e in episodes if e["unit"] == u):
            a = e["start"].tz_localize(tz); stop = min(e["end"] + day_td, e["start"] + CAP * day_td).tz_localize(tz)
            hit = [x for x in t if a < x <= stop]; pre = [x for x in t if a - 8 * day_td < x <= a - day_td]
            # Detection reads the raw alarms: a false alarm the day before must neither hide nor delay a real one.
            rows.append(dict(id=e["id"], unit=u, delay=(hit[0] - a) / day_td if hit else np.inf, first=str(hit[0]) if hit else None, fired_before=bool(pre)))
    return pd.DataFrame(rows), pd.DataFrame(tally)


def rate(T): return T["false"].sum() / max(T.healthy_days.sum(), 1)
def share(E, days=FOLLOW): return float((E.delay <= days).mean())
def med(E): return float(np.minimum(E.delay, CAP).median())        # a missed loss counts as CAP days, so missing can never look fast


def summary(E, T):
    n, k = len(E), int((E.delay <= FOLLOW).sum()); hit, bad, unk = int(T.in_loss.sum()), int(T["false"].sum()), int(T.unknown.sum())
    return dict(false_per_healthy_day=rate(T), false_alarms=bad, healthy_days=int(T.healthy_days.sum()), false_with_full_stop=int(T.false_with_full_stop.sum()), false_day_before_onset=int(T.false_day_before_onset.sum()),
                episodes=n, inverters=int(E.unit.nunique()), detected_7d=k, exact_ci95=exact(k, n), detected={f"{d}d": int((E.delay <= d).sum()) for d in SHARES}, missed=int(np.isinf(E.delay).sum()),
                median_delay_days_missed_as_14=med(E), alarmed_in_the_week_before=int(E.fired_before.sum()), alarms_in_loss=hit, alarms_on_unknown_days=unk, unknown_days=int(T.unknown_days.sum()),
                precision_known_days=hit / max(hit + bad, 1), precision_if_unknown_all_false=hit / max(hit + bad + unk, 1), recall_7d=k / max(n, 1), alarms_to_review=hit + bad + unk)


def compare(A, B, groups=None):
    """Method A minus method B on the same episodes and device-days, whole inverters resampled. A, B: (E, T) from score_ca.
    groups: {name: {episode id: group}}, extra ways to resample (outage, calendar). They never decide the verdict."""
    (Ea, Ta), (Eb, Tb) = A, B; E = Ea[["id", "unit", "delay"]].merge(Eb[["id", "delay"]], on="id", suffixes=("_a", "_b"), validate="1:1"); assert len(E) == len(Ea) == len(Eb)
    F = Ta[["unit", "false", "healthy_days"]].merge(Tb[["unit", "false"]], on="unit", suffixes=("_a", "_b")); both = np.isfinite(E.delay_a) & np.isfinite(E.delay_b)
    more7 = (E.delay_a <= FOLLOW).astype(float) - (E.delay_b <= FOLLOW); d7 = boot_mean(more7, E.unit); dm = boot(E, "unit", lambda x: np.minimum(x.delay_a, CAP).median() - np.minimum(x.delay_b, CAP).median())
    fa = boot(F, "unit", lambda x: (x.false_a.sum() - x.false_b.sum()) / x.healthy_days.sum()); m = matched(rate(Ta), rate(Tb))
    other = {k: boot_mean(more7, E.id.map(g)) for k, g in (groups or {}).items()}
    more = d7["ci95"] is not None and d7["ci95"][0] > 0; sooner = dm["ci95"] is not None and dm["ci95"][1] < 0 and d7["value"] >= 0
    return dict(matched=m, rates=[rate(Ta), rate(Tb)], detected_7d_difference=d7, median_delay_difference_days=dm, false_rate_difference=fa, detected_7d_difference_other_groups=other,
                only_a=E.id[(E.delay_a <= FOLLOW) & (E.delay_b > FOLLOW)].tolist(), only_b=E.id[(E.delay_b <= FOLLOW) & (E.delay_a > FOLLOW)].tolist(),
                lead_days_where_both_alarmed=dict(n=int(both.sum()), b_never=int((np.isfinite(E.delay_a) & np.isinf(E.delay_b)).sum()), median=float((E.delay_b - E.delay_a)[both].median()) if both.any() else None),
                verdict="not matched, curve only" if not m else "advantage" if more or sooner else "no advantage shown")


# ---------- UTFPR trials, seconds from the start of the file ----------

def score_trials(alarms, trials, healthy, latch_s=600, edge=60):
    """alarms: sorted decision seconds for string 2. trials: [{type, start_s, end_s, day}]. healthy: boolean Series, index = START second of each 10 s step, label 0, in light, edges already removed."""
    t = np.asarray(sorted(alarms), float); rows = []
    for e in trials:
        hit = t[(t > e["start_s"]) & (t <= e["end_s"])]; pre = t[(t > e["start_s"] - 120) & (t <= e["start_s"])]
        rows.append(dict(type=e["type"], day=e["day"], start_s=e["start_s"], length_s=e["end_s"] - e["start_s"], delay_s=float(hit[0] - e["start_s"]) if len(hit) else np.inf, already_on=bool(len(pre))))
    step = int(healthy.index[1] - healthy.index[0]); ok = set(healthy.index[healthy.to_numpy()])
    bad = [x for x in latch(t.tolist(), latch_s) if (int(x) - 1) // step * step in ok]
    return pd.DataFrame(rows), dict(false_alarms=len(bad), healthy_hours=float(healthy.sum() * step / 3600), false_per_healthy_hour=len(bad) / max(healthy.sum() * step / 3600, 1e-9), at_s=bad)


# ---------- Primary 2, recovery ----------

def score_recovery(X, method):
    """X: rows {id, kind, cluster, method, act, days}. act: 'close' (recommends closing), 'hold' (loss seen again, a person looks), 'open' (undecided at day 7)."""
    out = {}
    for kind, x in X[X.method == method].groupby("kind"):
        n = len(x); c, h = int((x.act == "close").sum()), int((x.act == "hold").sum())
        out[kind] = dict(n=n, clusters=int(x.cluster.nunique()), closed=c, held=h, undecided=n - c - h, to_a_person=n - c, closed_ci95=exact(c, n), held_ci95=exact(h, n), closed_group_ci95=boot_mean(x.act == "close", x.cluster)["ci95"],
                         median_days_to_close=float(x.days[x.act == "close"].median()) if c else None, median_days_to_hold=float(x.days[x.act == "hold"].median()) if h else None)
    return out


def compare_recovery(X, a, b, kind):
    """a minus b on the same alerts, clusters resampled whole (weeks in Maryland, inverters in California)."""
    p = X[X.method == a].merge(X[X.method == b], on=["id", "kind", "cluster"], suffixes=("_a", "_b"), validate="1:1"); p = p[p.kind == kind]
    f = lambda act: boot_mean((p.act_a == act).astype(float) - (p.act_b == act), p.cluster); both = p[(p.act_a == "close") & (p.act_b == "close")]
    return dict(n=len(p), clusters=int(p.cluster.nunique()), held_difference=f("hold"), closed_difference=f("close"), days_to_close_difference_where_both=boot_mean(both.days_a - both.days_b, both.cluster) if len(both) else None,
                only_a_held=int(((p.act_a == "hold") & (p.act_b != "hold")).sum()), only_b_held=int(((p.act_b == "hold") & (p.act_a != "hold")).sum()), only_a_closed=p.id[(p.act_a == "close") & (p.act_b != "close")].tolist(), only_b_closed=p.id[(p.act_b == "close") & (p.act_a != "close")].tolist())
