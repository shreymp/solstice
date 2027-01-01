"""v4 step 1: write the regular 5 minute grid and the stop episodes for a site. Reads data/work only; writes data/work/v4 and results/v4.

usage: v4_prepare.py ca_2107 [ga_9069]
Grid file: float32, shape (n_intervals, n_units), normalized power, NaN = no reading. Episodes are found on float32-rounded values,
the same numbers the JavaScript benchmark reads, so both sides agree to the bit.
"""
import json, pathlib, sys
import numpy as np, pandas as pd
from data import load
from v4_episodes import DEFAULT, assert_regular, episodes, peer_median

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT, RES = ROOT / "data/work/v4", ROOT / "results/v4"


def main(key):
    OUT.mkdir(parents=True, exist_ok=True); RES.mkdir(parents=True, exist_ok=True)
    P, env, s, day, d = load(key)
    idx = P.index
    assert_regular(idx.as_unit("ns").asi8)
    A = P.to_numpy(np.float32)
    A.tofile(OUT / f"{key}_grid.f32")
    t0 = int(idx[0].timestamp())
    A = A.astype(float)
    meta = dict(site=key, t0=t0, step=300, n=len(idx), units=A.shape[1], first=str(idx[0]), last=str(idx[-1]), definitions=DEFAULT)
    eps = []
    for i in range(A.shape[1]):
        m, _ = peer_median(A, i)
        for k, e in enumerate(episodes(A[:, i], m)):
            eps.append(dict(unit=i, **{a: (None if b is None else int(b)) for a, b in e.items()}))
    eps.sort(key=lambda e: (e["unit"], e["first_stop"]))
    for k, e in enumerate(eps):
        e["id"] = f"{key}:{e['unit']}:{e['first_stop']}"
    meta["episodes"] = len(eps); meta["returned"] = sum(e["restart"] is not None for e in eps)
    (RES / f"episodes_{key}.json").write_text(json.dumps(dict(meta=meta, episodes=eps)))
    print(key, {k: meta[k] for k in ("n", "units", "episodes", "returned")})


if __name__ == "__main__":
    for k in sys.argv[1:] or ["ca_2107"]:
        main(k)
