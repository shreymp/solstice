"""Recovery and selection study. The browser engines decide (recover_engine.mjs, no labels). This file prepares the diagnosis cases, then counts.

usage: .venv/bin/python science/v6/recover_run.py      -> results/v6_1/recovery/{decisions,summary,selection}.json   (vis_labels.py and vis_table.py first)
decisions.json holds no labels: agent 4 scores it apart. The counts here use v5's labels and choose nothing.
"""
import json, subprocess, sys
import numpy as np, pandas as pd
import common as C

OUT = C.OUT / "recovery"; WORK = C.WORK / "vis"; T0 = {k: json.loads((C.ROOT / f"data/work/v5/{k}_episodes.json").read_text())["meta"]["t0"] for k in ("md_canopy", "ca_2107")}
NB = 2000; BUDGETS = (1, 2, 3); TRUTH = {"md_canopy": 1, "ca_2107": 0}


def diagnose_cases():
    ix = lambda t: int((pd.Timestamp(t).timestamp() - T0["ca_2107"]) // 300)
    return [dict(id=e["id"], unit=e["unit"], first_stop=ix(e["start"]), clear=ix(e["start"]) + 288, split=e["split"]) for e in json.loads((C.OUT / "data/episodes.json").read_text())["episodes"] if e["source"] == "ca_2107" and e["type"] == "string_loss" and e["split"] != "purged" and e["days"] >= 8]


def ci(v, cluster):
    """Mean with a 95% interval, clusters resampled whole."""
    v = np.asarray(v, float); t = pd.DataFrame(dict(v=v, n=1.)).groupby(np.asarray(cluster)).sum().to_numpy(); z = t[np.random.default_rng(C.SEED).integers(0, len(t), (NB, len(t)))].sum(1); return [round(float(v.mean()), 4), *np.quantile(z[:, 0] / z[:, 1], [.025, .975]).round(4).tolist()]


def labels():
    L = json.loads((C.ROOT / "results/v5/partial_labels.json").read_text()); return pd.DataFrame([dict(id=i, site=s, **v) for s, x in L.items() for i, v in x.items()]).set_index("id")


def summary(D, L):
    d = pd.DataFrame([dict(id=r["episode_or_stream"], method=r["method"], action=r["action"], reason=r["reason"], index=r["detail"]["index"]) for r in D]).join(L, on="id"); d["days"] = (d["index"] - d.clear) / 288; R = {}
    for (s, k), g in d.groupby(["site", "kind"]):
        R[f"{s}|{k}"] = {}
        for m, x in g.groupby("method", sort=False):
            R[f"{s}|{k}"][m] = dict(n=len(x), **{a: int((x.action == a).sum()) for a in ("clear", "hold", "wait", "abstain", "incomplete")}, share_clear=ci(x.action == "clear", x.cluster), share_hold=ci(x.action == "hold", x.cluster), **{f"median_days_to_{a}": round(float(x.days[x.action == a].median()), 2) if (x.action == a).any() else None for a in ("clear", "hold")})
        w = g.pivot(index="id", columns="method", values="action"); u = L.loc[w.index].cluster
        R[f"{s}|{k}"]["paired_v6_minus"] = {m: dict(hold=ci((w.v6 == "hold").astype(float) - (w[m] == "hold"), u), clear=ci((w.v6 == "clear").astype(float) - (w[m] == "clear"), u)) for m in w if m != "v6"}
    x = d[(d.site == "ca_2107") & (d.kind == "restored")]; w = x.pivot(index="id", columns="method", values="action"); day = L.loc[w.index].start   # many restorations share a day
    R["california_restored_resampled_by_day"] = {m: {a: dict(share=ci(w[m] == a, day), v6_minus=ci((w.v6 == a).astype(float) - (w[m] == a), day)) for a in ("clear", "hold")} for m in w}
    R["california_restored_events"] = dict(cases=int(x.id.nunique()), inverters=int(x.cluster.nunique()), restoration_days=int(x.start.nunique()))
    R["california_restored_not_cleared"] = {i: {r.method: [r.action, r.reason, round(r.days, 2)] for r in q.itertuples() if r.method in ("v6", "learned", "v5_router", "W5|loss", "v6 no models")} for i, q in x.groupby("id") if (q[q.method.isin(["v6", "learned"])].action != "clear").any()}
    return R


def named(w, truth, strict=True):
    """Posterior over the four explanations from the windows read. A window counts only if all four predicted something there: silence rules nothing out.
    strict=False treats a silent explanation as ruled out. It was the first version, it flatters, and it is kept only to show by how much."""
    L = np.array([x[2] for x in w if x[1] != "missing" and not (strict and None in x[2])], float).reshape(-1, 4)
    if not len(L) or np.isnan(L).any(0)[truth]: return "unresolved"
    s = L.sum(0); s[np.isnan(s)] = -np.inf; p = np.exp(s - s.max()); p /= p.sum(); return "right" if p[truth] >= .95 else "wrong" if np.delete(p, truth).max() >= .95 else "unresolved"


def selection(E, L):
    """Every selector gets the same number of looks, one a day at most, and the same verdict."""
    R = {}
    groups = {f"{s}|{k}": [(i, E["looks"][i]) for i in g.index] for (s, k), g in L.groupby(["site", "kind"])}; diag = {c["id"]: c for c in diagnose_cases()}; groups["ca_2107|register losses"] = [(i, E["diagnose"][i]) for i in diag]
    for name, items in groups.items():
        site = name.split("|")[0]; have = [(i, x) for i, x in items if x]; cl = [str(L.cluster.get(i, diag.get(i, {}).get("unit"))) for i, _ in have]; R[name] = dict(n=len(items), no_sighting_before_the_looks=len(items) - len(have), selectors={})
        for sel in have[0][1]:
            for b in BUDGETS:
                rows = []
                for i, x in have:
                    draws = x[sel] if sel == "random" else [x[sel]]; t = [(lambda w: dict(low=any(v[1] == "low" for v in w), all_back=len(w) == b and all(v[1] == "back" for v in w), short=len(w) < b, missing=any(v[1] == "missing" for v in w), right=(q := named(w, TRUTH[site])) == "right", wrong=q == "wrong", right_if_silence_counts=named(w, TRUTH[site], False) == "right"))(q[:b]) for q in draws]; rows.append(pd.DataFrame(t).astype(float).mean())
                f = pd.DataFrame(rows); R[name]["selectors"].setdefault(sel, {})[b] = {c: ci(f[c], cl) for c in f}
    return R


def main():
    OUT.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True); (WORK / "diagnose.json").write_text(json.dumps(diagnose_cases()))
    if "count" not in sys.argv: subprocess.run(["node", str(C.ROOT / "science/v6/recover_engine.mjs")], check=True)
    E = json.loads((WORK / "engine.json").read_text()); L = labels(); assert all(v[1] == 0 for x in E["repro"].values() for v in x.values()), "v5 decisions must be reproduced exactly first"
    (OUT / "decisions.json").write_text(json.dumps(dict(meta=dict(engine="science/v6/recover_engine.mjs", episodes="data/work/v5/*_episodes.json", light="California: past neighbours only. Maryland: Model A, or neighbours for 'no Model A' and 'no models'", unit="detail.index counts five-minute intervals on the site grid. It may be read up to that index, not beyond", rules="accept at clearance: at the clearing itself. W0 to W7: v5's plain waits, |loss adds the 10% loss watch. W7 may read two hours past day 7, because it needs three normal readings after its wait", v5_reproduced=E["repro"]), decisions=E["decisions"]), separators=(",", ":")))
    S = dict(note="Counts, not a choice of settings. Maryland's 'persistent' label means the 10% loss was seen again within 7 days, so any 7 day watch for a 10% loss finds it almost by definition.", results=summary(E["decisions"], L), v6_detail=E["detail"]); C.save(OUT / "summary.json", S); Q = selection(E, L); C.save(OUT / "selection.json", Q)
    for k, x in S["results"].items():
        if "|" in k: print(k); [print("  %-18s" % m, {q: v[q] for q in ("n", "clear", "hold", "wait", "abstain", "incomplete", "median_days_to_clear", "median_days_to_hold")}) for m, v in x.items() if m != "paired_v6_minus"]
    print(json.dumps(S["results"]["california_restored_not_cleared"], indent=0), S["results"]["california_restored_events"])
    for k, x in Q.items():
        print(k, x["n"], x["no_sighting_before_the_looks"]); [print("  %-24s %d" % (s, b), {c: v[c] for c in ("low", "all_back", "short", "right", "wrong")}) for s, y in x["selectors"].items() for b, v in y.items() if b in (1, 2)]


if __name__ == "__main__": main()
