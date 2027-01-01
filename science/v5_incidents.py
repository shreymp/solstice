"""v5 step 5: do inverters stop together more than chance allows, and does the site's revenue meter agree that power was lost? Writes results/v5/incidents.json.

Nothing here names a cause. A 'fresh' stop starts within 30 minutes of normal output. A long outage restarts as a new run every sunny morning, so all of its
later runs would line up with other long outages by the clock alone. Only fresh stops are tested against chance.
"""
import json
import numpy as np, pandas as pd
from v5_score import Bench, Site, folds, OUT, ROOT

rng = np.random.default_rng(20261223); NEAR = 3; KW = 37.2


def runs(S):
    out = []
    for u in range(S.U):
        x = np.diff(np.r_[0, S.low[:, u].astype(int), 0]); a, b = np.flatnonzero(x == 1), np.flatnonzero(x == -1); k = b - a >= 3; up = np.isfinite(S.A[:, u]) & np.isfinite(S.ref[:, u]) & (S.A[:, u] >= .8 * S.ref[:, u]) & (S.ref[:, u] >= .1)
        out += [(u, i, j, bool(up[max(0, i - 6):i].any())) for i, j in zip(a[k], b[k])]
    return pd.DataFrame(out, columns=["unit", "a", "b", "fresh"])


def together(u, a):
    """Share of stops with another inverter's stop starting within 15 minutes."""
    o = np.argsort(a, kind="stable"); a, u = a[o], u[o]; lo, hi = np.searchsorted(a, a - NEAR), np.searchsorted(a, a + NEAR, "right"); return np.array([len(set(u[i:j]) - {x}) for i, j, x in zip(lo, hi, u)]), o


def groups(r):
    """Incidents: stops linked when they start within 15 minutes of each other or overlap in time."""
    r = r.sort_values("a").reset_index(drop=True); g, end, last, k = [], -1, -10**9, -1
    for x in r.itertuples():
        if not (x.a < end or x.a - last <= NEAR): k += 1; end = -1
        g.append(k); end = max(end, x.b); last = x.a
    return r.assign(incident=g)


def main():
    S = Site("ca_2107", wide=True); idx = pd.to_datetime(S.t0 + 300 * np.arange(S.n), unit="s", utc=True).tz_convert("America/Los_Angeles"); day = idx.normalize().tz_localize(None); dn = ((day - day[0]).days).to_numpy(); first = np.r_[0, np.flatnonzero(np.diff(dn)) + 1]; begin = dict(zip(dn[first], first))
    out = np.nansum(np.where(np.isfinite(S.ref), S.ref, 0), 1) / S.U; perday = np.bincount(dn, weights=out); third = np.searchsorted(np.quantile(perday, [1 / 3, 2 / 3]), perday); r = runs(S); R = dict(version="v5-incidents-1", stop_runs=len(r), fresh_stops=int(r.fresh.sum()))
    f = r[r.fresh].reset_index(drop=True); u, a = f.unit.to_numpy(), f.a.to_numpy(); real = (together(u, a)[0] > 0).mean(); real_all = (together(r.unit.to_numpy(), r.a.to_numpy())[0] > 0).mean()
    d = dn[a]; tod = a - np.array([begin[x] for x in d]); days = np.arange(perday.size); cand = {x: np.array([y for y in days[max(0, x - 30):x + 31] if third[y] == third[x] and y in begin]) for x in np.unique(d)}; key = u * 10000 + d; ky, inv = np.unique(key, return_inverse=True); kd = ky % 10000; null = []
    for _ in range(300):
        new = np.array([cand[x][rng.integers(len(cand[x]))] for x in kd])[inv]; b = np.array([begin[x] for x in new]) + tod; null.append((together(u, b)[0] > 0).mean())
    null = np.array(null); R["starts_together"] = dict(real_share=float(real), chance_mean=float(null.mean()), chance_high_97_5=float(np.quantile(null, .975)), chance_max=float(null.max()), draws=len(null), share_if_all_runs_counted=float(real_all), test="whole days moved within 30 days and within the same third of daily site output, per inverter")
    # A harder test: keep every stop on its own day and move that inverter's day by 30 to 180 minutes. Hot or bright days can no longer explain a match.
    same = []
    for _ in range(300): k = (rng.integers(6, 37, len(ky)) * rng.choice([-1, 1], len(ky)))[inv]; same.append((together(u, a + k)[0] > 0).mean())
    same = np.array(same); R["starts_together_same_day"] = dict(chance_mean=float(same.mean()), chance_high_97_5=float(np.quantile(same, .975)), chance_max=float(same.max()), draws=len(same), test="same day, each inverter's stops moved together by 30 to 180 minutes")
    n, o = together(u, a); size = np.empty(len(u), int); size[o] = n + 1; R["fresh_stops_by_size"] = {k: int(v) for k, v in zip(("alone", "2 to 5 together", "6 or more together"), (np.sum(size == 1), np.sum((size > 1) & (size < 6)), np.sum(size >= 6)))}
    # Electrical signature while stopped, and weather against the same clock time on nearby days
    q = pd.read_parquet(ROOT / "data/work/ca_2107_5min.parquet"); q = q[~q.index.duplicated()].asfreq("5min"); V = np.column_stack([q[f"vdc{i}"] if f"vdc{i}" in q else np.full(S.n, np.nan) for i in range(1, 25)]); v = V[a + 2, u]; T = q.t_amb.to_numpy(); sig = np.where(np.isnan(v), "no voltage channel", np.where(v < 20, "DC voltage also zero", np.where(v > 600, "DC voltage present", "in between")))
    dT = np.array([T[i] - np.nanmedian(T[np.clip(np.arange(i - 14 * 288, i + 14 * 288 + 1, 288), 0, S.n - 1)]) for i in a]); L = np.where(size == 1, "alone", np.where(size < 6, "2 to 5 together", "6 or more together"))
    R["signature"] = pd.crosstab(L, sig).to_dict("index"); R["warmer_than_nearby_days_C"] = {k: round(float(np.nanmedian(dT[L == k])), 2) for k in np.unique(L)}; hr = idx[a].hour; R["start_hour_local"] = {str(h): int((hr == h).sum()) for h in range(6, 20)}; big = groups(r); bs = big.groupby("incident").agg(units=("unit", "nunique"), a=("a", "min"), b=("b", "max")); R["largest_incidents"] = [dict(start=str(idx[x.a])[:16], units=int(x.units), hours=round((x.b - x.a) / 12, 1)) for x in bs.sort_values("units", ascending=False).head(5).itertuples()]
    # Does the kind of original stop go with later repeats? Description only.
    B = Bench("ca_2107"); E, F = folds(B); te = F["C"][1]; lab, _, c = B.labels("W1"); al, un = B.E.alert.to_numpy(), B.E.unit.to_numpy(); cnt = (S.low[al] & S.low[al - 1] & S.low[al - 2]).sum(1); vv = V[al, un]; T_ = {}
    for nm, mask in {"stopped alone": cnt == 1, "2 to 5 stopped": (cnt > 1) & (cnt < 6), "6 or more stopped": cnt >= 6, "DC voltage present": vv > 600, "DC voltage also zero": vv < 20}.items():
        T_[nm] = {w: dict(episodes=int(mask[k].sum()), closed=int((mask[k] & (lab[k] != "open")).sum()), quiet=int((mask[k] & (lab[k] == "quiet")).sum()), repeat=int((mask[k] & (lab[k] == "repeat")).sum())) for w, k in (("earlier", F["C"][0]), ("the 434", te))}
    R["one_day_watch_by_original_stop"] = T_
    R["meter"] = meter(S, r, V, idx, B, te); (OUT / "incidents.json").write_text(json.dumps(R, indent=1, default=str)); print(json.dumps(R, indent=1, default=str))


def meter(S, r, V, idx, B, te):
    """The revenue meter is separate hardware. If a zero were only a logging fault, the meter would still show that inverter's share."""
    m = pd.read_csv(ROOT / "data/raw/2107/2107_meter_15m_data.csv", index_col=0, parse_dates=True).iloc[:, 0]; ix = m.index.tz_localize("America/Los_Angeles", ambiguous="NaT", nonexistent="NaT"); m = m[~ix.isna()]; m.index = ix[~ix.isna()].tz_convert("UTC"); m = m[~m.index.duplicated()]
    n = S.n // 3 * 3; q = lambda x: x[:n].reshape(-1, 3, *x.shape[1:]).mean(1); t = pd.to_datetime(S.t0 + 900 * np.arange(n // 3), unit="s", utc=True); A = q(np.where(np.isfinite(S.A), S.A, np.nan)) * KW; ref = q(S.ref) * KW; dark = q(S.low.astype(float)) == 1; M = m.reindex(t).to_numpy(); ac = A.sum(1); exp = np.where(dark, ref, 0).sum(1); clean = (q(S.low.astype(float)).sum(1) == 0) & (ac > 100) & np.isfinite(M) & (M > 0)
    ratio = pd.Series(np.where(clean, M / np.where(ac > 0, ac, np.nan), np.nan)).rolling(96 * 30, center=True, min_periods=50).median().to_numpy(); extra = M / ratio - ac    # power on the meter that no inverter reported
    def share(u, a, b):
        k = np.arange(-(-a // 3), b // 3); k = k[(k < len(M))]; k = k[dark[k, u] & np.isfinite(extra[k])] if len(k) else k
        return np.nan if len(k) < 2 else float(extra[k].sum() / exp[k].sum())
    def pretend(u, a, b):   # a running inverter whose readings we delete: the meter must still show it
        k = np.arange(-(-a // 3), b // 3); k = k[k < len(M)]; k = k[clean[k] & np.isfinite(ratio[k])] if len(k) else k
        return np.nan if len(k) < 2 else float((M[k] / ratio[k] - (ac[k] - A[k, u])).sum() / A[k, u].sum()) if A[k, u].sum() > 5 else np.nan
    L = r[r.b - r.a >= 9]; x = np.array([share(z.unit, z.a, z.b) for z in L.itertuples()]); pick = L.sample(min(3000, len(L)), random_state=1); p = np.array([pretend(int(z.unit), max(0, int(z.a) - 288 * 20), max(0, int(z.b) - 288 * 20)) for z in pick.itertuples()])
    say = lambda v: dict(tested=int(np.isfinite(v).sum()), median_share_seen=round(float(np.nanmedian(v)), 3), meter_agrees_power_was_lost=round(float((v[np.isfinite(v)] < .5).mean()), 3)); vz = np.array([V[int(z.a) + 2, int(z.unit)] for z in L.itertuples()])
    out = dict(rule="share of the missing power that the site meter still recorded. Near 0: really lost. Near 1: only the reading was lost.", all_stops_of_45_minutes=say(x), dc_voltage_zero=say(x[vz < 20]), dc_voltage_present=say(x[vz > 600]), control_running_inverter_deleted=dict(tested=int(np.isfinite(p).sum()), median_share_seen=round(float(np.nanmedian(p)), 3), wrongly_called_lost=round(float((p[np.isfinite(p)] < .5).mean()), 3)))
    al = B.E.iloc[te]; z = []
    for e in al.itertuples():
        y = r[(r.unit == e.unit) & (r.a <= e.alert) & (r.b > e.alert)]; z.append(share(e.unit, y.a.iloc[0], y.b.iloc[0]) if len(y) else np.nan)
    out["original_stops_in_the_434"] = say(np.array(z)); lab, at, _ = B.labels("W5"); z = []
    for i in te[lab[te] == "repeat"]: y = r[(r.unit == B.E.unit.iat[i]) & (r.a <= at[i]) & (r.b > at[i])]; z.append(share(int(B.E.unit.iat[i]), y.a.iloc[0], y.b.iloc[0]) if len(y) else np.nan)
    out["later_repeats_after_a_5_day_watch"] = say(np.array(z)); return out


if __name__ == "__main__": main()
