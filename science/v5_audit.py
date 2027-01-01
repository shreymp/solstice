"""v5 step 0: an independent check of the v4 California findings. Reads results/v4 and data/work, writes results/v5/audit.json. Changes nothing in v4.

Stops, peers and follow-up are written again here from the text of docs/V4_STUDY.md. No v4 function is imported, so an agreement is not the
same code run twice. Each block answers one question a skeptical reader would ask.
"""
import json, pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
V4, OUT = ROOT / "results/v4", ROOT / "results/v5"
WEEK = 7 * 288


def run_ends(mask, n):
    """True at the nth interval of each run of True values, counted once per run."""
    c = pd.Series(mask); g = (~c).cumsum(); k = c.groupby(g).cumsum()
    return ((k == n) & c).to_numpy()


def peers(A, u):
    order = sorted((abs(j - u), j) for j in range(A.shape[1]) if j != u)[:8]
    return A[:, sorted(j for _, j in order)]


def peer_mid(A, u, need=3):
    X = pd.DataFrame(peers(A, u)); return X.median(axis=1).where(X.notna().sum(axis=1) >= need).to_numpy()


def main():
    meta = json.loads((V4 / "episodes_ca_2107.json").read_text())["meta"]
    A = np.fromfile(ROOT / "data/work/v4/ca_2107_grid.f32", np.float32).reshape(meta["n"], meta["units"]).astype(float)
    n, U = A.shape
    M = np.column_stack([peer_mid(A, u) for u in range(U)])
    low = (A < .02) & (M >= .30)
    conf = np.column_stack([run_ends(low[:, u], 3) for u in range(U)])            # True where a stop is confirmed
    T = pd.read_csv(V4 / "episodes_labeled_ca.csv"); te = T[T.block == "test"].reset_index(drop=True)
    R = dict(version="v5-audit-1", cohort=dict(episodes=len(te), inverters_with_episodes=int(te.unit.nunique()), inverters_on_site=U,
             first=str(pd.Timestamp(meta["t0"] + 300 * te.clear.min(), unit="s", tz="UTC")), last=str(pd.Timestamp(meta["t0"] + 300 * te.clear.max(), unit="s", tz="UTC"))))

    # 1. Before / after split, for every method v4 reported
    R["timing"] = {}; keep = {}
    for m in ("immediate", "wait24", "ref", "free1_0.1", "fixed0.05", "app"):
        rows = []
        for i, e in te.dropna(subset=[f"close_{m}"]).iterrows():
            c, u = int(e[f"close_{m}"]), int(e.unit); pre = np.flatnonzero(conf[int(e.clear):c, u]); post = np.flatnonzero(conf[c:c + WEEK, u])
            rows.append(dict(i=i, unit=u, close=c, pre=len(pre) > 0, post=len(post) > 0, at=c + int(post[0]) if len(post) else -1, label=e[f"label_{m}"], flag=bool(e.flag30), alert=int(e.alert), clear=int(e.clear)))
        x = pd.DataFrame(rows); keep[m] = x
        R["timing"][m] = dict(closes=len(x), before_only=int((x.pre & ~x.post).sum()), both=int((x.pre & x.post).sum()), after_only=int((~x.pre & x.post).sum()), neither=int((~x.pre & ~x.post).sum()),
                              v4_quiet=int((x.label == "quiet").sum()), v4_repeat=int((x.label == "repeat").sum()), v4_unknown=int((x.label == "unknown").sum()),
                              label_disagreements=int(((x.pre | x.post) != (x.label == "repeat")).sum()))
    # 2. Concentration and double counting of the same physical stop
    R["after_only"] = {}
    for m, x in keep.items():
        y = x[~x.pre & x.post]; ev = y.groupby(["unit", "at"]).size()
        R["after_only"][m] = dict(cases=len(y), distinct_physical_stops=len(ev), most_cases_sharing_one_stop=int(ev.max()) if len(ev) else 0, inverters=int(y.unit.nunique()), top_two_inverters={str(int(k) + 1): int(v) for k, v in y.unit.value_counts().head(2).items()},
                                  flagged_30d=int(x[~x.pre].flag.sum()), of_remaining=int((~x.pre).sum()))
    # 3. Overlap with other inverters at the first repeat and at the original alert
    in3 = np.vstack([np.zeros((2, U), bool), low[2:] & low[1:-1] & low[:-2]])
    x = keep["app"]; x = x[~x.pre]
    y = x[x.post]; org = in3[x.alert].sum(1) > 1
    R["overlap_app"] = dict(repeat_overlaps_other=int((in3[y["at"]].sum(1) > 1).sum()), repeat_same_start=int((conf[y["at"]].sum(1) > 1).sum()), of=len(y),
                            original_shared=[int(x.post[org].sum()), int(org.sum())], original_alone=[int(x.post[~org].sum()), int((~org).sum())])
    # 4. Is the 3-peer minimum or the peer median hiding wider incidents? Use the site's brightest quarter instead of the 8 nearest.
    q75 = pd.DataFrame(A).quantile(.75, axis=1).to_numpy(); dead = (A < .02).sum(1); d = pd.read_parquet(ROOT / "data/work/ca_2107_5min.parquet", columns=["poa"])
    poa = d[~d.index.duplicated()].asfreq("5min").poa.to_numpy(); hidden = (A < .02) & (q75[:, None] >= .30) & ~(M >= .30)
    alldark = (dead >= 18) & (poa > 400)
    R["blind_spot"] = dict(note="Stops are judged against the 8 nearest inverters. When most of those stop too, their median falls and the stop is not counted.",
                           unit_intervals_counted=int(low.sum()), unit_intervals_missed_because_neighbors_stopped=int(hidden.sum()), stop_confirmations_missed=int(np.column_stack([run_ends(hidden[:, u], 3) for u in range(U)]).sum()),
                           intervals_18_or_more_dark_with_light_sensor_over_400=int(alldark.sum()), days_with_that=int(len(set((np.flatnonzero(alldark) * 300 + meta["t0"] - 8 * 3600) // 86400))))
    # 5. Was follow-up really enough? Strong-light intervals in the week after quiet app closes
    qx = keep["app"][keep["app"].label == "quiet"]; chances = [int((M[c:c + WEEK, u] >= .30).sum()) for c, u in zip(qx.close, qx.unit)]; seen = [float(np.isfinite(A[c:c + WEEK, u])[M[c:c + WEEK, u] >= .30].mean()) for c, u in zip(qx.close, qx.unit)]
    R["quiet_follow_up"] = dict(minimum_required=24, fewest_strong_light_intervals=min(chances), median=float(np.median(chances)), lowest_share_read=min(seen))
    # 6. Overlapping closes: the follow-up weeks of two closes on one inverter can cover the same days
    z = keep["app"].sort_values(["unit", "close"]); R["overlapping_follow_up_weeks_app"] = int((z.groupby("unit").close.diff() < WEEK).sum())
    # 7. The exported coefficient names against the column order in v4_analyze.py
    f = json.loads((V4 / "summary_ca.json").read_text())["ranking"]; true = ["prior_30d", "prior_90d", "days_since_prev_restart", "(missing history flag)", "stop_hours", "operating_hours"]
    R["coefficient_labels"] = dict(exported=dict(zip(f["features"], f["coefficients"])), correct=dict(zip(true, f["coefficients"])), note="v4_analyze.py builds the matrix with the missing-history column fourth but writes its name last. Three names are attached to the wrong numbers. No score is affected.")
    # 8. How the immediate baseline earns its repeats
    R["immediate_kinds"] = te.kind_immediate.fillna("none").value_counts().to_dict()
    want = dict(episodes=434, closes=157, quiet=55, repeat=102, before_only=17, both=22, after_only=63); a = R["timing"]["app"]
    got = dict(episodes=len(te), closes=a["closes"], quiet=a["v4_quiet"], repeat=a["v4_repeat"], before_only=a["before_only"], both=a["both"], after_only=a["after_only"])
    R["claims"] = dict(expected=want, independent=got, all_match=want == got)
    OUT.mkdir(parents=True, exist_ok=True); (OUT / "audit.json").write_text(json.dumps(R, indent=1)); print(json.dumps(R, indent=1))


if __name__ == "__main__":
    main()
