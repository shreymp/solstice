"""Losses counted on the calendar. science/labels.py joins two low runs across any number of missing days, because it drops missing days first. That file is frozen, so it is wrapped here, never edited.
The rule was written down first, with its reasons: results/v6_1/eval/gap_rule.json. 3 missing days in a row can hide a whole repair (the label itself accepts a repair after 3 healthy days), so they cut the record.
A missing day is unknown, never a loss day and never a healthy one. The original result stays the original result. This is a sensitivity.
usage: eval_gaps.py  -> results/v6_1/eval/gaps.json     (tools/v6_blind_runner.py uses the same functions for its labels)"""
import json, sys, warnings
import numpy as np, pandas as pd
import common as C
from labels import ca_episodes
import eval_metrics as M

GAP = 3      # missing calendar days in a row that cut the record
SHORT = 7    # a loss that starts this late in a piece cannot reach the label's 8 days


def pieces(s, gap=GAP):
    """One inverter's daily ratios, missing days dropped, cut wherever `gap` or more calendar days in a row are missing. gap None: never cut, as the frozen label does."""
    s = s.dropna(); s.index = pd.to_datetime(pd.Index(s.index))
    return [s] if gap is None or len(s) < 2 else [x for _, x in s.groupby(np.r_[0, np.cumsum(np.diff(s.index) / M.day_td > gap)])]


def gap_episodes(r, gap=GAP, **kw):
    """ca_episodes on each piece alone. Adds: missing (days inside), start_uncertain_days (missing days just before the start), ended ('seen', or why the end is unknown)."""
    out = []
    for c in r:
        P = pieces(r[c], gap)
        for n, s in enumerate(P):
            for e in ca_episodes(s.to_frame(c), **kw).to_dict("records"):
                j = s.index.get_loc(e["start"]); out.append({**e, "missing": (e["end"] - e["start"]).days + 1 - e["days"], "start_uncertain_days": (e["start"] - s.index[j - 1]).days - 1, "ended": "seen" if e["end"] < s.index[-1] else "unknown: missing days follow" if n + 1 < len(P) else "unknown: the record ends"})
    return pd.DataFrame(out, columns=["circuit", "start", "end", "days", "restored", "level", "missing", "start_uncertain_days", "ended"])


def gap_days(R, episodes, t0, t1):
    """eval_metrics.day_kind, then every day without a ratio is unknown, also inside a loss."""
    K = M.day_kind(R, episodes, t0, t1); return K.mask(R.set_axis(pd.to_datetime(pd.Index(R.index))).reindex(K.index).isna(), "unknown")


def blind_tail(r, t0, t1, gap=GAP):
    """Inverter-days on which a new loss could start but could never be labelled: the last SHORT read days of every piece."""
    return int(sum(((s.index[-SHORT:] >= t0) & (s.index[-SHORT:] <= t1)).sum() for c in r for s in pieces(r[c], gap)))


def main():
    warnings.filterwarnings("ignore"); sys.path.insert(0, str(C.ROOT / "tools")); import eval_score as S, v6_blind_runner as B
    from detect_features import ca
    from detect_rules import rule_scores
    ep, extra, K, groups = S.ca_world(); R = pd.read_pickle(C.WORK / "eval/ca_daily.pkl"); R.columns = range(24); R.index = pd.to_datetime(pd.Index(R.index)); T0, T1 = S.T0, S.T1; loc = lambda t: pd.Timestamp(t).tz_convert(S.TZ).tz_localize(None).normalize()
    reg = [dict(id=e["id"], unit=e["unit"], start=loc(e["start"]), end=loc(e["end"]) - M.day_td, level=e["level"], split=e["split"], dated=e["lead_in"] == "3 healthy days") for e in S.REG if e["source"] == "ca_2107" and e["type"] == "string_loss"]
    # Alarms once, from the same scores as the original: every over-limit moment, no latch.
    fit, setting = (json.loads((C.OUT / p).read_text()) for p in ("detect/rules_ca_fit.json", "challenge/rivals.json")); one = fit["rule"]["fa0.01"]; cap = setting["A_fit_tuned"]["cusum cap=h, wide gate"]["0.01"]["setting"]; at = lambda t: pd.to_datetime(t + 300, unit="s", utc=True); al = {m: {} for m in ("rule", "shipped", "capped_cusum", "conventional")}
    p = json.loads((C.ROOT / B.SPEC).read_text())["neighbour"]["points"]["fa0.01"]
    for u in range(24):
        f = ca(u); A = rule_scores(f); k = str(u % 4)
        for m, (name, v) in dict(rule=(f"median{one['window'][k]}", one["thresholds"][k]), shipped=(f"median{p['window']}", p["threshold"]), conventional=("fixed", .10)).items(): t, s = A[name]; al[m][u] = at(t[s >= v])
        t, s = B.capped_cusum(f, *cap[k]); al["capped_cusum"][u] = at(t[s >= cap[k][1]])
    hours = lambda c: dict(value_minutes=round(c["value"] * 1440, 2), ci95_minutes=[round(x * 1440, 2) for x in c["ci95"]] if c["ci95"] else None)

    def scored(E, K_, back=0):
        """back: 1 counts the delay from the earliest day the loss could have started."""
        E = [dict(e, start=e["start"] - back * pd.Timedelta(days=e["unsure"])) for e in E]; W = {m: M.score_ca(a, E, K_, tz=S.TZ) for m, a in al.items()}; keep = ("false_alarms", "healthy_days", "episodes", "inverters", "detected_7d", "median_delay_days_missed_as_14", "alarms_in_loss", "alarms_on_unknown_days", "alarms_to_review")
        c = {m: M.compare(W[m], W["capped_cusum"]) for m in ("rule", "shipped")}; return dict(methods={m: {k: M.summary(*w)[k] for k in keep} for m, w in W.items()}, minus_capped_rival={m: dict(verdict=x["verdict"], rates=x["rates"], median_delay=hours(x["median_delay_difference_days"]), detected_7d=x["detected_7d_difference"]["value"]) for m, x in c.items()}), W

    def losses(gap):
        """The score-period losses under a gap limit, in the original's words: 5/6 runs decide, 4/6 runs only make loss days."""
        G = gap_episodes(R, gap); E = [dict(id=f"ca:inv{x.circuit + 1:02d}:{x.start:%Y-%m-%d}", unit=int(x.circuit), start=x.start, end=x.end, unsure=x.start_uncertain_days, missing=x.missing, read=x.days, ended=x.ended) for x in G.itertuples()]
        S5 = [e for e in E if e["start"] >= T0]; days = E + [dict(e, start=s.index[0], end=s.index[-1]) for e in reg if not e["dated"] or e["level"] != "5/6" for s in pieces(R.loc[e["start"]:e["end"], e["unit"]], gap)]; return S5, days
    kinds = lambda K_: {k: int((K_ == k).sum().sum()) for k in ("healthy", "loss", "unknown")}; inside = lambda es: int(sum(((x := R.index[(R.index >= max(e["start"], T0)) & (R.index <= min(e["end"], T1))]) == x).sum() for e in es)); out = {}
    first = [dict(e, unsure=0) for e in ep]; out["original"], W0 = scored(first, K); out["original"]["days"] = kinds(K)
    for gap in (GAP, 1, 2, 5, 8, None):
        S5, days = losses(gap); K_ = gap_days(R, days, T0, T1); r, W = scored(S5, K_); r["days"] = kinds(K_); was = {e["id"]: e for e in ep}; now = {e["id"]: e for e in S5}
        r["changed_losses"] = dict(gone=sorted(set(was) - set(now)), new=sorted(set(now) - set(was)), other_end=[i for i in was if i in now and was[i]["end"] != now[i]["end"]]); r["days_too_late_to_label_a_new_loss"] = blind_tail(R, T0, T1, gap)
        if gap == GAP:
            r["from_the_earliest_possible_start"] = scored(S5, K_, 1)[0]; r["losses"] = [dict(e, start=str(e["start"].date()), end=str(e["end"].date())) for e in S5]; out["gap_aware"] = r
        else: out.setdefault("other_limits", {})[str(gap)] = r
    d = R.loc[T0:T1]; old = [e for e in reg if e["level"] == "5/6"]; other = [e for e in reg if e["level"] != "5/6"]; n = {"the 19 scored losses": inside(ep), "a 5/6 loss that began before 2021-06-15 and ran into the period": inside([e for e in old if e["start"] < T0]), "two 4/6 runs (inverters 8 and 19), a second string lost": inside(other)}
    out["why_441_became_497"] = dict(protocol=dict(loss=441, unknown=3490), scored=dict(loss=497, unknown=3434), parts=n, five_sixths_only=n["the 19 scored losses"] + n["a 5/6 loss that began before 2021-06-15 and ran into the period"], all_levels=sum(n.values()), answer="The protocol's text counted 5/6 losses only. Its own Addition 2 says that the days of the two 4/6 runs are loss days too, and the scorer did that. 56 days moved from unknown to loss. Healthy days did not move.")
    out["missing_ratios"] = dict(score_period=int(d.isna().sum().sum()), days_when_no_inverter_has_one=int(d.isna().all(axis=1).sum()), inside_loss_days=int((d.isna() & (K == "loss").to_numpy()).sum().sum()), days_absent_from_the_calendar=int(len(pd.date_range(R.index[0], R.index[-1])) - len(R)), longest_gap_inside_a_labelled_loss_days={k: max(int((np.diff(R[e["unit"]].loc[e["start"]:e["end"]].dropna().index) / M.day_td).max()) - 1 for e in reg if (e["split"] == "score") == (k == "score period")) for k in ("score period", "before it")})
    n = [len([1 for x in gap_episodes(R, g).itertuples() if x.end < S.T0 - pd.Timedelta("14D")]) for g in (None, GAP)]; out["losses_before_june_2021"] = dict(original=n[0], gap_aware=n[1], note="The thresholds were chosen on the original ones. They are not chosen again here.")
    out = dict(note="Development data. A sensitivity, not a new result. Alarms and healthy days are the same objects as in the original.", rule=json.loads((C.OUT / "eval/gap_rule.json").read_text()), **out); C.save(C.OUT / "eval/gaps.json", out)
    show = lambda r: print(r["days"], {m: (v["detected_7d"], v["episodes"], v["false_alarms"]) for m, v in r["methods"].items()}, {m: v["median_delay"] for m, v in r["minus_capped_rival"].items()}, r.get("changed_losses"))
    for k in ("original", "gap_aware"): print(k); show(out[k])
    for k, v in out["other_limits"].items(): print("limit", k); show(v)
    print(json.dumps({k: out[k] for k in ("why_441_became_497", "missing_ratios", "losses_before_june_2021")}, indent=1), out["gap_aware"]["from_the_earliest_possible_start"]["minus_capped_rival"])


if __name__ == "__main__": main()
