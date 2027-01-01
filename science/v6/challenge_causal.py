"""Challenge 2 and 6. Uses the SHIPPED code on purpose: common.stream(), detect_decide.detect() and app/src/v6/lib/detect.js, on whole recordings.
Raw channels after a cut are replaced (random values, 30% missing, neighbours included), the streams are rebuilt from the raw table, and everything before the cut must be bit-identical.
usage: challenge_causal.py prepare (or just: saved) ; node science/v6/challenge_app.mjs streams ; challenge_causal.py check -> results/v6_1/challenge/causal.json, parity.json"""
import sys
import numpy as np, pandas as pd
import common as C, detect_decide as DD
from challenge_base import OUT, TMP, json, save
D = TMP / "streams"; COLS = ["t", "y", "ref", "spread", "light", "v", "i", "v_ref", "i_ref", "el"]; SPEC = json.loads(DD.SPEC.read_text()); CA = ((0, 0.31), (8, 0.62), (12, 0.63), (18, 0.9), (23, 0.5)); BR = (0.35, 0.62, 0.86)


def write(name, f, **meta):
    x = np.column_stack([f.index.as_unit("s").asi8 if isinstance(f.index, pd.DatetimeIndex) else f.index, *(f[c] for c in COLS[1:])]).astype("f8"); x.T.tofile(D / f"{name}.f64"); return dict(name=name, n=len(f), step=300 if isinstance(f.index, pd.DatetimeIndex) else 10, **meta)


def saved():
    """The project's saved alarm start times per one-based unit, for challenge_paths.mjs."""
    f = lambda name, m, p: {int(u) + 1: sorted(map(int, g.t)) for u, g in pd.read_parquet(C.OUT / f"detect/{name}.parquet").query("method == @m and operating_point == @p").groupby("unit")}
    TMP.mkdir(parents=True, exist_ok=True); (TMP / "paths_saved.json").write_text(json.dumps(dict(ca=f("alarms_ca_2107", "shipped", "fa0.01"), br=f("alarms_utfpr", "power", "native"))))


def prepare():
    saved()
    D.mkdir(parents=True, exist_ok=True); M = []; rng = np.random.default_rng(7); world = C.site("ca_2107"); P = world[0]
    for u in range(24): M.append(write(f"ca{u:02d}", C.stream("ca_2107", u)))
    for u, part in CA:
        k = int(len(P) * part) + 77; X = P.to_numpy(float).copy(); X[k:] = rng.uniform(0, 1, X[k:].shape); X[k:][rng.random(X[k:].shape) < .3] = np.nan; C._C["ca_2107"] = (pd.DataFrame(X, index=P.index, columns=P.columns), *world[1:]); M.append(write(f"ca{u:02d}_cut", C.stream("ca_2107", u), base=f"ca{u:02d}", cut=k))
    C._C["ca_2107"] = world; raw = C.utfpr_raw()
    for u in (0, 1): C._C["utfpr_raw"] = raw; M.append(write(f"br{u}", C.utfpr(u)))
    for part in BR:
        k = int(len(raw) * part) // 10; Z = raw.copy()
        for c in ("vdc1", "vdc2", "idc1", "idc2", "irr", "pvt"): v = Z[c].to_numpy().copy(); v[k * 10:] = rng.permutation(v[k * 10:]) * rng.uniform(.5, 1.5, len(v) - k * 10); v[k * 10:][rng.random(len(v) - k * 10) < .3] = np.nan; Z[c] = v
        C._C["utfpr_raw"] = Z; M.append(write(f"br1_cut{k}", C.utfpr(1), base="br1", cut=k))
    (D / "meta.json").write_text(json.dumps(dict(cols=COLS, streams=M)))


def read(m):
    x = np.fromfile(D / f"{m['name']}.f64").reshape(len(COLS), -1); return {**{c: ([None if np.isnan(v) else v for v in x[j]] if c != "t" else x[j].tolist()) for j, c in enumerate(COLS)}, "step": m["step"]}


def check():
    M = {m["name"]: m for m in json.loads((D / "meta.json").read_text())["streams"]}; J = json.loads((D / "js.json").read_text()); A = pd.read_parquet(C.OUT / "detect/alarms_ca_2107.parquet"); A = A[(A.method == "shipped") & (A.operating_point == "fa0.01")]; R = dict(python=[], javascript=J["causal"]); same = {}
    for u in range(24): x, y = np.array(J["alarms"][f"ca{u:02d}"]), np.sort(A.t[A.unit == u].to_numpy()); same[u + 1] = dict(same=len(np.intersect1d(x, y)), js=len(x), saved=len(y))
    U = pd.read_parquet(C.OUT / "detect/alarms_utfpr.parquet"); U = U[(U.method == "power") & (U.operating_point == "native")]; br = {f"string {u + 1}": dict(same=len(np.intersect1d(J["alarms"][f"br{u}"], U.t[U.unit == u])), js=len(J["alarms"][f"br{u}"]), saved=int((U.unit == u).sum())) for u in (0, 1)}
    save("parity", dict(note="detect.js on every whole California stream (632,868 readings each) and both whole UTFPR strings, against the saved alarm files", california_shipped=same, total=dict(same=sum(v["same"] for v in same.values()), js=sum(v["js"] for v in same.values()), saved=sum(v["saved"] for v in same.values())), utfpr_power_8_percent=br)); print(same, br)
    for m in M.values():
        if "cut" not in m: continue
        a, b = (DD.detect(read(x), SPEC) for x in (M[m["base"]], m)); k = m["cut"]; T = a["points"][k]["t"]; pa, pb = ([[p[c] for c in ("t", "expected", "lo", "hi", "residual", "score", "state")] for p in r["points"][:k]] for r in (a, b)); al = [[(x["t"], x["reason"]) for x in r["alarms"] if x["t"] < T] for r in (a, b)]
        R["python"].append(dict(stream=m["name"], cut_row=k, points_before_cut_identical=pa == pb, alarms_before_cut=len(al[0]), alarms_identical=al[0] == al[1], alarms_after_cut=[len(a["alarms"]) - len(al[0]), len(b["alarms"]) - len(al[1])])); print(R["python"][-1], flush=True)
    save("causal", R); print(json.dumps(J["causal"], indent=0))


if __name__ == "__main__": globals()[sys.argv[1]]()
