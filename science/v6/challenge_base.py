"""Challenge review, shared pieces. Written from docs/V6_*.md, reading the prepared site table directly. Imports no detect_*, eval_*, common or labels code.
Run this file first: it rebuilds the streams and labels under data/work/v6_1/challenge (about 3 minutes)."""
import json, pathlib, pickle
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = ROOT / "results/v6_1/challenge"; TMP = ROOT / "data/work/v6_1/challenge"; TZ = "America/Los_Angeles"; DAY = 86400
FIT_END = pd.Timestamp("2021-06-01", tz="UTC").timestamp(); FIT_LABEL_END = pd.Timestamp("2021-06-01"); S0, S1 = pd.Timestamp("2021-06-15"), pd.Timestamp("2023-11-07"); N = 24


def save(name, obj):
    OUT.mkdir(parents=True, exist_ok=True); (OUT / f"{name}.json").write_text(json.dumps(obj, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x)))


def farm():
    """Raw five-minute table on a full grid. Rating 37.2 kW is the site file's number."""
    d = pd.read_parquet(ROOT / "data/work/ca_2107_5min.parquet"); d = d[~d.index.duplicated()].asfreq("5min"); return d


def unit_frame(d, u, P=None):
    """t (start, s), y, ref = median of the 8 nearest-numbered inverters (3 or more present), spread = their quartile range."""
    P = d[[f"p{i}" for i in range(1, N + 1)]].to_numpy(float) / 37.2 if P is None else P
    near = sorted(sorted((j for j in range(N) if j != u), key=lambda j: (abs(j - u), j))[:8]); X = P[:, near]; n = np.isfinite(X).sum(1)
    with np.errstate(all="ignore"):
        import warnings; warnings.simplefilter("ignore"); a, m, b = np.nanpercentile(X, [25, 50, 75], axis=1)
    m = np.where(n >= 3, m, np.nan); return pd.DataFrame(dict(t=d.index.as_unit("s").asi8.astype(float), y=P[:, u], ref=m, spread=b - a))


def dc_labels(d):
    """Daily DC-current ratio and runs at five sixths, from the definition in docs: median over intervals with farm-median current 8 to 45 A, 6 or more readings."""
    I = d[[f"idc{i}" for i in range(1, N + 1)]].to_numpy(float); m = np.nanmedian(I, axis=1); k = (m > 8) & (m < 45); R = pd.DataFrame(np.where(k[:, None], I / np.where(m > 0, m, np.nan)[:, None], np.nan)); day = d.index.tz_convert(TZ).tz_localize(None).normalize()
    g = R.groupby(day); r = g.median().where(g.count() >= 6); ep = []
    for u in range(N):
        s = r[u].dropna(); v = s.to_numpy(); low = (v >= .80) & (v <= .87); ok = v >= .96; i = 0
        while i < len(v):
            if low[i] and i >= 3 and ok[i - 3:i].all():
                j = i
                while j + 1 < len(v) and low[j + 1]: j += 1
                if j - i + 1 >= 8: ep.append(dict(unit=u, start=s.index[i], end=s.index[j], days=j - i + 1, prev_day=s.index[i - 1], prev_ratio=float(v[i - 1])))
                i = j
            i += 1
    return r, ep


def register_loss_days():
    """All labelled losses, the 4/6 and 3/6 runs included: their days are 'loss' days in the count. Only used to agree on which days are healthy."""
    E = json.loads((ROOT / "results/v6_1/data/episodes.json").read_text())["episodes"]; f = lambda x: pd.Timestamp(x).tz_convert(TZ).tz_localize(None).normalize()
    return [dict(id=e["id"], unit=e["unit"], start=f(e["start"]), end=f(e["end"]) - pd.Timedelta("1D"), split=e["split"], level=e["level"]) for e in E if e["source"] == "ca_2107" and e["type"] == "string_loss"]


def usable(f, hi=.80, guard=True):
    """The documented gate: neighbours 10% to 80% of rating, not a full stop (over 5% of neighbours), neighbours that agree (quartile range up to 25% of their median)."""
    y, r, s = f.y.to_numpy(), f.ref.to_numpy(), f.spread.to_numpy(); q = np.divide(y, r, out=np.full(len(y), np.nan), where=r > 0)
    k = np.isfinite(q) & (r >= .10) & (r <= hi) & (q > .05)
    if guard: k &= ~(np.divide(s, r, out=np.full(len(y), np.nan), where=r > 0) > .25)
    return k, q


def latched(t, hold=DAY):
    out, i = [], 0
    while i < len(t): out.append(t[i]); i = np.searchsorted(t, t[i] + hold)
    return np.array(out, float)


def local_midnight(day): return pd.Timestamp(day).tz_localize(TZ).timestamp()


def local_date(t): return pd.DatetimeIndex(pd.to_datetime(np.asarray(t, float), unit="s", utc=True)).tz_convert(TZ).tz_localize(None).normalize()


def kinds(r, L):
    K = pd.DataFrame(np.where((r >= .96) & (r <= 1.04), "healthy", "unknown"), index=r.index, columns=r.columns)
    for e in L: K.loc[e["start"]:e["end"], e["unit"]] = "loss"
    return K


if __name__ == "__main__":
    TMP.mkdir(parents=True, exist_ok=True); d = farm(); r, ep = dc_labels(d); L = register_loss_days(); K = kinds(r, L); pickle.dump((r, ep, K, L), open(TMP / "labels.pkl", "wb"))
    for u in range(N): unit_frame(d, u).to_parquet(TMP / f"u{u:02d}.parquet")
    mine, reg = {(e["unit"], e["start"], e["end"]) for e in ep}, {(e["unit"], e["start"], e["end"]) for e in L if e["level"] == "5/6"}; q = K.loc[S0:S1]
    R = dict(five_sixths_runs_mine=len(mine), register=len(reg), same=len(mine & reg), score_losses=sum(e["start"] >= S0 for e in ep), score_inverters=len({e["unit"] for e in ep if e["start"] >= S0}), score_days={k: int((q == k).sum().sum()) for k in ("healthy", "loss", "unknown")}, fit_healthy_days=int((K[K.index < FIT_LABEL_END] == "healthy").sum().sum()))
    save("labels", R); print(R)
