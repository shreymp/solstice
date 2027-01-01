# v6: when can a loss be seen, and when is a retest fair?

> **Superseded on December 27, 2026 by v6.1.** An outside audit found errors in the code and wording below. Corrected numbers: [V6_1_REPORT.md](V6_1_REPORT.md). This page is kept as it was written, so the change can be seen. The full original build is in `archive/v6.0/`.

Development data only. Choices were written down first in `results/v6/visibility/plan.json`; three dated changes are in `plan_amendments.json`. The third was made after scores were seen and says so.

## What is measured

V(f, x, s) is how often a frozen rule fires in a five-minute interval **while a loss is independently known to be there**. Quiet and missed intervals stay in the count. It is not a chance of repair.

| Loss | How we know it is there | Devices | Use |
|---|---|---|---|
| One string of six missing, California | daily DC **current**. The rule sees AC **power** | 12 inverters, 22 outages before June 2021; 14 inverters, 19 outages after | the only map with numbers in the app |
| Building shadow, Maryland circuit 1, 2017-18 | same sun position under **measured** beam on other weeks | 1 circuit | description. Not a defect |
| Timed shading, La Réunion | experimenters' timetable | 1 inverter | description |
| Ground strings, Maryland | the same power channel | 4 circuits | circular, description only |
| Resistance, short, open, UTFPR | 28 trials on string 2 | 1 string | strong sun only |

Left out: the first and last day of each loss, days whose own current ratio is not at that level (57 inverter-days), 628 intervals of full stops (another fault), one episode across the June 2021 cut, and four UTFPR trials on the reference string.

A cell gets a number only with 100 or more intervals from 5 or more devices on 10 or more days. Severity known at the decision is the median loss seen on the previous 7 days, never the DC label.

## The map: one string missing, v5 rule, before June 2021

Share of intervals where the rule fired. Columns are neighbour output, as a share of rated power. Brightness is worked out from the neighbours, not measured.

| Brightness | under 0.20 | 0.20-0.35 | 0.35-0.50 | 0.50-0.65 | 0.65-0.78 | 0.78 and up |
|---|---|---|---|---|---|---|
| under 0.3 | 0 | 0.73 | none | none | none | none |
| 0.3-0.6 | 0 | 0.77 | 0.77 | 0.60 | none | none |
| 0.6-0.85 | 0 | 0.85 | 0.90 | 0.89 | 0.91 | **0.61** |
| over 0.85 | 0 | 0.89 | 0.95 | 0.95 | 0.95 | **0.80** |

- Overall 60,784 of 96,608 intervals, 63% (95% interval 54 to 69, inverters resampled). After June 2021: 34,562 of 53,089, 65% (62 to 69), on 14 inverters. Eight of them are also in the earlier 12, so this tests later time, not new inverters.
- **The brightest moment is not the best moment.** Inverters stop at 0.805 of rated power. There the healthy neighbours are cut off and the missing string partly hides.
- The zeros under 0.20 come from the rule, which is switched off there. About 27% of intervals fall in that region. Agent 2's detector, which starts at 0.10 and uses hours of history, fires in 45 to 68% of the 0.05 to 0.20 cells but only 42 to 46% at the ceiling. Overall it fires in 79% (76 to 81) after June 2021.
- Severity adds little here: almost every loss is one sixth. Two or more strings missing has too few inverters (4) for any number.

**The shadow needs direct sun.** At the same neighbour output (0.20 to 0.35), the 10% rule fired in 4 of 200 intervals with a direct share under 0.3, 286 of 683 at 0.3 to 0.6, and 2,237 of 2,417 at 0.6 to 0.85. Direct share is Model A's estimate. One building and one circuit, so this is a case study.

La Réunion does not repeat that pattern: its shading was seen in 95 of 97 intervals at a direct share under 0.3 and output of 0.20 to 0.35. Those trials covered whole or part modules.

## Model D

Tested after June 2021, each inverter scored by a fit that never saw it: 57,878 intervals, 14 inverters, 19 outages. Lower Brier is better. One leak remains: the v5 rule and its band come from Model B, which was trained on this farm, and its final widening used later California days. Only Model D's own fit is blind to the inverter.

| Method | v5 rule | Minus table (95%) | Plain 10% rule | Minus table (95%) | Model C rule | Minus table (95%) |
|---|---|---|---|---|---|---|
| Base rate | 0.230 | +0.165 (0.144, 0.184) | 0.214 | +0.190 (0.181, 0.203) | 0.179 | +0.109 (0.100, 0.119) |
| Physical rule | 0.050 | -0.015 (-0.037, 0.001) | 0.073 | +0.049 (0.030, 0.069) | 0.124 | +0.054 (0.047, 0.063) |
| **Table** | 0.065 | | 0.024 | | 0.071 | |
| Logistic | 0.047 | -0.018 (-0.035, -0.005) | 0.026 | +0.002 (-0.001, 0.005) | 0.037 | -0.034 (-0.043, -0.024) |
| Boosted | 0.028 | -0.037 (-0.058, -0.020) | 0.020 | -0.004 (-0.007, -0.002) | 0.007 | -0.063 (-0.071, -0.057) |

Boosted trees are well calibrated for the v5 rule (slope 0.98, average error 0.005; table 0.71 and 0.017). Every scored interval was in a cell the table supports. Reliability bins, log loss and each inverter's score are in `results/v6/visibility/model_d.json`.

**By the rule written first, boosted wins for all three detectors. We still ship the table in the app, and this is a departure from the plan.** The only reason is use: vetoing windows with the map changed none of 420 recovery decisions, so a better forecast would not change what a user does. If the app ever shows this number as a forecast for one moment, the trees are the better source. They are saved in `models/v6/vis_model_d.joblib`.

Part of the gain has a plain cause. For the v5 rule the trees are given the band's width, so they can relearn the rule's own switch. One yes/no flag for that switch, added to the table afterwards, gave 0.022 of the 0.037. Model C's rule is off below 0.10 and above 0.80, and both limits fall inside a table cell. That is not the whole story: scored only between those limits, also afterwards, the trees still lead by 0.046 (0.037 to 0.056) on 46,397 intervals.

## Choosing when to look

A window is fixed when its half hour ends, from neighbours, sun and light. Only then is the target read. Missing target readings stay missing. "Largest swing" must beat a level set by the previous 7 days, because the best moment of the week is only known afterwards. Same verdict and one look per day for everyone.

First look only. The register has 52 usable string losses. Two had no sighting on the first day, so there was no alert to retest and they are left out:

| Selector | Shadow still there (348): shown / wrongly passed | String still missing (50): shown / wrongly passed |
|---|---|---|
| Four explanations (v5, v6) | 90% / 0% | 100% / 0% |
| Same sun and power | 79% / 0% | 82% / 0% |
| Random slot | 18% / 73% | 93% / 1% |
| Largest swing | 5% / 93% | 72% / 12% |
| First bright | 1% / 85% | 90% / 0% |

- The map's veto changed no result. v6 windows equal v5 windows for this purpose.
- **Naming the cause failed for strings.** Windows chosen to separate explanations named the missing string in 10% of 50 losses (3 to 17) on the first look and 14% after two. Random slots did 13% and 20%. An earlier count gave 56% and 70%, but it treated an explanation that predicted nothing as ruled out. We withdrew it. A repaired version, tried afterwards, gave 12% and 18%.
- For the shadow, the four-explanation windows named it in 78% of alerts on the first look.
- Information gain is computed only for "string missing" against "healthy". The resistance and trip predictions were never checked against measured faults.

## Recovery

v6 keeps v5's fair windows and adds: a 10% loss lasting 15 minutes holds the case at any time, full stops no longer count as evidence of a partial loss, mixed cases go to the retest path, and it abstains when neighbours are dark or missing for over 20% of the sunny time.

| Method | Shadow continuing (348): held / wrongly cleared | Strings restored (23): cleared, median wait | Strings continuing (7): held |
|---|---|---|---|
| Five-day loss watch | 344 / 4 | 18, 5.0 days | 7 |
| v5 | 333 / 0 | 20, 1.0 day | 7 |
| Fixed ±0.005, ±0.01, ±0.02, with Model A's light (342 for ±0.005 with neighbour brightness) | 341, 340, 302 / 0 | 18, 19, 19, 0.9 day | 7 |
| v6, learned band | 348 / 0 | 18, 0.9 day | 7 |
| **v6, no models** (±0.02, neighbour brightness, no map) | 348 / 0 | 18, 0.9 day | 7 |

- **No learned model earned its place here.** Models A, B and D can each be removed with the same counts in this table. Removing A or B changes the action in one other alert, a shadow that was not seen again. The loss watch did the work: without it v6 holds 331, and the no-models version that ships holds 318.
- **The 348 is close to circular.** Those alerts are labelled "continuing" because the 10% loss was seen again within 7 days. A week-long watch for a 10% loss should find it.
- Three of the four restored cases v6 held were still low that morning. Output came back between about 09:50 and 12:10, so the hold was right when made. The fourth stopped again. The label starts at midnight. v6 does not reopen a held case, which is a real cost.
- The one abstention came from ten days in June 2021 with dark or missing neighbours, all **before** the alert cleared. Judged on this case the check is too strict. We did not retune it.
- 23 restorations come from 14 inverters on 15 days, so small differences mean little. v6 cleared 78% (58 to 93 with days resampled), v5 87% (71 to 100). The gap, -9 points, runs from -24 to 0 by day and -19 to 0 by inverter.
- California brightness now uses past days and other inverters only. All 420 published v5 decisions were first reproduced exactly for six methods.

**What to ship:** "v6, no models": the fixed ±0.02 band, brightness from the neighbours, and no map in the decision. It ties the full version, so the simpler one goes. The app's `plan.js` passes this fixed band.

**Name the rule next to the map.** The main rows in `app/data/v6/visibility.json` describe the v5 rule. The app's scan uses Model C's detector, whose cells are in `model_c`. They differ most at outputs of 0.05 to 0.20 (0% against 45 to 68%) and at the ceiling.

## Not supported

Any visibility number for resistance, shorts, open circuits or shade. UTFPR says nothing about dim light. Two or more missing strings. Other sites: the map is for one farm with a 1.35 DC to AC ratio.

## Rebuild

```
.venv/bin/python science/v6/vis_labels.py            # about 8 minutes
.venv/bin/python science/v6/vis_labels.py model_c    # needs agent 2's cache and rules
.venv/bin/python science/v6/vis_table.py
.venv/bin/python science/v6/vis_model.py
.venv/bin/python science/v6/recover_run.py           # about 2 minutes, runs the browser code
.venv/bin/python science/v6/vis_fixture.py
.venv/bin/python -m unittest tests/v6/test_vis.py && node --test tests/v6_visibility.test.js
```
