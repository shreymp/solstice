# CloudProbe v6 protocol: primary comparisons on development data

Draft by the lead on 2026-12-26, before any v6 method was scored. Agent 4 may add detail (numbers, seeds, file names) but must hash this file in `results/v6/eval/protocol_lock.json` **before** opening scores for the `score` split. Later changes go in a dated section at the bottom, never in place.

All data here are development data. The team has already seen parts of the outcomes. Nothing below is a blind test.

## Primary 1. Detection

At matched false alarms per healthy device-day, does v6 detect more independently labelled persistent losses, or detect them sooner?

- **Unit**: one California string-loss episode, labelled from DC current. Runtime methods see AC power, neighbours, light proxy and DC voltage only. Scored on unseen inverters from 2021-06-15.
- **False alarm**: an alarm raised on a device-day whose DC current ratio is 0.96 to 1.04 and that is outside every labelled loss. Alarms are latched for 24 hours so one event counts once.
- **Detected**: alarm within 7 days of onset (first labelled day, local midnight). Alarm in the 7 days **before** onset counts as a false alarm if the day was healthy.
- **Rivals**: conventional alarm (15 minutes at least 10% under neighbours while they make 20% or more); fixed thresholds from 1% to 20%; a daily-energy 10% rule; a change detector on the plain neighbour residual.
- **Matching**: thresholds chosen on the `fit` period and other folds to give 0.01 and 0.05 false alarms per healthy device-day. The rate actually reached is reported. If it differs by more than a factor of 1.5, the comparison is "not matched" and only the curve is shown.
- **Success**: paired 95% interval, inverters resampled whole, excludes zero for detected share at 7 days, or for median delay with detected share no lower. Else "no advantage shown", and the simpler method ships.
- **Second table, separate**: UTFPR documented trials, leave one day out. Detected inside the trial, seconds to detect, false alarms per healthy hour, mechanism confusion. One plant, so a case study.
- **Lead time** is reported only where the conventional alarm also fired in the same episode. Where it never fired, say "conventional alarm never fired", not a lead time.

## Primary 2. Recovery

At comparable false reassurance, reviewer workload and delay, does v6 rediscover more persistent losses or recognise restorations sooner?

- **Episodes**: v5's 348 continuing Maryland shadow alerts (one building, one circuit), 23 restored and 7 continuing California string cases, same decision clock as v5.
- **Rivals**: close at clearing, bright-light check, fixed bands ±0.005, ±0.01, ±0.02, same-sun matching, five-day 10% loss watch, v5 adopted rule, a control with no model at all (no Model A, no Model B).
- **Success**: more continuing losses caught, or restored sooner, with false reassurance no higher, paired by week (Maryland) and inverter (California), 95% interval excluding zero. Else the simplest tied method ships.

## Always reported

Per-site counts and denominators, unknown outcomes, unresolved cases, review burden (alerts handed to a person, a proxy, not measured time), weakest site, and the result with each part removed: Model A, Model B, Model C, Model D, thermal inputs, recent variability, selection logic.

## Not claimed

No probability of repair. No cracked cell from power readings. No national rate. No novelty beyond sources actually read.

---

# Detail added by the evaluation owner, 2026-12-27 UTC, before any v6 method was scored

The text above is unchanged. This part fixes what it left open. Scoring code: `science/v6/eval_metrics.py`, hashed with this file in `results/v6/eval/protocol_lock.json`. Seed 20261226, 4000 resamples.

**What was looked at before writing this.** The dates of the labelled losses and the count of healthy device-days (labels only, no detector output). v5's published partial-loss table. Nothing from any v6 detector or recovery method.

## A. Primary 1: exact rules

- **Times.** An alarm carries the time its newest interval ENDED. An alarm at exactly midnight belongs to the day just read.
- **Episodes.** `labels.ca_episodes` losses starting on or after 2021-06-15: **19 losses on 14 inverters**. Score period: 2021-06-15 to 2023-11-07.
- **Healthy device-day.** DC ratio 0.96 to 1.04 and not inside a labelled loss: **17,093**. Days with no ratio (1,449) or another ratio (2,041) are **unknown**: 3,490. Days inside labelled losses: 441. Alarms on them go to review burden and to a second, harsher precision that treats them all as false. They never enter the false-alarm rate.
- **Latch.** 24 hours, for counting false alarms only. Detection reads the unlatched alarms, so a false alarm the evening before neither hides nor delays a real one.
- **Delay.** From local midnight of the first labelled day. A loss missed for 14 days counts as 14 when a median is taken.
- **Detected by luck.** A method that alarms often will hit a 7-day window by chance. The share of the same losses with an alarm in the window 8 to 1 days before onset is reported beside every detected share.
- **Predeclared sensitivity 1.** The label is a daily median, so a string lost in the afternoon can leave that day labelled healthy. Counts are repeated without false alarms on the day before an onset.
- **Predeclared sensitivity 2.** A real full stop (output under 2% while neighbours make 30%, 15 minutes) on a day with a healthy DC median counts as a false alarm in the primary. The number of such alarms is shown.
- **What this sample can resolve.** With 14 inverters resampled whole, a one-sided difference carried by 3 inverters still gives a resample with none of them (11/14)^14 = 3.4% of the time, so its range touches zero. **At least 4 inverters must differ, all in one direction: about 21 points.** Smaller gains cannot be shown here. "No advantage shown" does not mean "equal". A missing string is about 1/6 of output and the conventional alarm fires at 10%, so it may already be near its ceiling.
- **Curves.** If rates differ by more than a factor of 1.5, `curve_gap` averages the difference in detected share over the false-alarm range both methods cover. It is descriptive. No extrapolation.
- **Expected input.** Alarm rows with method, inverter, decision time, operating point (0.01 or 0.05), fold and the threshold with the data it was chosen on. If a file lacks threshold provenance, the score is marked "threshold origin not shown".
- **Independent check.** The evaluator recomputes the conventional alarm from raw data with its own code and compares times.

## B. UTFPR trials: exact rules

29 trials of at least 300 s. A trial is detected if a decision falls after its start and no later than its end. The 60 s mask on both sides of every label edge applies to false alarms only. Alarm already on in the 120 s before a trial: flagged. Healthy time: label 0, irradiance at least 100 W/m², outside masks and outside blips. Label 4 is unknown and excluded. Latch 600 s. Thresholds from other days only. Counts are shown per type and per day; the unit is the day (7). A trial that ends without an alarm is censored at its length.

## C. Primary 2: exact rules

- **Meaning of each action.** `close` recommends closing. `hold` means the loss was seen again. `open` means undecided at day 7. For a continuing loss, "caught" is `hold` and "false reassurance" is `close`. `open` is neither, and still costs a person.
- **Rivals added.** One, two, three and five-day watches with and without the 10% loss check. Reference line: "never close", which catches nothing by itself but is never wrong.
- **Read together.** Maryland has no restorations, so any reluctant method looks good there. A method wins only if it is no worse on California's restored cases, and on Maryland's 29 "not repeated" and 13 "not observable" alerts its extra holds are reported as extra review.
- **Zero counts.** 0 of 348 and 7 of 7 give a resampled range of zero width. Exact bounds are given instead, and 7 California cases on 6 inverters are called unresolvable, not equal.
- **Model-free levels.** (i) no Model B: a fixed band. (ii) no Model A or B in the decision: four checks with a fixed band and past peer brightness, sun-and-power matching, or the 10% loss watch. (iii) no model in the alert list either: alerts rebuilt with only the 10% for 15 minutes rule.

## D. Audit definitions, fixed before looking

- **Maryland clears** (the first of three normal readings; 348 continuing alerts). Measured direct share is from the pyrheliometer, median over three intervals. Shadow geometry: sun within 5° of a position where the loss was seen in the previous 14 days. In order: *unobservable* (no direct reading at the alert or the clear); *sun moved out of the shadow* (outside geometry); *cloud or lost beam, independently seen* (inside, share at the clear under half of the share at the alert); *cleared with beam still present* (inside, otherwise). Same day or later is shown for each. The pyrheliometer does not touch the power channel, but it also defines the "persistent" label, so it is independent of the method, not of the label.
- **Common stops.** At least half of the 24 inverters under 2% for 15 minutes with sun above 20°. The irradiance sensor and the revenue meter decide: *light really low*, *site lost power* (meter under 20% of what the sensor implies), *logger only* (meter above 60%), otherwise *cannot tell* and the method should abstain. The scale of the meter uses the previous 30 days only.

## E. What would change the answer

A win needs the lock to come first, thresholds from the fit period, and the interval rule above. If agent 2's or agent 3's files do not arrive, the primaries are "not scored", never "negative".

---

# Addition 2, 2026-12-27 UTC: corrections folded in, still before any v6 method was scored

The first lock (01:43:50 UTC) came before the "Corrections" section of `docs/V6_CONTRACT.md` and `results/v6/data/episodes.json` were read. This addition is locked separately. Where it differs from the text above, this one holds.

**California sample.** The register agrees with my own label run: 19 five-of-six losses start in the score period, on 14 inverters, in 19 separate outages, against 17,093 healthy device-days. The register also lists 2 four-of-six losses (inverters 8 and 19). They are a worsening inside an outage already counted, with no healthy lead-in, so they are **not** in the 19. They are shown apart, and their days count as loss days.

**How many are independent?** Not 19. Onsets fall together: linking onsets less than 7 days apart leaves 14 calendar groups. The interval that decides resamples 14 whole inverters. The detected-share difference is repeated with outages and with calendar groups as the unit. If the three disagree about zero, the result is reported as fragile.

**What difference could it detect?** To exclude zero, about 4 of 19 losses on 4 different inverters must go one way with none going the other: 21 points. To reach that with 80% chance, the true gain must be about 28 points. A true gain of 10 to 20 points would usually be missed. This was computed from the counts, before scoring.

**UTFPR.** String 2 has 28 trials: 12 resistance, 10 short, 6 open. The four open trials on string 1 (starts 989370, 1157236, 1243508, 1246513 s) are faults of the **reference**. They are neither misses nor healthy time. The right answer there is to abstain or name the reference. An alarm on string 2 during them is reported on its own line as "blamed the wrong string". Section B's "29 trials" is wrong and is replaced by 28.

**UTFPR false alarms by light.** Headline: strong light, 600 W/m² or more. Also shown: 100 to 200, 200 to 400 and 400 to 600 W/m², where label 0 is not clean (the string ratio falls to about 0.25 between 200 and 400, which looks like unlabelled shade). There are 9 daylight days without trials.

**Leaks.** The UTFPR index is a row count. Neither it nor time since dawn may be a feature.

---

# Addition 3, 2026-12-27 UTC: which methods the primaries compare. Written after reading FIT-period tables, before any score-period number was computed

Seen before writing this: `results/v6/detect/rules_ca_fit.json` (losses before June 2021 only), the code of agents 2 and 3, and my own audit rerun of v5's methods on the recovery cases (its action counts). Not seen: any detection result after 2021-06-01, or `results/v6/recovery/decisions.json`.

- **Primary 1, v6** is `rule`: the running median of the shortfall against neighbours, window and threshold chosen on other folds before June 2021. It is replaced by `boosted` only if agent 2's own fit-period paired interval (`models_ca_fit.json`, `paired`) puts boosted ahead with zero excluded.
- **Primary 1, rival** is the simple method that did best on fit data at both operating points: `cusum`, the change detector on the plain neighbour residual (31 of 31 fit losses at 0.0076 and at 0.022 false alarms). The conventional alarm, the fixed threshold told to ignore full stops, and the daily-energy rule are compared as well. The verdict of the primary rests on the strongest rival, `cusum`.
- **Time stamps.** Agent 2's `t` is the START of the newest interval. One interval is added (300 s, 10 s for UTFPR) to get the decision time.
- **Latch.** Agent 2's file is already latched for 24 h. That can delay a method that alarmed falsely the day before, which hurts noisy methods such as the conventional alarm most. For the threshold rules the unlatched times are rebuilt from the same scores and thresholds, and those are used for detection. The latched result is shown beside them.
- **Primary 2, v6** is the method named `v6` in agent 3's file. Its actions map as clear = close, hold = hold, wait and abstain = open. The strongest rival is, by the audit already seen, the fixed ±0.005 band with past peer brightness (no model) in Maryland and v5's learned range in California. All rivals are shown.
