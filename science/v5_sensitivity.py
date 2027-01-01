"""v5 step 4: do the conclusions survive other definitions? Settings stay as chosen; nothing is re-tuned. Also Georgia (exploratory only). Writes results/v5/sensitivity.json."""
import json, subprocess, sys
import numpy as np
from v4_episodes import DEFAULT, episodes
from v5_score import Bench, Site, folds, paired, OUT, ROOT, V4

KEEP = {"Plain 5-day watch": "W5", "Plain 3-day watch": "W3", "v4 app + stop check": "learned", "Matching, no model": "match5_0.2+w2", "Four checks, fixed range": "fixed0.15+w2", "Proposed v5": "fixed0.15+e60#h5"}
VAR = {"stop level 5%": (dict(stop_level=.05), dict(stopLevel=.05)), "peers at 20%": (dict(stop_peer=.2), dict(stopPeer=.2)), "peers at 40%": (dict(stop_peer=.4), dict(stopPeer=.4)), "stop of 30 minutes": (dict(stop_run=6), dict(stopRun=6)), "return at 90%": (dict(doc_ratio=.9), dict(docRatio=.9))}
only = ",".join(sorted({s.partition("#")[0] for s in KEEP.values()}))


def table(B, rows, unit): return {**{n: {k: v for k, v in B.score(s, rows).items() if k in ("n", "closed", "quiet", "repeat", "unknown", "repeat_share")} for n, s in KEEP.items()}, "v5 minus plain 5-day": paired(B, KEEP["Proposed v5"], "W5", rows, unit, 1000), "plain 5-day minus v4 app": paired(B, "W5", "learned", rows, unit, 1000)}


def variant(name, lo, hi):
    d, js = VAR[name]; tag = "sens_" + name.replace(" ", "_").replace("%", ""); S = Site("ca_2107", stop=d.get("stop_level", .02), peer=d.get("stop_peer", .3), run=d.get("stop_run", 3)); eps = []
    for u in range(S.U):
        for e in episodes(S.A[:, u], S.M[:, u], {**DEFAULT, **d}): eps.append(dict(unit=u, **{a: None if b is None else int(b) for a, b in e.items()}, id=f"ca_2107:{u}:{e['first_stop']}"))
    f = ROOT / f"data/work/v5/{tag}.json"; f.parent.mkdir(exist_ok=True); f.write_text(json.dumps(dict(meta=dict(t0=S.t0, n=S.n, units=S.U), episodes=eps)))
    subprocess.run(["node", "tools/v5_benchmark.mjs", "ca_2107", "--tag", tag, "--rules", json.dumps(js), "--only", only, "--episodes", str(f.relative_to(ROOT)), "--cores", "2"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    B = Bench("ca_2107", tag, S=S, file=f); (OUT / f"decisions_{tag}.json").rename(ROOT / f"data/work/v5/decisions_{tag}.json"); rows = np.flatnonzero((B.E.clear >= lo) & (B.E.clear <= hi)); return table(B, rows, B.E.unit.to_numpy())


def main():
    B = Bench("ca_2107"); E, F = folds(B); te = F["C"][1]; unit = B.E.unit.to_numpy(); lo, hi = B.E.clear.to_numpy()[te].min(), B.E.clear.to_numpy()[te].max(); R = {"as defined": table(B, te, unit)}
    jobs = {n: subprocess.Popen([sys.executable, __file__, n, str(lo), str(hi)], stdout=subprocess.PIPE, text=True) for n in VAR}   # one process per definition
    for n, j in jobs.items():
        out = j.communicate()[0]
        if j.returncode: sys.exit(f"{n} failed")
        R[n] = json.loads(out.splitlines()[-1])
    R["follow-up of 100 strong readings"] = table(Bench("ca_2107", chances=100, S=B.S), te, unit)
    for h in (14, 60, 90): x = Bench("ca_2107", hist_days=h, S=B.S); R[f"history of {h} days"] = {"Proposed v5": {k: x.score(KEEP["Proposed v5"], te)[k] for k in ("n", "closed", "quiet", "repeat", "repeat_share")}}
    subprocess.run(["node", "tools/v5_benchmark.mjs", "ca_2107", "--tag", "wide", "--def", "site", "--only", only + ",W1,W2,W4,W6,learned|nocheck,fixed0.05,match1_0.1"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    W = Bench("ca_2107", "wide", S=Site("ca_2107", wide=True, like=B.S)); R["site-wide reference (check and label)"] = table(W, te, unit)
    # How many closes called quiet by the v4 definition hide a stop that the neighbours shared?
    R["hidden_stops_in_quiet_closes"] = {n: dict(quiet=int((q := B.labels(s)[0][te] == "quiet").sum()), hidden_before=int(sum(W.S.next_stop(u, c0) < c for u, c0, c, k in zip(unit[te], B.E.clear.to_numpy()[te], B.closes(s)[te], q) if k)), hidden_after=int(sum(W.S.next_stop(u, c) < c + 2016 for u, c, k in zip(unit[te], B.closes(s)[te], q) if k))) for n, s in KEEP.items()}
    G = Bench("ga_9069"); g = np.arange(len(G.E)); R["Georgia, exploratory, nothing tuned"] = table(G, g, G.E.unit.to_numpy()); R["Georgia, exploratory, nothing tuned"]["Exposure alone"] = {k: G.score("E+e900", g)[k] for k in ("n", "closed", "quiet", "repeat", "unknown", "repeat_share")}
    (OUT / "sensitivity.json").write_text(json.dumps(R, indent=1))
    for n, t in R.items(): print(n); [print("   %-26s" % k, v if "n" in v else {a: (round(b["diff"], 1), b["ci95"]) for a, b in v.items()} if isinstance(v, dict) and "quiet" in v and isinstance(v["quiet"], dict) else v) for k, v in t.items()]


if __name__ == "__main__": print(json.dumps(variant(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])))) if len(sys.argv) == 4 else main()
