"""Choices for the visibility map, Model D and the recovery watch, written down before any firing rate or v6 decision was computed.

Run once: writes results/v6/visibility/plan.json with its own hash and the time. Later code imports PLAN from here; tests check the hash.
"""
import datetime, hashlib, json
import common as C

PLAN = dict(
    already_seen="results/v5/partial.json: learned range held 333 of 348 Maryland shadows, fixed 0.01 held 340 (review note), 0.02 held 302, W5|loss held 344. California restored 19 and 20 of 23. So no v6 band is picked because of those numbers.",
    bins=dict(light=[0, .3, .6, .85, 1.0001], output=[0, .05, .2, .35, .5, .65, .78, 1.2], seen=[0, .15, .20, 1.01]),
    why_bins="0.05 and 0.20 are the rules' own cut-offs. 0.78 isolates the inverter ceiling at 0.805, where a missing string may be masked.",
    support=dict(intervals=100, devices=5, days=10),
    denominator="Every daylight interval (sun over 5 degrees, 3 or more neighbours) with a reading, on a day whose own DC-current ratio is at the 5/6 level, strictly inside the episode. Dim intervals where the rule is off by design stay in. Whole-inverter stops (output under 2% while neighbours make 30% or more) are another fault: left out and counted. Missing readings are counted apart.",
    severity="Median loss in intervals where the rule fired on the previous 7 local days, today excluded. 'none' when it has not fired. Never the DC label.",
    detectors=dict(conventional="y/ref <= 0.9, ref >= 0.2, three in a row", evidence="conventional and below Model B's low edge"),
    split=dict(fit_before="2021-06-01", score_from="2021-06-15", folds="unit % 4", purged="episodes that straddle the cut"),
    model=dict(candidates=["base rate", "physical rule", "table", "logistic", "boosted"], keep="A model replaces the table only if the paired 95% interval of its Brier score minus the table's, inverters resampled whole, lies below zero on unseen inverters after 2021-06-15.", bootstrap=2000),
    recovery=dict(
        horizon_days=7, one_window_per_local_day=True, passes=2, equal_budgets=[1, 2, 3],
        v6=dict(band="Model B learned range (as v5). Fixed bands are rivals.", evidence="v5 evidence before clearing, without full stops (output under 20% of neighbours)", route="any partial-loss evidence: fair retests. Only stops: v5's five-day watch",
                window="all four v5 explanations must be testable, and Model D must not say that a string loss is seen less than half the time in a supported cell", watch="a visible 15-minute loss after clearing holds the case at any time", abstain="neighbours missing or under 2% of rating with the sun over 15 degrees for more than 20% of that time since the alert"),
        methods=["W0", "bright", "match2_0.1", "W5|loss", "fixed0.005", "fixed0.01", "fixed0.02", "learned", "v5_router", "v6", "v6 fixed0.005", "v6 fixed0.01", "v6 fixed0.02", "v6 no Model A", "v6 no Model D", "v6 no loss watch", "v6 any window", "v6 no models"]),
    selectors=dict(v6="first half hour a day that passes the v6 window rule", v5="first half hour a day that passes the four explanations", swing="first half hour a day whose neighbour power range reaches the 75th percentile of the previous 7 days", bright="first half hour a day with neighbours at 50% or more", same_sun="first half hour a day within 2 degrees and 10% power of a sighting", random="a clock slot drawn from the previous day's usable slots, 20 draws", disagreement="first half hour a day whose disagreement score reaches the 75th percentile of the previous 7 days",
                   verdict="the same for all: low if 5 of 6 readings are under Model B's low edge, back if 5 of 6 are at or above it", hindsight="best score in the whole week, reported apart, not usable in real time"),
    diagnosis="Disagreement score: largest minus smallest output predicted by the explanations that say anything, over half the band width. Reading: Gaussian with the band as its 90% range. Truth: proportional for California strings, shadow for Maryland. Resistance and trip responses are not validated, so no information gain is claimed among the four. Information gain is computed only for string loss against healthy.",
    seed=C.SEED)

AMENDMENTS = [dict(n=1, before="any firing rate or v6 decision was computed", why="agent 1's register (results/v6/data) arrived", changes=[
    "Known losses come from the register: 5/6, 4/6 and 3/6 levels, days with status 'loss' at the episode's own level. The main map stays one string of six (5/6). Two or more strings missing is a separate map.",
    "Model D is trained on all levels together. The level is never a feature.", "UTFPR: only the 28 trials on string 2. The four open trials on string 1 kill the reference: counted apart.", "La Reunion: the trial of 25 March 2022 is left out, as in the register.",
    "Intervals resample whole inverters. Outages are nested in inverters and are counted beside them. Restorations are also resampled by the day they share."]),
              dict(n=2, before="any selector comparison or diagnosis was scored", after="the action counts of every recovery method had been seen", why="seven continuing California cases are too few for the diagnosis question", changes=[
    "Diagnosis in California uses the register's string losses of 8 days or more, purged one left out: evidence from the first labelled day, windows on the 7 days after it.", "Named: posterior of 95% or more with equal odds at the start, one averaged reading per window. Wrong: another explanation reaches 95%. Otherwise unresolved, also when the true one predicts nothing at that time."]),
              dict(n=3, before="nothing", after="selector and diagnosis scores had been seen", why="the first scoring counted an explanation that predicted nothing as ruled out, which flattered the disagreement score", changes=[
    "A window counts for naming only if all four explanations predicted something there. The old count stays as right_if_silence_counts.", "One post hoc selector added: disagreement_all, which skips moments where any explanation is silent. Exploratory.", "One post hoc visibility model added: table + rule flag. Exploratory."])]

# v6.1. PLAN and AMENDMENTS above are dated and stay as they were. This one is saved apart, once, under results/v6_1.
V61 = dict(n=4, before="nothing", after="every v6 map share, Model D score, selector score and recovery count had been seen. This is a correction after the fact, not a plan",
    why="An outside audit on 27 December 2026 found that a reading's label could depend on later readings, that fold files held maps counted on all inverters, that Model B's band had been calibrated on later California days, and that some output bins mixed readings an alarm judges with readings it does not.",
    output_bins=[0, .05, .10, .20, .35, .5, .65, .78, .80, 1.2], limits=dict(conventional=[.20, None], evidence=[.20, None], model_c=[.10, .80]),
    changes=["Output bins are split at the alarms' own limits: 0.10 and 0.80 for the v6 alarm, 0.20 for the ordinary alarm. Every old edge stays, so old cells are sums of new ones. Light and severity bins and the support rule do not change.",
             "A label is on from the third low reading in a row and never earlier. The same holds for the mask that leaves out full stops, which adds rows. Both steps are counted apart in labels.json.",
             "Severity is the median loss while the ORDINARY alarm was on in the previous 7 local days. No trained model.",
             "Main targets: the ordinary alarm and the v6 alarm. Neither needs Model B, and Model D gets no input from Model B for them. The v5 rule is kept as exploratory, because it needs Model B's lower edge.",
             "Each fold file holds only what was counted without its own inverters. Fold k uses fold k's v6 rule on every inverter: windows 72, 36, 72 and 72 readings.",
             "Every cell is one of four: counted, zero, too few, or out of scope for that alarm. A zero is printed as a zero."])
assert [x for x in V61["output_bins"] if x in PLAN["bins"]["output"]] == PLAN["bins"]["output"]

if __name__ == "__main__":
    p = C.OUT / "visibility/plan_amendment_v6_1.json"      # written once, never again
    if not p.exists(): C.save(p, dict(written=datetime.datetime.now().astimezone().isoformat(timespec="seconds"), sha256=hashlib.sha256(json.dumps(V61, sort_keys=True).encode()).hexdigest(), amendment=V61))
    a = C.OLD / "visibility/plan_amendments.json"
    if not a.exists() or len(json.loads(a.read_text())["amendments"]) < len(AMENDMENTS): C.save(a, dict(written=datetime.datetime.now().astimezone().isoformat(timespec="seconds"), sha256=hashlib.sha256(json.dumps(AMENDMENTS, sort_keys=True).encode()).hexdigest(), amendments=AMENDMENTS))
    p = C.OLD / "visibility/plan.json"             # written once, never again
    if not p.exists(): C.save(p, dict(written=datetime.datetime.now().astimezone().isoformat(timespec="seconds"), sha256=hashlib.sha256(json.dumps(PLAN, sort_keys=True).encode()).hexdigest(), plan=PLAN))
