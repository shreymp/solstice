"""Challenge 5. UTFPR from the raw one-second record with my own code: step labels against trial edges, held-out limits, leaks between days, and what a held-out NAME would score.
usage: challenge_utfpr.py -> results/v6_1/challenge/utfpr.json"""
import numpy as np, pandas as pd, scipy.io as sio
from challenge_base import ROOT, json, save
RAW = ROOT / "data/raw/v6/utfpr"; d = {k: np.ravel(v).astype(float) for f in ("amb", "elec") for k, v in sio.loadmat(RAW / f"dataset_{f}.mat").items() if not k.startswith("__")}; lab = d["f_nv"].astype(int); n = len(lab) // 10
med = lambda x: np.nanmedian(x[:n * 10].reshape(n, 10), axis=1); v1, v2, i1, i2, irr = (med(d[k]) for k in ("vdc1", "vdc2", "idc1", "idc2", "irr")); L = lab[:n * 10].reshape(n, 10); t = np.arange(n) * 10.
E = [e for e in json.loads((ROOT / "results/v6_1/data/episodes.json").read_text())["episodes"] if e["source"] == "utfpr"]; KIND = dict(short_circuit=1, series_resistance=2, open_circuit=3)


def shares(own=(1, 1), block=86400, warm=None):
    """Voltage and current of string 2 over string 1, each over its median on earlier blocks (3 blocks needed, normal within 6%), then a 3 minute running median. block None: no past-days scaling."""
    ok = np.isfinite(v1 * v2 * i1 * i2 * irr) & (irr >= 600) & (i1 >= .5); out = []
    for a, b in ((v2, v1), (i2, i1)):
        r = np.where(ok, a / np.where(b > 0, b, np.nan), np.nan); scale = np.ones(n)
        if block:
            g = (t // block).astype(int); past = []
            for k in range(g[-1] + 1):
                if len(past) >= 3: scale[g == k] = np.median(past[-30:])
                q = r[(g == k) & np.isfinite(r)]
                if len(q) >= 60 and abs(np.median(q) - 1) <= .06: past.append(np.median(q))
        out.append(np.where(ok, 1 - pd.Series(r / scale).rolling(18, min_periods=12).median().to_numpy(), np.nan))
    return out[0], out[1], 1 - (1 - out[0]) * (1 - out[1])


def first_alarms(s, thr, strict):
    """fires on the first over-limit step, re-arms after 120 s of judged quiet"""
    a, armed, cool = [], True, None
    for k in np.flatnonzero(np.isfinite(s)):
        hot = s[k] > thr[k] if strict else s[k] >= thr[k]
        if hot:
            if armed: a.append(k); armed = False
            cool = None
        elif not armed:
            cool = t[k] if cool is None else cool; armed = t[k] - cool >= 120
    return np.array(a, int)


if __name__ == "__main__":
    night = pd.Series((irr < 5).astype(float)).rolling(360, min_periods=1).mean().to_numpy() > .95; day = np.r_[0, np.cumsum(np.diff(night.astype(int)) == -1)]; T = [dict(e, split=int(day[int(e["start"]) // 10])) for e in E if e["unit"] == 1]; R = {}
    # 1. step labels against trial edges
    edge = []
    for e in E:
        a, b = int(e["start"]) // 10, (int(e["end"]) - 1) // 10; inside = L[a:b + 1]; k = KIND[e["type"]]; edge.append(dict(id=e["id"], string=e["unit"] + 1, start=e["start"], first_step_share=float((L[a] == k).mean()), last_step_share=float((L[b] == k).mean()), other_labels_in_inner_steps=int((inside[1:-1] != k).sum()), label_before=int(lab[e["start"] - 1]), label_after=int(lab[min(e["end"], len(lab) - 1)]), first_low_step_s=None))
    R["edges"] = dict(trials=len(E), first_second_is_the_label=all(lab[e["start"]] == KIND[e["type"]] and lab[e["start"] - 1] != KIND[e["type"]] for e in E), last_second_is_the_label=all(lab[e["end"] - 1] == KIND[e["type"]] and lab[e["end"]] != KIND[e["type"]] for e in E), seconds_with_another_label_inside=int(sum(x["other_labels_in_inner_steps"] for x in edge)), trials_with_gaps=[x for x in edge if x["other_labels_in_inner_steps"]], steps_mixed_at_edges="a step that straddles an edge is counted by its median, and 60 s before to 240 s after every non-zero label is masked for false alarms")
    nz = pd.Series((L != 0).any(1).astype(float)); near = np.maximum(nz.rolling(25, min_periods=1).max(), nz[::-1].rolling(7, min_periods=1).max()[::-1]).to_numpy() > 0   # 60 s before, and 60 s after the 3 minute window has passed the label
    quiet = ~near & (irr >= 600); hours = quiet.sum() / 360
    # 2. limits, per day held out
    def run(dv, di, dp, mode, name_cut=None):
        days = np.unique(day); hi = {q: np.nanmax(np.where(quiet & (day == q), dp, np.nan)) if (quiet & (day == q) & np.isfinite(dp)).any() else -1 for q in days}; other = {q: np.nanmax(np.where((L == 0).all(1) & ~near & (irr >= 600) & (day == q), OTHER, np.nan)) if (quiet & (day == q)).any() else -1 for q in days}
        lim = {q: max(max(v for z, v in h.items() if z != q and (mode != "earlier days only" or z < q)) if any(z != q and (mode != "earlier days only" or z < q) for z in h) else np.nan for h in (hi, other)) for q in days}
        thr = np.array([.08 if mode == "8 percent" else lim[q] for q in day]); a = first_alarms(dp, thr, mode != "8 percent"); hit, right, delay, named = 0, 0, [], {}
        for e in T:
            j = a[(t[a] + 10 > e["start"]) & (t[a] + 10 <= e["end"])]
            if not len(j): continue
            hit += 1; delay.append(t[j[0]] + 10 - e["start"]); m = min(np.searchsorted(t, t[j[0]] + 180), n - 1); c = name_cut[day[j[0]]] if name_cut else (.5, .11, .04); w = "open_circuit" if di[m] >= c[0] else "short_circuit" if dv[m] >= c[1] else "series_resistance" if dv[m] >= c[2] else "unknown"; right += w == e["type"]; named.setdefault(e["type"], {}); named[e["type"]][w] = named[e["type"]].get(w, 0) + 1
        fa = [k for k in a if quiet[k]]; keep, last = [], -1e9
        for k in fa:
            if t[k] >= last + 600: keep.append(k); last = t[k]
        used = {int(q): round(float(lim[q]), 4) for q in {e["split"] for e in T}}; return dict(found=hit, of=len(T), named_right=right, named=named, median_s=float(np.median(delay)) if delay else None, false_alarms=len(keep), false_alarm_days=[int(day[k]) for k in keep], strong_quiet_hours=float(hours), limit_on_trial_days=None if mode == "8 percent" else used)
    def other_string(**kw):
        global v1, v2, i1, i2
        v1, v2, i1, i2 = v2, v1, i2, i1; x = shares(**kw); v1, v2, i1, i2 = v2, v1, i2, i1; return x[2]
    OTHER = other_string(); S = shares(); R["as_documented"] = {m: run(*S, m) for m in ("other days", "8 percent", "earlier days only")}
    # 3. does the past-days scale matter, and can it carry the held-out day into later training days?
    OTHER = other_string(block=None); S0 = shares(block=None); R["no_past_days_scaling"] = {m: run(*S0, m) for m in ("other days", "8 percent")}
    # 4. naming limits learned without the held-out day: halfway between the closest training examples
    OTHER = other_string(); mid = [dict(type=e["type"], day=e["split"], dv=float(np.nanmedian(S[0][(t >= e["start"] + 200) & (t < e["end"] - 10)])), di=float(np.nanmedian(S[1][(t >= e["start"] + 200) & (t < e["end"] - 10)]))) for e in T]; cut = {}
    for q in np.unique(day):
        g = lambda k, c: [m[c] for m in mid if m["type"] == k and m["day"] != q]; cut[q] = ((min(g("open_circuit", "di")) + max(g("short_circuit", "di") + g("series_resistance", "di"))) / 2, (min(g("short_circuit", "dv")) + max(g("series_resistance", "dv"))) / 2, min(g("series_resistance", "dv")) / 2)
    R["names_held_out_too"] = {m: run(*S, m, cut) for m in ("other days", "8 percent")}; R["trial_levels"] = {k: dict(dv=[round(min(m["dv"] for m in mid if m["type"] == k), 3), round(max(m["dv"] for m in mid if m["type"] == k), 3)], di=[round(min(m["di"] for m in mid if m["type"] == k), 3), round(max(m["di"] for m in mid if m["type"] == k), 3)]) for k in KIND}
    # 5. do the 86,400-row blocks line up with days?
    b = (t // 86400).astype(int); R["blocks"] = dict(block_edges_in_daylight=int(sum(irr[k] > 5 for k in np.flatnonzero(np.diff(b)) + 1)), light_at_edges=[round(float(irr[k]), 1) for k in np.flatnonzero(np.diff(b)) + 1], edges_inside_a_trial=int(sum(any(e["start"] <= t[k] < e["end"] for e in E) for k in np.flatnonzero(np.diff(b)) + 1)), daylight_days=int(len(np.unique(day[irr > 600]))))
    lens = [e["end"] - e["start"] for e in T]; R["trials_shorter_than_15_min"] = int(sum(x < 900 for x in lens)); R["lengths_s"] = sorted(lens); save("utfpr", R); print(json.dumps(R, indent=1, default=float))
