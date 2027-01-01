"""v6 shared contract: paths, stream columns, banned channels, loaders. Owned by the lead. Import it, do not copy it. docs/V6_CONTRACT.md explains it.

A STREAM is one device's recording on a regular grid. Every runtime column at row k may use rows <= k only.
"""
import json, pathlib, re, sys
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "science"))
from data import load as _load                      # noqa: E402  frozen loaders, imported and never edited
from features import peers_of                       # noqa: E402

RAW, WORK, OUT, MODELS = ROOT / "data/raw/v6", ROOT / "data/work/v6_1", ROOT / "results/v6_1", ROOT / "models/v6_1"
OLD = ROOT / "results/v6"            # the first v6 results and dated records: read only since v6.1 (docs/V6_1_CONTRACT.md)
SEED = 20261226
STREAM = ["y", "ref", "n_peers", "spread", "light", "t_mod", "el", "az", "v", "i", "v_ref", "i_ref", "day"]
# Channels that define or adjudicate a label. A runtime feature that reads one of them is a leak.
BANNED = {"ca_2107": ["idc*"], "tecnalia": ["Isc(A)", "Voc(A)", "FF"], "utfpr": ["f_nv"], "md_canopy": ["dni2", "dhi2", "dni1", "dhi1"], "re_reunion": ["fault"]}
LIGHT_KIND = {"ca_2107": "brightness proxy (neighbours over clear sky, past scale)", "md_ground": "measured plane-of-array", "md_canopy": "Model A estimate or brightness proxy", "utfpr": "measured irradiance"}
CA_T0 = pd.Timestamp("2021-06-15", tz="UTC")        # Model B saw this farm before June 2021
_C = {}


def site(key):
    if key not in _C: _C[key] = _load(key)
    return _C[key]


def causal_brightness(ref, clear, el, days, per_day=288, look=60):
    """Neighbour power over clear sky, 0-1. Scale: 95th percentile of the PREVIOUS `look` days, target excluded because ref excludes it."""
    k = np.where(el > 20, ref * 1000 / np.maximum(clear, 20), np.nan); out = np.full(len(k), np.nan)
    d = pd.factorize(np.asarray(days))[0]; starts = np.flatnonzero(np.r_[True, d[1:] != d[:-1]]); ends = np.r_[starts[1:], len(k)]
    raw = ref * 1000 / np.maximum(clear, 20)
    for j, (a, b) in enumerate(zip(starts, ends)):
        w = k[starts[max(0, j - look)]:a]; w = w[np.isfinite(w)]
        if len(w) >= 500: out[a:b] = np.clip(raw[a:b] / np.quantile(w, .95), 0, 1)
    return out


def stream(key, unit):
    """One device as a frame with STREAM columns. unit is zero-based. Missing channels are NaN, never zero."""
    if key == "utfpr": return utfpr(unit)
    P, env, s, day, d = site(key); X = P.to_numpy(float)[:, peers_of(unit, P.shape[1])]; n = np.isfinite(X).sum(1)
    with np.errstate(all="ignore"):
        import warnings; warnings.simplefilter("ignore"); q = np.nanquantile(X, [.25, .5, .75], axis=1)
    ref = np.where(n >= 3, q[1], np.nan); nan = np.full(len(P), np.nan)
    f = pd.DataFrame(dict(y=P.iloc[:, unit].to_numpy(float), ref=ref, n_peers=n, spread=q[2] - q[0], el=env["el"], az=env["az"], day=np.asarray(day)), index=P.index)
    f["light"] = d.poa.to_numpy(float) if key == "md_ground" else causal_brightness(ref, env["clear"], env["el"], day)
    f["t_mod"] = d[["tmod4", "tmod5", "tmod7", "tmod9"]].median(axis=1).to_numpy() if key == "md_ground" else nan
    f["v"] = d[f"vdc{unit+1}"].to_numpy(float) if f"vdc{unit+1}" in d else nan; f["i"] = f["v_ref"] = f["i_ref"] = np.nan
    return f[STREAM]


def utfpr_raw():
    import scipy.io as sio
    a, e = (sio.loadmat(RAW / f"utfpr/dataset_{k}.mat") for k in ("amb", "elec"))
    return pd.DataFrame({k: np.ravel(v).astype(float) for k, v in {**a, **e}.items() if not k.startswith("__")})


def utfpr(unit=1, step=10):
    """UTFPR plant, 10 s medians of the 1 Hz record. index = seconds from the start of the file (the file has NO clock). unit 1 = string 2, the one people worked on."""
    d = _C.setdefault("utfpr_raw", None)
    if d is None: d = _C["utfpr_raw"] = utfpr_raw()
    g = d.groupby(np.arange(len(d)) // step).median(); a, b = (2, 1) if unit == 1 else (1, 2); cap = 8 * 330.
    night = (g.irr < 5).rolling(360, min_periods=1).mean() > .95; day = (night.astype(int).diff() == -1).cumsum()
    f = pd.DataFrame(dict(y=g[f"vdc{a}"] * g[f"idc{a}"] / cap, ref=g[f"vdc{b}"] * g[f"idc{b}"] / cap, n_peers=1, spread=np.nan, light=g.irr, t_mod=g.pvt, el=np.nan, az=np.nan,
                          v=g[f"vdc{a}"], i=g[f"idc{a}"], v_ref=g[f"vdc{b}"], i_ref=g[f"idc{b}"], day=day.to_numpy())); f.index = g.index * step
    return f[STREAM]


def utfpr_episodes(gap=60, least=300):
    """Electrical interventions 1, 2, 3 from the label channel, fragments joined, switching blips under `least` seconds dropped (returned as masks)."""
    f = utfpr_raw().f_nv.astype(int).to_numpy(); out = []
    for lab, name in ((1, "short_circuit"), (2, "series_resistance"), (3, "open_circuit")):
        i = np.flatnonzero(f == lab); cut = np.flatnonzero(np.diff(i) > gap)
        for a, b in zip(i[np.r_[0, cut + 1]], i[np.r_[cut, len(i) - 1]]): out.append(dict(source="utfpr", type=name, start_s=int(a), end_s=int(b) + 1, seconds=int(b - a + 1), blip=bool(b - a + 1 < least)))
    return sorted(out, key=lambda r: r["start_s"])


def save(path, obj):
    path = pathlib.Path(path); assert "v6" in str(path), f"v6 code writes only to v6 paths: {path}"
    path.parent.mkdir(parents=True, exist_ok=True); text = json.dumps(obj, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x)); path.write_text(re.sub(r"(?m)((?:^\s*|: ))NaN(,?)$", r"\1null\2", text))      # NaN is not JSON, and browsers refuse the file


if __name__ == "__main__":
    e = [x for x in utfpr_episodes() if not x["blip"]]; f = utfpr(1); print(pd.Series([x["type"] for x in e]).value_counts().to_dict(), len(f), f.day.nunique()); print(pd.DataFrame(e).assign(day=[f.day.loc[x["start_s"] // 10 * 10] for x in e]).to_string())
    g = stream("ca_2107", 0); print(g.iloc[200000:200003].T, g.notna().mean())
