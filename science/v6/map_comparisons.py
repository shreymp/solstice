"""One table of every comparison the audit asked for: its numbers, the file and key they come from, or why there is none.
Nothing is computed here. A key that has gone missing stops the script, so the table cannot go stale in silence.
usage: map_comparisons.py (last, after eval_score.py, the challenge_*.py results, map_guard.py and map_decide.py) -> results/v6_1/visibility/comparisons.json
"""
import json
import common as C

_F = {}
SCORES, SEL, RIVAL, FROZEN, GUARD, MAP, DEC, HEAT = "eval/scores.json", "recovery/selection.json", "challenge/rivals.json", "challenge/rival_setting.json", "visibility/guard.json", "visibility/model_d.json", "visibility/map_decisions.json", "data/heat.json"
POST = "Score period, development data. Descriptive."


def get(file, *keys):
    x = _F.setdefault(file, json.loads((C.OUT / file).read_text()))
    for k in keys: x = x[k]
    return x


def row(group, name, file, keys, take, note=""):
    v = get(file, *keys); return dict(group=group, comparison=name, status="reported", file=f"results/v6_1/{file}", key=" > ".join(keys), values={k: v[k] for k in take} if take else v, note=note)


def recovery(name, method, note=""):
    v = {f"{s}, {k}": {q: get(SCORES, "primary_2_recovery", "tables", s, method, k)[q] for q in ("n", "closed", "held", "undecided", "median_days_to_close")} for s, k in (("md_canopy", "persistent"), ("ca_2107", "persistent"), ("ca_2107", "restored"))}
    return dict(group="recovery", comparison=name, status="reported", file=f"results/v6_1/{SCORES}", key=f"primary_2_recovery > tables > (site) > {method}", values=v, note=note)


def none(name, why, see=None): return dict(group="not supported", comparison=name, status="unsupported", why=why, **({"see": see} if see else {}))


def rows():
    first = lambda s: ("ca_2107|register losses", "selectors", s, "1"); looks = ("low", "all_back", "right", "wrong"); D = ("primary_1_california", "methods"); d = ("false_alarms", "healthy_days", "detected_7d", "episodes", "median_delay_days_missed_as_14"); G = ("score_period_post_hoc", "methods"); f = ("false_alarms", "healthy_days", "detected", "episodes", "median_delay_h", "mean_capped_h")
    R = [recovery("v6, no models (ships)", "v6 no models"), recovery("v6 with learned band and map", "v6"),
         recovery("Accept at the clearing", "accept at clearance", "Closes everything at once, so it closes every loss that continues."), recovery("Bright light", "bright-light check"),
         recovery("Same sun and power, strict match with the alert's own sightings", "match2_0.1", "2 degrees, 10% power."), recovery("Historical matching, loose match with earlier sightings", "match5_0.2", "5 degrees, 20% power. History means this alert's own earlier readings. Matching with other seasons was never built."),
         *(recovery(f"Fixed band {w}", f"v6 fixed{w}") for w in ("0.005", "0.01", "0.02")), recovery("v5", "app router"), recovery("W0, v5's rule: 30 minutes of return", "W0"),
         *(recovery(f"W{k}, wait {k} day{'s' * (k > 1)}" + (" and watch for a 10% loss" if l else ""), f"W{k}{l}") for k in (1, 2, 3, 5) for l in ("", "|loss")), *(recovery("W7, wait 7 days and two hours" + (" and watch for a 10% loss" if l else ""), f"W7 and two hours{l}", "Two hours past the seven-day limit, or it could never clear. Not on equal time.") for l in ("", "|loss")),
         *(recovery(f"Part removed: {n}", m) for n, m in (("Model A", "v6 no Model A"), ("the map in the veto (table, not the boosted forecast)", "v6 no Model D"), ("the 10% loss watch", "v6 no loss watch"), ("choosing when to look", "v6 any window")))]
    R += [row("one look at a known loss, 50 of 52", f"Window chosen by: {n}", SEL, first(s), looks, "low: the loss showed. right: the cause was named.") for n, s in (("the four explanations", "v6"), ("same sun and power", "same_sun"), ("bright light", "bright"), ("random slot", "random"), ("largest swing", "swing"))]
    R += [row("one look at a known loss, 50 of 52", f"FAILED: windows chosen to tell the causes apart{n}", SEL, first(s), looks, "It named the missing string about as rarely as a random slot did. The claim was withdrawn.") for s, n in (("disagreement", ""), ("disagreement_all", ", repaired afterwards"))]
    R += [row("detection", n, SCORES, (*D, m), d, POST) for n, m in (("v6 rule, limits from other inverters", "rule @ fa0.01"), ("Ordinary alarm, 10% for 15 minutes", "conventional @ native"), ("Ordinary alarm, stops ignored", "fixed_running @ fa0.01"), ("Daily energy", "daily_energy @ native"), ("Original change detector", "cusum @ fa0.01"), ("Part changed: own past share, 36 readings", "median36_self_calibrated @ fa0.01"), ("Part changed: full stops kept, 36 readings", "median36_with_stops @ fa0.01"), ("Logistic", "logistic @ fa0.01"), ("Boosted trees", "boosted @ fa0.01"))]
    R += [row("detection", "Capped change detector, settings from other inverters", RIVAL, ("A_fit_tuned", "cusum cap=h, wide gate", "0.01"), ("false_alarms", "found", "median_delay_h", "rule_minus_this_median_h", "ci95_h"), "Fitted on fit data, added after the scores were seen. The strongest rival. No advantage for v6 is shown."), row("detection", "Capped change detector, one frozen setting", FROZEN, (), ("slack", "limit", "fit"), "Fit period. This is what the blind runner freezes.")]
    arms = [(w, a, n) for w in (36, 72) for a, n in (("spread_guard", "peer-spread guard"), ("no_guard", "no guard"), ("swing_guard", "neighbour-swing guard instead"), ("both_guards", "both guards"))]
    R += [row("guard, like windows, fit period", f"{w} readings, {n}", GUARD, ("fit_period", f"{a}, {w} readings"), f) for w, a, n in arms] + [row("guard, like windows, later, post hoc", f"{w} readings, {n}", GUARD, (*G, f"{a}, {w} readings"), d, "Descriptive. Chooses nothing.") for w, a, n in arms]
    R += [row("visibility forecast", f"{m} against the table, {n}", MAP, (y, "all_levels", "models", "all", m), ("brier", "brier_minus_table", "calibration_error"), note) for y, n, note in (("conventional", "ordinary alarm", ""), ("model_c", "v6 alarm", "Mostly the alarm's own on and off switch learned again: it was on at every reading it judged.")) for m in ("table", "boosted")]
    R += [row("visibility forecast", "Boosted, table or no map in the retest", DEC, (), ("answer",), "Same alerts, watch and looks.")]
    return R + [none("Temperature history (HeatTrace)", "Kept out of every decision. On the Brazilian trials power alone already separates every trial, so nothing could be added. Heat history alone scored an AUC of 0.55, near chance. On four Maryland circuits it added 0.000 to 0.002.", f"results/v6_1/{HEAT} > utfpr_detection. docs/V6_DATA.md"),
                none("PVPRO", "Not run. The package is not installed, new packages were not allowed, and ten-minute trials at one light level cannot fit its model. The stand-in in this project is not PVPRO and says nothing about it.", "docs/V6_EVALUATION.md"),
                none("A map for resistance, shorts, open circuits or shade", "One device each, so the support rule gives no number. The Brazilian trials are all in strong sun."), none("A map for two or more missing strings", "Too few inverters."), none("Matching with other seasons or other years", "Never built."), none("W7 on equal time", "Seven full days plus three normal readings end after the seven-day limit. The W7 rows get two more hours."),
                none("Physical defects from power alone", "A power file shows an output loss. It cannot say which part failed.")]


def main():
    R = rows(); C.save(C.OUT / "visibility/comparisons.json", dict(note="Development data. Choices came from the fit period only. Every score-period number is descriptive, and many were added after the scores were seen.", loss_detection_is_separate="Found or missed losses (19) count latched alarms. Map shares count readings. The two are never added or compared.", rows=R)); g = None
    for r in R:
        if r["group"] != g: g = r["group"]; print(f"\n{g}")
        print("  " + r["comparison"] + ": " + (r["why"] if r["status"] == "unsupported" else json.dumps(r["values"])[:330]))


if __name__ == "__main__": main()
